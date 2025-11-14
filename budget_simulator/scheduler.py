"""Time-based scheduling for budget allocation."""

from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field

from .channel import Channel
from .optimizer import BudgetOptimizer


@dataclass
class PerformanceMetrics:
    """Performance metrics for a channel in a time period."""
    clicks: int = 0
    impressions: int = 0
    conversions: int = 0
    ctr: float = 0.0  # Click-through rate
    conversion_rate: float = 0.0
    cpc: float = 0.0  # Cost per click
    roas: float = 0.0  # Return on ad spend
    revenue: float = 0.0


@dataclass
class AllocationRecord:
    """Record of budget allocation for a time period."""
    period: datetime
    channel: str
    allocated: float
    spent: float
    roas: float = 0.0
    pacing_ratio: float = 1.0
    performance: Optional[PerformanceMetrics] = None


@dataclass
class ScheduleEntry:
    """A single entry in the allocation schedule."""
    period: datetime
    allocations: Dict[str, float]  # channel -> amount
    total_allocated: float
    cumulative_spent: Dict[str, float]
    total_cumulative_spent: float
    performance: Dict[str, PerformanceMetrics] = field(default_factory=dict)  # channel -> metrics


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
        # Track cumulative performance metrics for each channel
        cumulative_performance = {
            ch.name: {
                'clicks': 0,
                'impressions': 0,
                'conversions': 0,
                'revenue': 0.0,
                'total_spend': 0.0
            }
            for ch in channels
        }
        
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
            
            # Simulate and track performance metrics
            period_performance = {}
            for channel in channels:
                if spent_this_period[channel.name] > 0:
                    # Generate performance metrics based on spend
                    metrics = self._simulate_performance(
                        channel, 
                        spent_this_period[channel.name],
                        cumulative_performance[channel.name]
                    )
                    period_performance[channel.name] = metrics
                    
                    # Update cumulative performance
                    cumulative_performance[channel.name]['clicks'] += metrics.clicks
                    cumulative_performance[channel.name]['impressions'] += metrics.impressions
                    cumulative_performance[channel.name]['conversions'] += metrics.conversions
                    cumulative_performance[channel.name]['revenue'] += metrics.revenue
                    cumulative_performance[channel.name]['total_spend'] += spent_this_period[channel.name]
                    
                    # Calculate actual ROAS from performance
                    if cumulative_performance[channel.name]['total_spend'] > 0:
                        actual_roas = (
                            cumulative_performance[channel.name]['revenue'] / 
                            cumulative_performance[channel.name]['total_spend']
                        )
                    else:
                        actual_roas = metrics.roas
                    
                    actual_performance[channel.name] = actual_roas
                    
                    # Record
                    record = AllocationRecord(
                        period=period,
                        channel=channel.name,
                        allocated=allocation[channel.name],
                        spent=spent_this_period[channel.name],
                        roas=actual_roas,
                        performance=metrics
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
                total_cumulative_spent=sum(spent_so_far.values()),
                performance=period_performance.copy()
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
    
    def _simulate_performance(
        self,
        channel: Channel,
        spend: float,
        cumulative: Dict
    ) -> PerformanceMetrics:
        """
        Simulate click performance metrics based on spend and channel characteristics.
        
        Args:
            channel: Channel to simulate performance for
            spend: Amount spent in this period
            cumulative: Cumulative performance metrics for this channel
            
        Returns:
            PerformanceMetrics for this period
        """
        import random
        
        # Calculate base clicks from spend and CPC (with variance)
        base_cpc = channel.base_cpc
        cpc_variance = random.uniform(0.85, 1.15)  # CPC can vary
        actual_cpc = base_cpc * cpc_variance
        
        clicks = int(spend / actual_cpc) if actual_cpc > 0 else 0
        
        # Calculate impressions from clicks and CTR (with variance)
        base_ctr = channel.base_ctr
        ctr_variance = random.uniform(0.80, 1.20)  # CTR can vary significantly
        actual_ctr = base_ctr * ctr_variance
        actual_ctr = max(0.001, min(0.50, actual_ctr))  # Keep CTR reasonable
        
        impressions = int(clicks / actual_ctr) if actual_ctr > 0 else 0
        
        # Calculate conversions from clicks and conversion rate (with variance)
        base_conv_rate = channel.base_conversion_rate
        conv_variance = random.uniform(0.70, 1.30)  # Conversion rate can vary
        actual_conv_rate = base_conv_rate * conv_variance
        actual_conv_rate = max(0.001, min(0.20, actual_conv_rate))  # Keep conversion rate reasonable
        
        conversions = int(clicks * actual_conv_rate) if clicks > 0 else 0
        
        # Calculate revenue (assuming $100 per conversion)
        revenue_per_conversion = 100.0
        revenue = conversions * revenue_per_conversion
        
        # Calculate actual metrics
        actual_ctr_calc = clicks / impressions if impressions > 0 else 0.0
        actual_conv_rate_calc = conversions / clicks if clicks > 0 else 0.0
        actual_cpc_calc = spend / clicks if clicks > 0 else actual_cpc
        roas = revenue / spend if spend > 0 else 0.0
        
        return PerformanceMetrics(
            clicks=clicks,
            impressions=impressions,
            conversions=conversions,
            ctr=actual_ctr_calc,
            conversion_rate=actual_conv_rate_calc,
            cpc=actual_cpc_calc,
            roas=roas,
            revenue=revenue
        )

