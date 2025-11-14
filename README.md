# Cross-Channel Budget Pacing/Optimization Simulator

A comprehensive simulator for allocating advertising budgets across multiple channels (Search, Social, Display) with various pacing strategies and optimization algorithms.

## Features

- **Multiple Pacing Strategies**:
  - Even Pacing: Distributes budget evenly across channels and time
  - Weighted Pacing: Allocates based on predefined channel weights
  - Performance-Based Pacing: Dynamically adjusts based on channel performance
  - Linear Programming Optimization: Uses optimization algorithms to maximize ROAS

- **Time-Based Scheduling**:
  - Hourly or daily allocation schedules
  - Automatic pacing corrections for over/under-spending
  - Real-time budget consumption tracking

- **Comprehensive Logging**:
  - Detailed allocation logs per period
  - Pacing ratio tracking
  - Performance metrics (ROAS) per channel
  - Exportable JSON logs

- **Visualization**:
  - Allocation charts by channel
  - Cumulative spending trends
  - Pacing analysis (actual vs expected)
  - Channel distribution pie charts

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Example

```python
from datetime import datetime, timedelta
from budget_simulator import (
    Channel, ChannelType,
    EvenPacingStrategy,
    BudgetSimulator
)

# Define channels
channels = [
    Channel(
        name="Google Search",
        channel_type=ChannelType.SEARCH,
        base_cpc=2.50,
        base_ctr=0.05,
        base_conversion_rate=0.03
    ),
    Channel(
        name="Facebook Social",
        channel_type=ChannelType.SOCIAL,
        base_cpc=1.80,
        base_ctr=0.08,
        base_conversion_rate=0.025
    )
]

# Create simulator
simulator = BudgetSimulator(
    channels=channels,
    strategy=EvenPacingStrategy(),
    time_granularity="hourly"
)

# Run simulation
start_time = datetime(2024, 1, 1, 0, 0)
end_time = start_time + timedelta(days=7)
schedule = simulator.run_simulation(
    total_budget=10000.0,
    start_time=start_time,
    end_time=end_time
)
```

### Running the Example

```bash
python example.py
```

This will run four different pacing strategies and generate:
- Console output with allocation schedules
- Visualization plots in `plots/`
- JSON schedules in `outputs/`
- Detailed logs in `logs/`

## Project Structure

```
budget_simulator_project/
├── budget_simulator/
│   ├── __init__.py          # Package exports
│   ├── channel.py           # Channel definitions and metrics
│   ├── pacing_strategy.py   # Pacing strategy implementations
│   ├── optimizer.py         # Budget optimization algorithms
│   ├── scheduler.py         # Time-based scheduling
│   ├── logger.py            # Logging system
│   ├── simulator.py         # Main simulator class
│   └── visualizer.py       # Visualization utilities
├── example.py               # Example usage
├── requirements.txt        # Dependencies
└── README.md               # This file
```

## Pacing Strategies

### Even Pacing
Distributes budget evenly across all channels and time periods. Simple and predictable.

### Weighted Pacing
Allocates budget based on predefined weights. Useful when you have historical data on channel performance.

### Performance-Based Pacing
Dynamically adjusts allocation based on real-time performance metrics. Automatically shifts budget to better-performing channels.

### Linear Programming Optimization
Uses optimization algorithms to maximize ROAS while respecting constraints (min/max budgets, total budget).

## Pacing Corrections

The simulator automatically corrects for over/under-pacing:
- **Over-pacing**: Reduces allocation in subsequent periods
- **Under-pacing**: Increases allocation to catch up
- Corrections are capped to prevent extreme adjustments

## Output Formats

### Schedule JSON
```json
{
  "channels": ["Google Search", "Facebook Social", "Display Ads"],
  "schedule": [
    {
      "period": "2024-01-01T00:00:00",
      "allocations": {
        "Google Search": 59.52,
        "Facebook Social": 59.52,
        "Display Ads": 59.52
      },
      "total_allocated": 178.57,
      "cumulative_spent": {...},
      "total_cumulative_spent": 178.57
    }
  ],
  "summary": {...}
}
```

### Logs JSON
Contains detailed allocation logs and pacing metrics for analysis.

## Technical Details

- **Algorithm Design**: Implements multiple allocation algorithms including greedy optimization and linear programming approaches
- **Data Structures**: Uses efficient data structures for time-series tracking and channel management
- **Logging**: Comprehensive logging system tracks budget consumption, pacing ratios, and performance metrics
- **Correction Mechanisms**: Automatic pacing corrections based on actual vs expected spending

## License

MIT License

