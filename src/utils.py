"""
Utility functions for the Traffic Signal System.
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)


def get_timestamp() -> str:
    """Get current ISO 8601 timestamp."""
    return datetime.utcnow().isoformat() + "Z"


def ensure_dir(path: str) -> str:
    """Ensure directory exists, create if not."""
    os.makedirs(path, exist_ok=True)
    return path


def save_json(data: Dict[str, Any], filepath: str):
    """Save data to JSON file."""
    ensure_dir(os.path.dirname(filepath) or ".")
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)
    logger.info(f"Saved: {filepath}")


def load_json(filepath: str) -> Dict[str, Any]:
    """Load data from JSON file."""
    with open(filepath, 'r') as f:
        return json.load(f)


def format_duration(seconds: float) -> str:
    """Format seconds as human-readable duration."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins}m {secs}s"
    else:
        hours = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        return f"{hours}h {mins}m"


class MetricsCollector:
    """
    Collects and aggregates system metrics.
    
    Useful for performance monitoring and analytics.
    """
    
    def __init__(self):
        self.metrics = {
            "vehicle_counts": [],
            "green_times": [],
            "processing_times": [],
            "timestamps": []
        }
    
    def record(self, vehicle_count: int, green_time: int, processing_time: float = None):
        """Record a single measurement."""
        self.metrics["vehicle_counts"].append(vehicle_count)
        self.metrics["green_times"].append(green_time)
        self.metrics["timestamps"].append(get_timestamp())
        if processing_time:
            self.metrics["processing_times"].append(processing_time)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics."""
        counts = self.metrics["vehicle_counts"]
        times = self.metrics["green_times"]
        
        if not counts:
            return {"error": "No data collected"}
        
        return {
            "total_samples": len(counts),
            "avg_vehicle_count": sum(counts) / len(counts),
            "max_vehicle_count": max(counts),
            "min_vehicle_count": min(counts),
            "avg_green_time": sum(times) / len(times),
            "total_green_time": sum(times)
        }
    
    def save(self, filepath: str):
        """Save metrics to file."""
        data = {
            "collected_at": get_timestamp(),
            "summary": self.get_summary(),
            "raw_data": self.metrics
        }
        save_json(data, filepath)
