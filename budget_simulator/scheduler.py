"""Time-based scheduling for budget allocation."""

from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field

from .channel import Channel
from .optimizer import BudgetOptimizer


@dataclass
class AllocationRecord:
    """Record of budget allocation for a time period."""
    period: datetime
    channel: str
    allocated: float
    spent: float
    roas: float = 0.0
    pacing_ratio: float = 1.0


@dataclass
class ScheduleEntry:
    """A single entry in the allocation schedule."""
    period: datetime
    allocations: Dict[str, float]  # channel -> amount
    total_allocated: float
    cumulative_spent: Dict[str, float]
    total_cumulative_spent: float


class BudgetScheduler:
    """Schedules budget allocation across time periods."""
    
    def __init__(
        self,
        optimizer: BudgetOptimizer,
        time_granularity: str = "hourly"
    ):
        """
        Args:
            optimizer: Budget optimizer to use
            time_granularity: "hourly" or "daily"
        """
        self.optimizer = optimizer
        self.time_granularity = time_granularity
        self.records: List[AllocationRecord] = []
    
    def generate_schedule(
        self,
        total_budget: float,
        channels: List[Channel],
        start_time: datetime,
        end_time: datetime
    ) -> List[ScheduleEntry]:
        """
        Generate a complete allocation schedule.
        
        Args:
            total_budget: Total budget to allocate
            channels: List of channels
            start_time: Start of simulation period
            end_time: End of simulation period
            
        Returns:
            List of schedule entries
        """
        # Generate time periods
        time_periods = self._generate_time_periods(start_time, end_time)
        
        schedule = []
        spent_so_far = {ch.name: 0.0 for ch in channels}
        actual_performance = {ch.name: 0.0 for ch in channels}
        
        for i, period in enumerate(time_periods):
            # Get allocation for this period
            allocation = self.optimizer.optimize_allocation(
                total_budget,
                channels,
                time_periods,
                i,
                spent_so_far,
                actual_performance if i > 0 else None
            )
            
            # Simulate spending (with some variance)
            spent_this_period = self._simulate_spending(allocation, channels)
            
            # Calculate performance
            for channel in channels:
                if spent_this_period[channel.name] > 0:
                    roas = channel.calculate_roas(spent_this_period[channel.name])
                    actual_performance[channel.name] = roas
                    
                    # Record
                    record = AllocationRecord(
                        period=period,
                        channel=channel.name,
                        allocated=allocation[channel.name],
                        spent=spent_this_period[channel.name],
                        roas=roas
                    )
                    self.records.append(record)
            
            # Update cumulative spending
            for channel_name in spent_this_period:
                spent_so_far[channel_name] += spent_this_period[channel_name]
            
            # Calculate pacing ratio
            expected_spent = (total_budget / len(time_periods)) * (i + 1)
            actual_spent = sum(spent_so_far.values())
            pacing_ratio = actual_spent / expected_spent if expected_spent > 0 else 1.0
            
            # Create schedule entry
            entry = ScheduleEntry(
                period=period,
                allocations=allocation.copy(),
                total_allocated=sum(allocation.values()),
                cumulative_spent=spent_so_far.copy(),
                total_cumulative_spent=sum(spent_so_far.values())
            )
            schedule.append(entry)
        
        return schedule
    
    def _generate_time_periods(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> List[datetime]:
        """Generate list of time periods based on granularity."""
        periods = []
        current = start_time
        
        if self.time_granularity == "hourly":
            delta = timedelta(hours=1)
        else:  # daily
            delta = timedelta(days=1)
        
        # Generate periods up to and including the last period before end_time
        while current < end_time:
            periods.append(current)
            current += delta
            # For hourly, ensure we include the last hour of the day if end_time is start of next day
            if self.time_granularity == "hourly" and current >= end_time:
                # Check if we need to add one more period to include the last hour
                prev_period = periods[-1] if periods else start_time
                if prev_period.date() < (end_time - timedelta(hours=1)).date():
                    # We've moved to a new day, stop
                    break
        
        return periods
    
    def _simulate_spending(
        self,
        allocation: Dict[str, float],
        channels: List[Channel]
    ) -> Dict[str, float]:
        """
        Simulate actual spending with some variance.
        In reality, spending might not match allocation exactly.
        """
        import random
        spent = {}
        
        for channel in channels:
            allocated = allocation.get(channel.name, 0.0)
            # Add some variance: 90-105% of allocation for more realistic variation
            # Reduced variance to ensure budget extends through full period
            variance = random.uniform(0.90, 1.05)
            actual_spent = allocated * variance
            
            # Cap at allocation (can't spend more than allocated)
            actual_spent = min(actual_spent, allocated)
            spent[channel.name] = max(0.0, actual_spent)  # Ensure non-negative
        
        return spent

