#!/usr/bin/env python3
"""Web dashboard for Budget Pacing Simulator."""

from flask import Flask, render_template, jsonify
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
import json
import os

app = Flask(__name__)

# Global variable to store simulation results
simulation_results = {}


def run_all_simulations():
    """Run all pacing strategy simulations."""
    # Define channels
    channels = [
        Channel(
            name="Google Search",
            channel_type=ChannelType.SEARCH,
            base_cpc=2.50,
            base_ctr=0.05,
            base_conversion_rate=0.03,
            max_daily_budget=3500.0  # ~$146/hour average, allows full week
        ),
        Channel(
            name="Facebook Social",
            channel_type=ChannelType.SOCIAL,
            base_cpc=1.80,
            base_ctr=0.08,
            base_conversion_rate=0.025,
            max_daily_budget=3000.0  # ~$125/hour average, allows full week
        ),
        Channel(
            name="Display Ads",
            channel_type=ChannelType.DISPLAY,
            base_cpc=0.50,
            base_ctr=0.02,
            base_conversion_rate=0.01,
            max_daily_budget=2500.0  # ~$104/hour average, allows full week
        )
    ]
    
    # Simulation parameters - extending through January 7, 2024
    # Calculate budget to ensure data extends through full period
    # 168 hours (7 days * 24 hours) with reasonable hourly allocation
    hours_in_period = 168
    hourly_allocation_per_channel = 160.0  # $160 per hour per channel average
    total_budget = hours_in_period * hourly_allocation_per_channel * len(channels)  # ~$80,640
    total_budget = 130000.0  # Budget to ensure data extends through all of Jan 7
    start_time = datetime(2024, 1, 1, 0, 0)
    # Set to Jan 8 00:00 to include all hours of Jan 7 (23:00 is the last hour)
    end_time = datetime(2024, 1, 8, 0, 0)  # Through end of Jan 7, 2024 (all 24 hours)
    
    strategies = {
        "even": ("Even Pacing", EvenPacingStrategy()),
        "weighted": ("Weighted Pacing", WeightedPacingStrategy({
            "Google Search": 0.50,
            "Facebook Social": 0.30,
            "Display Ads": 0.20
        })),
        "performance": ("Performance-Based", PerformanceBasedPacingStrategy()),
        "optimization": ("LP Optimization", LinearProgrammingPacingStrategy())
    }
    
    results = {}
    
    for strategy_key, (strategy_name, strategy) in strategies.items():
        simulator = BudgetSimulator(
            channels=channels,
            strategy=strategy,
            time_granularity="hourly"
        )
        
        schedule = simulator.run_simulation(total_budget, start_time, end_time)
        summary = simulator.get_schedule_summary()
        
        # Prepare data for frontend
        periods = [entry.period.isoformat() for entry in schedule]
        channel_names = list(schedule[0].allocations.keys())
        
        # Allocation data
        allocations = {
            channel: [entry.allocations.get(channel, 0.0) for entry in schedule]
            for channel in channel_names
        }
        
        # Cumulative spending
        cumulative_spending = {
            channel: [entry.cumulative_spent.get(channel, 0.0) for entry in schedule]
            for channel in channel_names
        }
        
        # Total cumulative
        total_cumulative = [entry.total_cumulative_spent for entry in schedule]
        expected_spent = [
            (total_budget / len(schedule)) * (i + 1)
            for i in range(len(schedule))
        ]
        
        # Pacing ratios
        pacing_ratios = []
        for i, entry in enumerate(schedule):
            expected = (total_budget / len(schedule)) * (i + 1)
            actual = entry.total_cumulative_spent
            pacing_ratios.append(actual / expected if expected > 0 else 1.0)
        
        # Performance metrics
        performance_data = {}
        for channel in channel_names:
            performance_data[channel] = {
                'clicks': [],
                'impressions': [],
                'conversions': [],
                'ctr': [],
                'conversion_rate': [],
                'cpc': [],
                'roas': [],
                'revenue': []
            }
            for entry in schedule:
                perf = entry.performance.get(channel)
                if perf:
                    performance_data[channel]['clicks'].append(perf.clicks)
                    performance_data[channel]['impressions'].append(perf.impressions)
                    performance_data[channel]['conversions'].append(perf.conversions)
                    performance_data[channel]['ctr'].append(perf.ctr)
                    performance_data[channel]['conversion_rate'].append(perf.conversion_rate)
                    performance_data[channel]['cpc'].append(perf.cpc)
                    performance_data[channel]['roas'].append(perf.roas)
                    performance_data[channel]['revenue'].append(perf.revenue)
                else:
                    # No performance data for this period
                    performance_data[channel]['clicks'].append(0)
                    performance_data[channel]['impressions'].append(0)
                    performance_data[channel]['conversions'].append(0)
                    performance_data[channel]['ctr'].append(0.0)
                    performance_data[channel]['conversion_rate'].append(0.0)
                    performance_data[channel]['cpc'].append(0.0)
                    performance_data[channel]['roas'].append(0.0)
                    performance_data[channel]['revenue'].append(0.0)
        
        results[strategy_key] = {
            "name": strategy_name,
            "summary": summary,
            "periods": periods,
            "channel_names": channel_names,
            "allocations": allocations,
            "cumulative_spending": cumulative_spending,
            "total_cumulative": total_cumulative,
            "expected_spent": expected_spent,
            "pacing_ratios": pacing_ratios,
            "total_budget": total_budget,
            "performance": performance_data
        }
    
    return results


@app.route('/')
def index():
    """Main dashboard page."""
    return render_template('dashboard.html')


@app.route('/api/simulations')
def get_simulations():
    """Get simulation results."""
    if not simulation_results:
        return jsonify({"error": "No simulations run yet"}), 404
    return jsonify(simulation_results)


@app.route('/api/run')
def run_simulations():
    """Run simulations and return results."""
    global simulation_results
    simulation_results = run_all_simulations()
    return jsonify({"status": "success", "strategies": list(simulation_results.keys())})


if __name__ == '__main__':
    # Run initial simulation
    print("Running simulations...")
    simulation_results = run_all_simulations()
    print("Simulations complete!")
    
    # Start Flask server
    print("\nStarting dashboard server...")
    print("Open your browser to: http://localhost:5001")
    app.run(debug=True, host='0.0.0.0', port=5001)

