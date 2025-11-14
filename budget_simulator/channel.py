"""Channel definitions and performance metrics."""

from dataclasses import dataclass, field
from typing import Dict, Optional
from enum import Enum


class ChannelType(Enum):
    """Types of advertising channels."""
    SEARCH = "Search"
    SOCIAL = "Social"
    DISPLAY = "Display"


@dataclass
class Channel:
    """Represents an advertising channel with performance characteristics."""
    
    name: str
    channel_type: ChannelType
    base_cpc: float  # Cost per click
    base_ctr: float  # Click-through rate
    base_conversion_rate: float  # Conversion rate
    max_daily_budget: Optional[float] = None  # Optional daily cap
    min_daily_budget: Optional[float] = None  # Optional daily minimum
    
    def calculate_roas(self, spend: float) -> float:
        """Calculate Return on Ad Spend (ROAS) for a given spend."""
        clicks = (spend / self.base_cpc) if self.base_cpc > 0 else 0
        conversions = clicks * self.base_ctr * self.base_conversion_rate
        revenue = conversions * 100  # Assuming $100 per conversion
        return revenue / spend if spend > 0 else 0
    
    def get_performance_score(self) -> float:
        """Get a normalized performance score for this channel."""
        # Higher CTR and conversion rate = better performance
        return self.base_ctr * self.base_conversion_rate * (1.0 / max(self.base_cpc, 0.01))

