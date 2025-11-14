"""Main budget pacing simulator."""

from typing import List, Dict, Optional
from datetime import datetime, timedelta

from .channel import Channel
from .pacing_strategy import PacingStrategy
from .optimizer import BudgetOptimizer
from .scheduler import BudgetScheduler
from .logger import BudgetLogger
from .scheduler import ScheduleEntry


class BudgetSimulator:
    """Main simulator for cross-channel budget pacing."""
    
    def __init__(
        self,
        channels: List[Channel],
        strategy: PacingStrategy,
        time_granularity: str = "hourly",
        log_file: Optional[str] = None
    ):
        """
        Args:
            channels: List of advertising channels
            strategy: Pacing strategy to use
            time_granularity: "hourly" or "daily"
            log_file: Optional log file path
        """
        self.channels = channels
        self.optimizer = BudgetOptimizer(strategy)
        self.scheduler = BudgetScheduler(self.optimizer, time_granularity)
        self.logger = BudgetLogger(log_file)
        self.schedule: List[ScheduleEntry] = []
    
    def run_simulation(
        self,
        total_budget: float,
        start_time: datetime,
        end_time: datetime
    ) -> List[ScheduleEntry]:
        """
        Run the budget pacing simulation.
        
        Args:
            total_budget: Total budget to allocate
            start_time: Simulation start time
            end_time: Simulation end time
            
        Returns:
            List of schedule entries
        """
        self.logger.logger.info(
            f"Starting simulation: Budget=${total_budget:.2f}, "
            f"Period={start_time} to {end_time}"
        )
        
        # Generate schedule
        self.schedule = self.scheduler.generate_schedule(
            total_budget,
            self.channels,
            start_time,
            end_time
        )
        
        # Log each period
        for i, entry in enumerate(self.schedule):
            # Calculate spent for this period
            if i == 0:
                spent = entry.cumulative_spent.copy()
            else:
                spent = {
                    ch: entry.cumulative_spent[ch] - self.schedule[i-1].cumulative_spent[ch]
                    for ch in entry.cumulative_spent
                }
            
            self.logger.log_allocation(
                entry.period,
                i,
                entry.allocations,
                spent,
                total_budget,
                entry.total_cumulative_spent
            )
        
        # Log summary
        summary = self.logger.get_pacing_summary()
        self.logger.logger.info(f"Simulation complete. Summary: {summary}")
        
        return self.schedule
    
    def get_schedule_summary(self) -> Dict:
        """Get summary of the generated schedule."""
        if not self.schedule:
            return {}
        
        total_allocated = sum(entry.total_allocated for entry in self.schedule)
        final_entry = self.schedule[-1]
        
        channel_totals = {}
        for channel in self.channels:
            channel_totals[channel.name] = sum(
                entry.allocations.get(channel.name, 0.0)
                for entry in self.schedule
            )
        
        return {
            "total_periods": len(self.schedule),
            "total_allocated": total_allocated,
            "total_spent": final_entry.total_cumulative_spent,
            "channel_breakdown": channel_totals,
            "pacing_summary": self.logger.get_pacing_summary()
        }
    
    def export_schedule(self, output_file: str):
        """Export schedule to JSON file."""
        import json
        
        export_data = {
            "channels": [ch.name for ch in self.channels],
            "schedule": [
                {
                    "period": entry.period.isoformat(),
                    "allocations": entry.allocations,
                    "total_allocated": entry.total_allocated,
                    "cumulative_spent": entry.cumulative_spent,
                    "total_cumulative_spent": entry.total_cumulative_spent
                }
                for entry in self.schedule
            ],
            "summary": self.get_schedule_summary()
        }
        
        with open(output_file, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        self.logger.logger.info(f"Schedule exported to {output_file}")

