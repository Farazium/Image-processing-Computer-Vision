"""
Configuration package for the Traffic Signal System.
"""

from .settings import settings, Settings
from .settings import (
    DetectionConfig,
    KafkaConfig,
    SignalTimingConfig,
    VideoConfig,
    LaneConfig,
    VertexAIConfig,
    GeminiConfig
)

__all__ = [
    "settings",
    "Settings",
    "DetectionConfig",
    "KafkaConfig",
    "SignalTimingConfig",
    "VideoConfig",
    "LaneConfig",
    "VertexAIConfig",
    "GeminiConfig"
]
