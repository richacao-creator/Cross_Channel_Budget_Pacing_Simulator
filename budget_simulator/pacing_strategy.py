"""Pacing strategies for budget allocation."""

from abc import ABC, abstractmethod
from typing import List, Dict
from datetime import datetime, timedelta
import numpy as np

from .channel import Channel


class PacingStrategy(ABC):
    """Base class for pacing strategies."""
    
    @abstractmethod
    def calculate_allocation(
        self,
        total_budget: float,
        channels: List[Channel],
        time_periods: List[datetime],
        current_period: int,
        spent_so_far: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Calculate budget allocation for each channel.
        
        Args:
            total_budget: Total budget to allocate
            channels: List of available channels
            time_periods: List of all time periods in the simulation
            current_period: Current period index
            spent_so_far: Dictionary of channel -> amount spent so far
            
        Returns:
            Dictionary mapping channel names to allocated budget
        """
        pass


class EvenPacingStrategy(PacingStrategy):
    """Allocates budget evenly across channels and time."""
    
    def calculate_allocation(
        self,
        total_budget: float,
        channels: List[Channel],
        time_periods: List[datetime],
        current_period: int,
        spent_so_far: Dict[str, float]
    ) -> Dict[str, float]:
        """Even distribution across channels and remaining time."""
        remaining_periods = len(time_periods) - current_period
        if remaining_periods <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        total_spent = sum(spent_so_far.values())
        remaining_budget = total_budget - total_spent
        
        if remaining_budget <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        # Even split across channels
        per_channel = remaining_budget / len(channels)
        # Even split across remaining periods
        per_period = per_channel / remaining_periods
        
        allocation = {}
        for channel in channels:
            # Check constraints
            allocated = per_period
            if channel.max_daily_budget:
                # Convert daily budget to hourly (divide by 24)
                max_hourly = channel.max_daily_budget / 24.0
                allocated = min(allocated, max_hourly)
            if channel.min_daily_budget:
                min_hourly = channel.min_daily_budget / 24.0
                allocated = max(allocated, min_hourly)
            allocation[channel.name] = max(0.0, allocated)  # Ensure non-negative
        
        return allocation


class WeightedPacingStrategy(PacingStrategy):
    """Allocates budget based on predefined channel weights."""
    
    def __init__(self, weights: Dict[str, float]):
        """
        Args:
            weights: Dictionary mapping channel names to weights (should sum to ~1.0)
        """
        self.weights = weights
    
    def calculate_allocation(
        self,
        total_budget: float,
        channels: List[Channel],
        time_periods: List[datetime],
        current_period: int,
        spent_so_far: Dict[str, float]
    ) -> Dict[str, float]:
        """Weighted distribution based on predefined weights."""
        remaining_periods = len(time_periods) - current_period
        if remaining_periods <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        total_spent = sum(spent_so_far.values())
        remaining_budget = total_budget - total_spent
        
        if remaining_budget <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        # Normalize weights
        total_weight = sum(self.weights.get(ch.name, 0.0) for ch in channels)
        if total_weight == 0:
            # Fallback to even if no weights defined
            total_weight = len(channels)
            default_weight = 1.0
        else:
            default_weight = 0.0
        
        allocation = {}
        for channel in channels:
            weight = self.weights.get(channel.name, default_weight)
            if total_weight > 0:
                weight = weight / total_weight
            
            per_channel = remaining_budget * weight
            per_period = per_channel / remaining_periods
            
            # Check constraints
            allocated = per_period
            if channel.max_daily_budget:
                # Convert daily budget to hourly (divide by 24)
                max_hourly = channel.max_daily_budget / 24.0
                allocated = min(allocated, max_hourly)
            if channel.min_daily_budget:
                min_hourly = channel.min_daily_budget / 24.0
                allocated = max(allocated, min_hourly)
            allocation[channel.name] = max(0.0, allocated)  # Ensure non-negative
        
        return allocation


class PerformanceBasedPacingStrategy(PacingStrategy):
    """Allocates budget based on channel performance scores."""
    
    def __init__(self, performance_decay: float = 0.1):
        """
        Args:
            performance_decay: Factor to reduce allocation for underperforming channels
        """
        self.performance_decay = performance_decay
    
    def calculate_allocation(
        self,
        total_budget: float,
        channels: List[Channel],
        time_periods: List[datetime],
        current_period: int,
        spent_so_far: Dict[str, float]
    ) -> Dict[str, float]:
        """Performance-based allocation with dynamic adjustment."""
        remaining_periods = len(time_periods) - current_period
        if remaining_periods <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        total_spent = sum(spent_so_far.values())
        remaining_budget = total_budget - total_spent
        
        if remaining_budget <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        # Calculate performance scores
        performance_scores = {}
        for channel in channels:
            base_score = channel.get_performance_score()
            
            # Adjust based on actual performance if we have spend data
            if channel.name in spent_so_far and spent_so_far[channel.name] > 0:
                # In a real system, we'd use actual ROAS here
                # For simulation, we'll use the theoretical ROAS
                roas = channel.calculate_roas(spent_so_far[channel.name])
                # Boost score if performing well, reduce if not
                performance_multiplier = min(roas / 2.0, 2.0)  # Cap at 2x
                base_score *= performance_multiplier
            
            performance_scores[channel.name] = base_score
        
        # Normalize scores to weights
        total_score = sum(performance_scores.values())
        if total_score == 0:
            # Fallback to even distribution
            weights = {ch.name: 1.0 / len(channels) for ch in channels}
        else:
            weights = {
                name: score / total_score
                for name, score in performance_scores.items()
            }
        
        allocation = {}
        for channel in channels:
            weight = weights[channel.name]
            per_channel = remaining_budget * weight
            per_period = per_channel / remaining_periods
            
            # Check constraints
            allocated = per_period
            if channel.max_daily_budget:
                # Convert daily budget to hourly (divide by 24)
                max_hourly = channel.max_daily_budget / 24.0
                allocated = min(allocated, max_hourly)
            if channel.min_daily_budget:
                min_hourly = channel.min_daily_budget / 24.0
                allocated = max(allocated, min_hourly)
            allocation[channel.name] = max(0.0, allocated)  # Ensure non-negative
        
        return allocation


class LinearProgrammingPacingStrategy(PacingStrategy):
    """Uses linear programming to optimize budget allocation."""
    
    def __init__(self, objective: str = "maximize_roas"):
        """
        Args:
            objective: Optimization objective ("maximize_roas" or "minimize_cost")
        """
        self.objective = objective
    
    def calculate_allocation(
        self,
        total_budget: float,
        channels: List[Channel],
        time_periods: List[datetime],
        current_period: int,
        spent_so_far: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Optimize allocation using linear programming approach.
        Simplified version - in production would use scipy.optimize.linprog
        """
        remaining_periods = len(time_periods) - current_period
        if remaining_periods <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        total_spent = sum(spent_so_far.values())
        remaining_budget = total_budget - total_spent
        
        if remaining_budget <= 0:
            return {ch.name: 0.0 for ch in channels}
        
        # Build optimization problem
        # Objective: maximize sum of (ROAS * spend) for each channel
        # Constraints: sum of spend <= remaining_budget, min/max per channel
        
        # Calculate expected ROAS for each channel
        channel_values = {}
        for channel in channels:
            # Estimate ROAS based on performance
            test_spend = remaining_budget / len(channels)
            roas = channel.calculate_roas(test_spend)
            channel_values[channel.name] = roas
        
        # Sort by value (ROAS)
        sorted_channels = sorted(
            channels,
            key=lambda ch: channel_values[ch.name],
            reverse=True
        )
        
        # Allocate greedily, respecting constraints
        allocation = {ch.name: 0.0 for ch in channels}
        budget_remaining = remaining_budget / remaining_periods
        
        for channel in sorted_channels:
            if budget_remaining <= 0:
                break
            
            # Calculate optimal allocation for this channel
            max_allocation = budget_remaining
            
            # Apply constraints - convert daily to hourly
            if channel.max_daily_budget:
                max_hourly = channel.max_daily_budget / 24.0
                max_allocation = min(max_allocation, max_hourly)
            if channel.min_daily_budget:
                min_hourly = channel.min_daily_budget / 24.0
                max_allocation = max(max_allocation, min_hourly)
            
            # Allocate based on value
            value_ratio = channel_values[channel.name] / sum(channel_values.values())
            allocated = min(budget_remaining * value_ratio, max_allocation)
            
            allocation[channel.name] = max(0.0, allocated)  # Ensure non-negative
            budget_remaining -= allocated
        
        # Redistribute any remaining budget
        if budget_remaining > 0:
            for channel in sorted_channels:
                if budget_remaining <= 0:
                    break
                additional = min(
                    budget_remaining,
                    (channel.max_daily_budget or float('inf')) - allocation[channel.name]
                )
                allocation[channel.name] += additional
                budget_remaining -= additional
        
        return allocation

