"""Logging system for budget consumption tracking."""

import logging
from typing import List, Dict
from datetime import datetime
from dataclasses import dataclass, asdict
import json

from .scheduler import AllocationRecord, ScheduleEntry


@dataclass
class PacingLogEntry:
    """Log entry for pacing status."""
    timestamp: datetime
    period_index: int
    expected_spent: float
    actual_spent: float
    pacing_ratio: float
    remaining_budget: float
    channel_breakdown: Dict[str, float]


class BudgetLogger:
    """Logs budget consumption and pacing corrections."""
    
    def __init__(self, log_file: str = None):
        """
        Args:
            log_file: Optional file path to write logs to
        """
        self.log_file = log_file
        self.logger = logging.getLogger("BudgetSimulator")
        self.logger.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # File handler if specified
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.INFO)
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
        
        self.pacing_logs: List[PacingLogEntry] = []
        self.allocation_logs: List[Dict] = []
    
    def log_allocation(
        self,
        period: datetime,
        period_index: int,
        allocation: Dict[str, float],
        spent: Dict[str, float],
        total_budget: float,
        cumulative_spent: float
    ):
        """Log budget allocation for a period."""
        expected_spent = (total_budget / (period_index + 1)) * (period_index + 1)
        pacing_ratio = cumulative_spent / expected_spent if expected_spent > 0 else 1.0
        
        log_entry = {
            "period": period.isoformat(),
            "period_index": period_index,
            "allocation": allocation,
            "spent": spent,
            "cumulative_spent": cumulative_spent,
            "remaining_budget": total_budget - cumulative_spent,
            "pacing_ratio": pacing_ratio
        }
        
        self.allocation_logs.append(log_entry)
        
        # Create pacing log entry
        pacing_entry = PacingLogEntry(
            timestamp=period,
            period_index=period_index,
            expected_spent=expected_spent,
            actual_spent=cumulative_spent,
            pacing_ratio=pacing_ratio,
            remaining_budget=total_budget - cumulative_spent,
            channel_breakdown=spent.copy()
        )
        self.pacing_logs.append(pacing_entry)
        
        # Log to console/file
        self.logger.info(
            f"Period {period_index} ({period}): "
            f"Allocated={sum(allocation.values()):.2f}, "
            f"Spent={sum(spent.values()):.2f}, "
            f"Cumulative={cumulative_spent:.2f}, "
            f"Pacing={pacing_ratio:.2f}x"
        )
    
    def log_correction(
        self,
        period: datetime,
        original_allocation: Dict[str, float],
        corrected_allocation: Dict[str, float],
        reason: str
    ):
        """Log a pacing correction."""
        self.logger.warning(
            f"Pacing correction at {period}: {reason}\n"
            f"  Original: {original_allocation}\n"
            f"  Corrected: {corrected_allocation}"
        )
    
    def log_performance(
        self,
        period: datetime,
        channel: str,
        roas: float,
        spend: float
    ):
        """Log channel performance."""
        self.logger.info(
            f"Performance at {period} - {channel}: "
            f"ROAS={roas:.2f}, Spend={spend:.2f}"
        )
    
    def export_logs(self, output_file: str):
        """Export logs to JSON file."""
        export_data = {
            "allocation_logs": self.allocation_logs,
            "pacing_logs": [
                {
                    "timestamp": entry.timestamp.isoformat(),
                    "period_index": entry.period_index,
                    "expected_spent": entry.expected_spent,
                    "actual_spent": entry.actual_spent,
                    "pacing_ratio": entry.pacing_ratio,
                    "remaining_budget": entry.remaining_budget,
                    "channel_breakdown": entry.channel_breakdown
                }
                for entry in self.pacing_logs
            ]
        }
        
        with open(output_file, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        self.logger.info(f"Logs exported to {output_file}")
    
    def get_pacing_summary(self) -> Dict:
        """Get summary of pacing performance."""
        if not self.pacing_logs:
            return {}
        
        final_log = self.pacing_logs[-1]
        return {
            "final_pacing_ratio": final_log.pacing_ratio,
            "total_expected": final_log.expected_spent,
            "total_actual": final_log.actual_spent,
            "variance": final_log.actual_spent - final_log.expected_spent,
            "variance_percent": (
                (final_log.actual_spent - final_log.expected_spent) / 
                final_log.expected_spent * 100
                if final_log.expected_spent > 0 else 0
            )
        }

