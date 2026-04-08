"""
Configuration settings for the AI-Driven Adaptive Traffic Signal System.

This module contains all configurable parameters for:
- YOLOv8 detection settings
- Kafka connection settings
- Traffic signal timing rules
- Video processing parameters
"""

from dataclasses import dataclass, field
from typing import List, Dict
import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()


@dataclass
class DetectionConfig:
    """Configuration for YOLOv8 vehicle detection."""
    
    # YOLOv8 model variant (pretrained on COCO)
    model_name: str = "yolov8s.pt"
    
    # Confidence threshold for detections
    confidence_threshold: float = 0.5
    
    # IOU threshold for NMS
    iou_threshold: float = 0.45
    
    # Vehicle classes from COCO dataset
    # Class IDs: car=2, motorcycle=3, bus=5, truck=7
    vehicle_classes: Dict[int, str] = field(default_factory=lambda: {
        2: "car",
        3: "motorcycle",
        5: "bus",
        7: "truck"
    })
    
    # Use CPU by default (change to "cuda" or "0" if you have GPU)
    device: str = "cpu"
    
    # Image size for inference
    img_size: int = 640


@dataclass
class KafkaConfig:
    """Configuration for Confluent Kafka producer."""
    
    # Kafka broker address (use Confluent Cloud or local)
    bootstrap_servers: str = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    
    # Topic for traffic data
    topic: str = os.environ.get("KAFKA_TOPIC", "traffic-signals")
    
    # Optional: Confluent Cloud credentials
    api_key: str = os.environ.get("KAFKA_API_KEY", "")
    api_secret: str = os.environ.get("KAFKA_API_SECRET", "")
    
    # Producer settings
    acks: str = "all"
    retries: int = 3
    
    # Enable/disable Kafka (for local testing without Kafka)
    enabled: bool = os.environ.get("KAFKA_ENABLED", "false").lower() == "true"


@dataclass
class SignalTimingConfig:
    """Configuration for traffic signal timing logic."""
    
    # Rule-based timing thresholds
    # Format: (min_vehicles, max_vehicles, green_time_seconds)
    timing_rules: List[tuple] = field(default_factory=lambda: [
        (0, 5, 15),      # 0-5 vehicles → 15 sec green
        (6, 12, 30),     # 6-12 vehicles → 30 sec green
        (13, float('inf'), 45)  # 13+ vehicles → 45 sec green
    ])
    
    # Minimum green time (safety)
    min_green_time: int = 10
    
    # Maximum green time
    max_green_time: int = 60
    
    # Yellow light duration
    yellow_time: int = 3
    
    # All-red clearance time
    all_red_time: int = 2


@dataclass
class VideoConfig:
    """Configuration for video processing."""
    
    # Default video source (0 = webcam, or path to video file)
    source: str = "0"
    
    # Target FPS for processing (reduce for performance)
    target_fps: int = 10
    
    # Frame resize dimensions (width, height) - None for original
    resize: tuple = (1280, 720)
    
    # Enable visualization overlay
    show_visualization: bool = True
    
    # Save output video
    save_output: bool = False
    output_path: str = "output/detection_output.mp4"


@dataclass
class LaneConfig:
    """Configuration for lane detection zones."""
    
    # Lane ID for single-lane mode
    default_lane_id: str = "A"
    
    # Multi-lane ROI definitions (relative coordinates 0-1)
    # Format: {lane_id: (x1, y1, x2, y2)}
    lane_regions: Dict[str, tuple] = field(default_factory=lambda: {
        "A": (0.0, 0.0, 0.5, 1.0),   # Left half
        "B": (0.5, 0.0, 1.0, 1.0),   # Right half
    })
    
    # Enable multi-lane detection
    multi_lane_enabled: bool = False


class Settings:
    """Main settings container."""
    
    def __init__(self):
        self.detection = DetectionConfig()
        self.kafka = KafkaConfig()
        self.signal_timing = SignalTimingConfig()
        self.video = VideoConfig()
        self.lane = LaneConfig()
    
    def __repr__(self):
        return (
            f"Settings(\n"
            f"  detection={self.detection},\n"
            f"  kafka={self.kafka},\n"
            f"  signal_timing={self.signal_timing},\n"
            f"  video={self.video},\n"
            f"  lane={self.lane}\n"
            f")"
        )


# Global settings instance
settings = Settings()


# Future integration placeholders
class VertexAIConfig:
    """
    Placeholder for Google Vertex AI integration.
    
    Future use cases:
    - Traffic flow prediction using AutoML
    - Time-series forecasting for peak hours
    - Anomaly detection for unusual traffic patterns
    """
    project_id: str = os.environ.get("GCP_PROJECT_ID", "")
    location: str = os.environ.get("GCP_LOCATION", "us-central1")
    endpoint_id: str = os.environ.get("VERTEX_ENDPOINT_ID", "")


class GeminiConfig:
    """
    Placeholder for Google Gemini integration.
    
    Future use cases:
    - Natural language reasoning for traffic decisions
    - Explain signal timing recommendations
    - Multi-modal analysis (traffic cameras + sensor data)
    """
    api_key: str = os.environ.get("GEMINI_API_KEY", "")
    model: str = "gemini-pro"
