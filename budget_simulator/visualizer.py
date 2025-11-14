"""Visualization utilities for budget allocation schedules."""

from typing import List
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from collections import defaultdict

from .scheduler import ScheduleEntry


class ScheduleVisualizer:
    """Visualizes budget allocation schedules."""
    
    @staticmethod
    def plot_schedule(
        schedule: List[ScheduleEntry],
        output_file: str = None,
        show_plot: bool = True
    ):
        """
        Create visualization of the budget schedule.
        
        Args:
            schedule: List of schedule entries
            output_file: Optional file to save plot
            show_plot: Whether to display the plot
        """
        if not schedule:
            print("No schedule data to visualize")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Budget Allocation Schedule', fontsize=16)
        
        periods = [entry.period for entry in schedule]
        
        # 1. Allocation per period by channel
        ax1 = axes[0, 0]
        channel_names = list(schedule[0].allocations.keys())
        bottom = [0.0] * len(periods)
        
        for channel in channel_names:
            values = [entry.allocations.get(channel, 0.0) for entry in schedule]
            ax1.bar(periods, values, bottom=bottom, label=channel, alpha=0.7)
            bottom = [b + v for b, v in zip(bottom, values)]
        
        ax1.set_xlabel('Time Period')
        ax1.set_ylabel('Budget Allocated ($)')
        ax1.set_title('Allocation per Period by Channel')
        ax1.legend()
        ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 2. Cumulative spending over time
        ax2 = axes[0, 1]
        for channel in channel_names:
            cumulative = [
                entry.cumulative_spent.get(channel, 0.0)
                for entry in schedule
            ]
            ax2.plot(periods, cumulative, marker='o', label=channel, linewidth=2)
        
        ax2.set_xlabel('Time Period')
        ax2.set_ylabel('Cumulative Spending ($)')
        ax2.set_title('Cumulative Spending by Channel')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 3. Total cumulative spending vs expected
        ax3 = axes[1, 0]
        total_cumulative = [entry.total_cumulative_spent for entry in schedule]
        total_budget = schedule[-1].total_cumulative_spent if schedule else 0
        expected_per_period = total_budget / len(schedule) if schedule else 0
        expected_line = [
            expected_per_period * (i + 1)
            for i in range(len(schedule))
        ]
        
        ax3.plot(periods, total_cumulative, marker='o', label='Actual', linewidth=2)
        ax3.plot(periods, expected_line, '--', label='Expected', linewidth=2, alpha=0.7)
        ax3.set_xlabel('Time Period')
        ax3.set_ylabel('Total Cumulative Spending ($)')
        ax3.set_title('Pacing: Actual vs Expected')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        ax3.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 4. Channel allocation percentages
        ax4 = axes[1, 1]
        channel_totals = defaultdict(float)
        for entry in schedule:
            for channel, amount in entry.allocations.items():
                channel_totals[channel] += amount
        
        total_allocation = sum(channel_totals.values())
        if total_allocation > 0:
            labels = list(channel_totals.keys())
            sizes = [channel_totals[ch] / total_allocation * 100 for ch in labels]
            ax4.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90)
            ax4.set_title('Total Budget Allocation by Channel')
        
        plt.tight_layout()
        
        if output_file:
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            print(f"Plot saved to {output_file}")
        
        if show_plot:
            plt.show()
        else:
            plt.close()
    
    @staticmethod
    def print_schedule_table(schedule: List[ScheduleEntry], limit: int = 20):
        """Print a formatted table of the schedule."""
        if not schedule:
            print("No schedule data")
            return
        
        print("\n" + "="*100)
        print("BUDGET ALLOCATION SCHEDULE")
        print("="*100)
        
        # Header
        channels = list(schedule[0].allocations.keys())
        header = f"{'Period':<20} | " + " | ".join([f"{ch[:10]:>12}" for ch in channels])
        header += f" | {'Total':>12} | {'Cumulative':>12}"
        print(header)
        print("-" * 100)
        
        # Rows
        for i, entry in enumerate(schedule[:limit]):
            period_str = entry.period.strftime('%Y-%m-%d %H:%M')
            row = f"{period_str:<20} | "
            row += " | ".join([
                f"${entry.allocations.get(ch, 0.0):>11.2f}"
                for ch in channels
            ])
            row += f" | ${entry.total_allocated:>11.2f}"
            row += f" | ${entry.total_cumulative_spent:>11.2f}"
            print(row)
        
        if len(schedule) > limit:
            print(f"\n... ({len(schedule) - limit} more periods)")
        
        print("="*100)

