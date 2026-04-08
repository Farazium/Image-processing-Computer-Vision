"""
Source package for the Traffic Signal System.
"""

from .vehicle_detector import VehicleDetector, Detection, DetectionResult
from .kafka_producer import KafkaTrafficProducer, TrafficMessage, MockKafkaProducer, create_producer
from .signal_controller import SignalController, SignalTiming, SignalState, IntersectionSimulator
from .video_processor import VideoProcessor, VideoWriter, DisplayManager, FrameInfo

__all__ = [
    # Vehicle Detection
    "VehicleDetector",
    "Detection",
    "DetectionResult",
    
    # Kafka
    "KafkaTrafficProducer",
    "TrafficMessage",
    "MockKafkaProducer",
    "create_producer",
    
    # Signal Control
    "SignalController",
    "SignalTiming",
    "SignalState",
    "IntersectionSimulator",
    
    # Video Processing
    "VideoProcessor",
    "VideoWriter",
    "DisplayManager",
    "FrameInfo",
]
