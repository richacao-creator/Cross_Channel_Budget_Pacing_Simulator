"""Budget optimization algorithms."""

from typing import List, Dict, Tuple
from datetime import datetime
import numpy as np

from .channel import Channel
from .pacing_strategy import PacingStrategy


class BudgetOptimizer:
    """Optimizes budget allocation across channels."""
    
    def __init__(self, strategy: PacingStrategy):
        """
        Args:
            strategy: Pacing strategy to use
        """
        self.strategy = strategy
    
    def optimize_allocation(
        self,
        total_budget: float,
        channels: List[Channel],
        time_periods: List[datetime],
        current_period: int,
        spent_so_far: Dict[str, float],
        actual_performance: Dict[str, float] = None
    ) -> Dict[str, float]:
        """
        Optimize budget allocation for the current period.
        
        Args:
            total_budget: Total budget available
            channels: List of channels
            time_periods: All time periods
            current_period: Current period index
            spent_so_far: Amount spent per channel so far
            actual_performance: Optional actual ROAS per channel for correction
            
        Returns:
            Dictionary of channel -> budget allocation
        """
        # Get base allocation from strategy
        allocation = self.strategy.calculate_allocation(
            total_budget,
            channels,
            time_periods,
            current_period,
            spent_so_far
        )
        
        # Apply corrections based on pacing
        if actual_performance:
            allocation = self._apply_pacing_corrections(
                allocation,
                total_budget,
                channels,
                time_periods,
                current_period,
                spent_so_far,
                actual_performance
            )
        
        return allocation
    
    def _apply_pacing_corrections(
        self,
        allocation: Dict[str, float],
        total_budget: float,
        channels: List[Channel],
        time_periods: List[datetime],
        current_period: int,
        spent_so_far: Dict[str, float],
        actual_performance: Dict[str, float]
    ) -> Dict[str, float]:
        """Correct allocation based on over/under-pacing."""
        remaining_periods = len(time_periods) - current_period
        if remaining_periods <= 0:
            return allocation
        
        total_spent = sum(spent_so_far.values())
        remaining_budget = total_budget - total_spent
        
        # Calculate expected spend per period
        expected_per_period = total_budget / len(time_periods)
        expected_so_far = expected_per_period * current_period
        
        # Calculate pacing ratio
        pacing_ratio = total_spent / expected_so_far if expected_so_far > 0 else 1.0
        
        # Adjust allocation based on pacing
        # If over-pacing (>1.0), reduce allocation
        # If under-pacing (<1.0), increase allocation
        correction_factor = 1.0 / pacing_ratio if pacing_ratio > 0 else 1.0
        
        # Cap correction to prevent extreme adjustments
        # More conservative limits to ensure budget extends through full period
        correction_factor = max(0.7, min(1.3, correction_factor))
        
        corrected_allocation = {}
        for channel in channels:
            base_allocation = allocation.get(channel.name, 0.0)
            corrected = base_allocation * correction_factor
            
            # Ensure we don't exceed remaining budget
            corrected = min(corrected, remaining_budget)
            
            # Apply channel constraints - convert daily to hourly
            if channel.max_daily_budget:
                max_hourly = channel.max_daily_budget / 24.0
                corrected = min(corrected, max_hourly)
            if channel.min_daily_budget:
                min_hourly = channel.min_daily_budget / 24.0
                corrected = max(corrected, min_hourly)
            
            corrected_allocation[channel.name] = corrected
        
        # Normalize to ensure we use available budget, but cap to prevent overspending
        total_corrected = sum(corrected_allocation.values())
        if total_corrected > 0:
            # Only scale if we're significantly under budget and have many periods left
            if total_corrected < remaining_budget and remaining_periods > 10:
                # Scale up conservatively - don't use more than expected per period
                expected_per_period = total_budget / len(time_periods)
                max_allocation = expected_per_period * 1.2  # Allow 20% variance
                if total_corrected < max_allocation:
                    scale_factor = min(remaining_budget / total_corrected, max_allocation / total_corrected)
                    for channel_name in corrected_allocation:
                        corrected_allocation[channel_name] *= scale_factor
        
        return corrected_allocation

