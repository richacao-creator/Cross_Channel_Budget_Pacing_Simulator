#!/usr/bin/env python3
"""Example usage of the Budget Pacing Simulator."""

from datetime import datetime, timedelta
from budget_simulator import (
    Channel,
    ChannelType,
    EvenPacingStrategy,
    WeightedPacingStrategy,
    PerformanceBasedPacingStrategy,
    LinearProgrammingPacingStrategy,
    BudgetSimulator
)
from budget_simulator.visualizer import ScheduleVisualizer


def main():
    """Run example simulations."""
    
    # Define channels
    channels = [
        Channel(
            name="Google Search",
            channel_type=ChannelType.SEARCH,
            base_cpc=2.50,
            base_ctr=0.05,
            base_conversion_rate=0.03,
            max_daily_budget=500.0
        ),
        Channel(
            name="Facebook Social",
            channel_type=ChannelType.SOCIAL,
            base_cpc=1.80,
            base_ctr=0.08,
            base_conversion_rate=0.025,
            max_daily_budget=400.0
        ),
        Channel(
            name="Display Ads",
            channel_type=ChannelType.DISPLAY,
            base_cpc=0.50,
            base_ctr=0.02,
            base_conversion_rate=0.01,
            max_daily_budget=300.0
        )
    ]
    
    # Simulation parameters
    total_budget = 10000.0
    start_time = datetime(2024, 1, 1, 0, 0)
    end_time = start_time + timedelta(days=7)  # 7 days
    
    print("="*80)
    print("CROSS-CHANNEL BUDGET PACING SIMULATOR")
    print("="*80)
    print(f"\nTotal Budget: ${total_budget:,.2f}")
    print(f"Period: {start_time} to {end_time}")
    print(f"Channels: {', '.join([ch.name for ch in channels])}")
    print("\n" + "="*80)
    
    # Example 1: Even Pacing
    print("\n[EXAMPLE 1] Even Pacing Strategy")
    print("-"*80)
    strategy1 = EvenPacingStrategy()
    simulator1 = BudgetSimulator(
        channels=channels,
        strategy=strategy1,
        time_granularity="hourly",
        log_file="logs/even_pacing.log"
    )
    
    schedule1 = simulator1.run_simulation(total_budget, start_time, end_time)
    summary1 = simulator1.get_schedule_summary()
    
    print("\nSummary:")
    print(f"  Total Periods: {summary1['total_periods']}")
    print(f"  Total Allocated: ${summary1['total_allocated']:,.2f}")
    print(f"  Total Spent: ${summary1['total_spent']:,.2f}")
    print("\nChannel Breakdown:")
    for channel, amount in summary1['channel_breakdown'].items():
        print(f"  {channel}: ${amount:,.2f}")
    
    # Visualize
    ScheduleVisualizer.print_schedule_table(schedule1, limit=24)
    ScheduleVisualizer.plot_schedule(schedule1, output_file="plots/even_pacing.png", show_plot=False)
    
    # Example 2: Weighted Pacing
    print("\n\n[EXAMPLE 2] Weighted Pacing Strategy")
    print("-"*80)
    weights = {
        "Google Search": 0.50,
        "Facebook Social": 0.30,
        "Display Ads": 0.20
    }
    strategy2 = WeightedPacingStrategy(weights=weights)
    simulator2 = BudgetSimulator(
        channels=channels,
        strategy=strategy2,
        time_granularity="hourly",
        log_file="logs/weighted_pacing.log"
    )
    
    schedule2 = simulator2.run_simulation(total_budget, start_time, end_time)
    summary2 = simulator2.get_schedule_summary()
    
    print("\nSummary:")
    print(f"  Total Periods: {summary2['total_periods']}")
    print(f"  Total Allocated: ${summary2['total_allocated']:,.2f}")
    print(f"  Total Spent: ${summary2['total_spent']:,.2f}")
    print("\nChannel Breakdown:")
    for channel, amount in summary2['channel_breakdown'].items():
        print(f"  {channel}: ${amount:,.2f} ({amount/summary2['total_allocated']*100:.1f}%)")
    
    ScheduleVisualizer.plot_schedule(schedule2, output_file="plots/weighted_pacing.png", show_plot=False)
    
    # Example 3: Performance-Based Pacing
    print("\n\n[EXAMPLE 3] Performance-Based Pacing Strategy")
    print("-"*80)
    strategy3 = PerformanceBasedPacingStrategy()
    simulator3 = BudgetSimulator(
        channels=channels,
        strategy=strategy3,
        time_granularity="hourly",
        log_file="logs/performance_pacing.log"
    )
    
    schedule3 = simulator3.run_simulation(total_budget, start_time, end_time)
    summary3 = simulator3.get_schedule_summary()
    
    print("\nSummary:")
    print(f"  Total Periods: {summary3['total_periods']}")
    print(f"  Total Allocated: ${summary3['total_allocated']:,.2f}")
    print(f"  Total Spent: ${summary3['total_spent']:,.2f}")
    print("\nChannel Breakdown:")
    for channel, amount in summary3['channel_breakdown'].items():
        print(f"  {channel}: ${amount:,.2f} ({amount/summary3['total_allocated']*100:.1f}%)")
    
    ScheduleVisualizer.plot_schedule(schedule3, output_file="plots/performance_pacing.png", show_plot=False)
    
    # Example 4: Linear Programming Optimization
    print("\n\n[EXAMPLE 4] Linear Programming Optimization Strategy")
    print("-"*80)
    strategy4 = LinearProgrammingPacingStrategy(objective="maximize_roas")
    simulator4 = BudgetSimulator(
        channels=channels,
        strategy=strategy4,
        time_granularity="hourly",
        log_file="logs/lp_pacing.log"
    )
    
    schedule4 = simulator4.run_simulation(total_budget, start_time, end_time)
    summary4 = simulator4.get_schedule_summary()
    
    print("\nSummary:")
    print(f"  Total Periods: {summary4['total_periods']}")
    print(f"  Total Allocated: ${summary4['total_allocated']:,.2f}")
    print(f"  Total Spent: ${summary4['total_spent']:,.2f}")
    print("\nChannel Breakdown:")
    for channel, amount in summary4['channel_breakdown'].items():
        print(f"  {channel}: ${amount:,.2f} ({amount/summary4['total_allocated']*100:.1f}%)")
    
    ScheduleVisualizer.plot_schedule(schedule4, output_file="plots/lp_pacing.png", show_plot=False)
    
    # Export schedules
    simulator1.export_schedule("outputs/even_pacing_schedule.json")
    simulator2.export_schedule("outputs/weighted_pacing_schedule.json")
    simulator3.export_schedule("outputs/performance_pacing_schedule.json")
    simulator4.export_schedule("outputs/lp_pacing_schedule.json")
    
    # Export logs
    simulator1.logger.export_logs("outputs/even_pacing_logs.json")
    simulator2.logger.export_logs("outputs/weighted_pacing_logs.json")
    simulator3.logger.export_logs("outputs/performance_pacing_logs.json")
    simulator4.logger.export_logs("outputs/lp_pacing_logs.json")
    
    print("\n" + "="*80)
    print("All simulations complete!")
    print("="*80)
    print("\nOutputs saved to:")
    print("  - plots/ (visualizations)")
    print("  - outputs/ (schedules and logs)")
    print("  - logs/ (detailed logs)")


if __name__ == "__main__":
    main()

