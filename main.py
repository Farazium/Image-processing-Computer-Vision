"""
AI-Driven Adaptive Traffic Signal System
=========================================

Main application entry point that orchestrates:
- Video ingestion (webcam/video file)
- Vehicle detection (YOLOv8)
- Traffic density calculation
- Signal timing recommendation
- Real-time Kafka event publishing

Usage:
    python main.py                     # Use webcam
    python main.py --source video.mp4  # Use video file
    python main.py --kafka             # Enable Kafka publishing
    python main.py --help              # Show all options

Author: AI Partner Catalyst Hackathon Team
"""

import argparse
import time
import sys
import os
import cv2

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from src.vehicle_detector import VehicleDetector
from src.kafka_producer import KafkaTrafficProducer, MockKafkaProducer
from src.signal_controller import SignalController, IntersectionSimulator
from src.video_processor import VideoProcessor, DisplayManager, VideoWriter, draw_info_overlay


class TrafficSignalSystem:
    """
    Main application class for the Adaptive Traffic Signal System.
    
    Integrates all modules to provide real-time traffic monitoring
    and signal timing optimization.
    
    Flow:
        1. Capture video frame
        2. Detect vehicles using YOLOv8
        3. Count vehicles and calculate density
        4. Determine optimal signal timing
        5. Publish data to Kafka
        6. Visualize results
    """
    
    def __init__(
        self,
        source: str = "0",
        lane_id: str = "A",
        enable_kafka: bool = False,
        save_output: bool = False,
        show_display: bool = True
    ):
        """
        Initialize the traffic signal system.
        
        Args:
            source: Video source (webcam index or file path)
            lane_id: Lane identifier for this camera
            enable_kafka: Enable Kafka message publishing
            save_output: Save processed video to file
            show_display: Show visualization window
        """
        self.lane_id = lane_id
        self.show_display = show_display
        
        print("=" * 60)
        print("🚦 AI-Driven Adaptive Traffic Signal System")
        print("=" * 60)
        print(f"📍 Lane ID: {lane_id}")
        print(f"🎥 Video Source: {source}")
        print(f"📡 Kafka: {'Enabled' if enable_kafka else 'Disabled (Mock Mode)'}")
        print("=" * 60)
        
        # Initialize components
        print("\n🔧 Initializing components...")
        
        # Video processor
        self.video_processor = VideoProcessor(source)
        print("  ✓ Video processor ready")
        
        # Vehicle detector (YOLOv8)
        self.detector = VehicleDetector()
        print("  ✓ Vehicle detector ready")
        
        # Signal controller
        self.signal_controller = SignalController()
        print("  ✓ Signal controller ready")
        
        # Kafka producer
        if enable_kafka:
            settings.kafka.enabled = True
            self.kafka_producer = KafkaTrafficProducer()
        else:
            self.kafka_producer = MockKafkaProducer()
        print("  ✓ Kafka producer ready")
        
        # Display manager
        if show_display:
            self.display = DisplayManager("🚦 Traffic Signal System")
        else:
            self.display = None
        
        # Video writer (optional)
        if save_output:
            output_path = f"output/traffic_output_{time.strftime('%Y%m%d_%H%M%S')}.mp4"
            self.video_writer = VideoWriter(output_path)
        else:
            self.video_writer = None
        
        # Statistics
        self.stats = {
            "frames_processed": 0,
            "total_vehicles_detected": 0,
            "messages_published": 0,
            "start_time": None
        }
        
        # Publish interval (don't spam Kafka)
        self.last_publish_time = 0
        self.publish_interval = 1.0  # seconds
        
        print("\n✅ System initialized successfully!")
        print("-" * 60)
    
    def run(self):
        """
        Main processing loop.
        
        Processes video frames, detects vehicles, calculates timing,
        and publishes results to Kafka.
        """
        print("\n🚀 Starting traffic monitoring...")
        print("Press 'q' to quit, 'p' to pause, 's' for screenshot\n")
        
        self.stats["start_time"] = time.time()
        
        try:
            for frame, frame_info in self.video_processor.process_frames():
                # 1. Detect vehicles
                detection_result = self.detector.detect(frame)
                
                # 2. Calculate signal timing
                timing = self.signal_controller.calculate_adaptive_timing(
                    detection_result.total_vehicles,
                    detection_result.vehicle_counts
                )
                
                # 3. Publish to Kafka (rate limited)
                self._maybe_publish(detection_result, timing)
                
                # 4. Update statistics
                self.stats["frames_processed"] += 1
                self.stats["total_vehicles_detected"] += detection_result.total_vehicles
                
                # 5. Visualize
                if self.show_display or self.video_writer:
                    output_frame = self._create_visualization(
                        frame, detection_result, timing, frame_info
                    )
                    
                    if self.video_writer:
                        self.video_writer.write(output_frame)
                    
                    if self.display and not self.display.show(output_frame):
                        break
                
                # Print periodic status
                if self.stats["frames_processed"] % 30 == 0:
                    self._print_status(detection_result, timing)
        
        except KeyboardInterrupt:
            print("\n⏹️ Stopped by user")
        
        finally:
            self._shutdown()
    
    def _maybe_publish(self, detection_result, timing):
        """
        Publish to Kafka if enough time has passed.
        
        Rate limits publishing to avoid overwhelming Kafka.
        """
        current_time = time.time()
        
        if current_time - self.last_publish_time >= self.publish_interval:
            self.kafka_producer.publish_traffic_data(
                lane_id=self.lane_id,
                vehicle_count=detection_result.total_vehicles,
                recommended_green_time=timing.green_time,
                vehicle_breakdown=detection_result.vehicle_counts
            )
            self.stats["messages_published"] += 1
            self.last_publish_time = current_time
    
    def _create_visualization(self, frame, detection_result, timing, frame_info):
        """
        Create visualization frame with all overlays.
        
        Args:
            frame: Original video frame
            detection_result: Detection results
            timing: Signal timing recommendation
            frame_info: Frame metadata
        
        Returns:
            Annotated frame
        """
        # Draw detection boxes
        output = self.detector.draw_detections(frame, detection_result)
        
        # Draw signal timing info
        self._draw_timing_overlay(output, timing, detection_result)
        
        # Draw frame info
        output = draw_info_overlay(
            output, frame_info,
            f"Lane {self.lane_id} | Vehicles: {detection_result.total_vehicles} | Green: {timing.green_time}s"
        )
        
        return output
    
    def _draw_timing_overlay(self, frame, timing, detection_result):
        """Draw signal timing overlay on frame."""
        h, w = frame.shape[:2]
        
        # Draw signal box on right side
        box_x = w - 220
        box_y = 50
        box_w = 210
        box_h = 150
        
        # Semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(overlay, (box_x, box_y), (box_x + box_w, box_y + box_h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # Title
        cv2.putText(frame, "SIGNAL TIMING", (box_x + 10, box_y + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        
        # Green time
        cv2.putText(frame, f"Green Time: {timing.green_time}s", (box_x + 10, box_y + 55),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Vehicle count
        cv2.putText(frame, f"Total: {detection_result.total_vehicles}", (box_x + 10, box_y + 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Breakdown
        y_offset = 105
        for vehicle_type, count in detection_result.vehicle_counts.items():
            if count > 0:
                cv2.putText(frame, f"  {vehicle_type}: {count}", (box_x + 10, box_y + y_offset),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
                y_offset += 20
        
        # Draw traffic light indicator
        light_x = box_x + box_w - 40
        light_y = box_y + 60
        
        # Light housing
        cv2.rectangle(frame, (light_x - 15, light_y - 10), (light_x + 15, light_y + 60), (50, 50, 50), -1)
        
        # Green light (active for demo)
        cv2.circle(frame, (light_x, light_y + 40), 12, (0, 255, 0), -1)
        cv2.circle(frame, (light_x, light_y + 15), 12, (0, 50, 0), -1)  # Red (dim)
    
    def _print_status(self, detection_result, timing):
        """Print status to console."""
        elapsed = time.time() - self.stats["start_time"]
        fps = self.stats["frames_processed"] / elapsed if elapsed > 0 else 0
        
        print(f"📊 Lane {self.lane_id} | "
              f"Vehicles: {detection_result.total_vehicles} | "
              f"Green: {timing.green_time}s | "
              f"FPS: {fps:.1f} | "
              f"Published: {self.stats['messages_published']}")
    
    def _shutdown(self):
        """Clean shutdown of all components."""
        print("\n" + "=" * 60)
        print("🛑 Shutting down...")
        
        # Close Kafka producer
        self.kafka_producer.flush()
        self.kafka_producer.close()
        
        # Close video writer
        if self.video_writer:
            self.video_writer.close()
        
        # Close display
        if self.display:
            self.display.close()
        
        # Print final statistics
        elapsed = time.time() - self.stats["start_time"] if self.stats["start_time"] else 0
        
        print("\n📈 Session Statistics:")
        print(f"  • Duration: {elapsed:.1f} seconds")
        print(f"  • Frames processed: {self.stats['frames_processed']}")
        print(f"  • Total vehicles detected: {self.stats['total_vehicles_detected']}")
        print(f"  • Messages published: {self.stats['messages_published']}")
        print(f"  • Average FPS: {self.stats['frames_processed'] / elapsed:.1f}" if elapsed > 0 else "")
        print("=" * 60)
        print("✅ Shutdown complete. Goodbye!")


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="AI-Driven Adaptive Traffic Signal System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                        # Use default webcam
  python main.py --source 1             # Use second webcam
  python main.py --source video.mp4     # Process video file
  python main.py --kafka                # Enable Kafka publishing
  python main.py --lane B --save        # Lane B with video output
        """
    )
    
    parser.add_argument(
        "--source", "-s",
        type=str,
        default="0",
        help="Video source: webcam index (0, 1) or video file path"
    )
    
    parser.add_argument(
        "--lane", "-l",
        type=str,
        default="A",
        help="Lane identifier for this camera (default: A)"
    )
    
    parser.add_argument(
        "--kafka", "-k",
        action="store_true",
        help="Enable Kafka message publishing"
    )
    
    parser.add_argument(
        "--save", "-o",
        action="store_true",
        help="Save processed video to output folder"
    )
    
    parser.add_argument(
        "--no-display",
        action="store_true",
        help="Disable visualization window (headless mode)"
    )
    
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.5,
        help="Detection confidence threshold (0-1, default: 0.5)"
    )
    
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()
    
    # Update settings from arguments
    settings.detection.confidence_threshold = args.confidence
    
    # Create and run the system
    system = TrafficSignalSystem(
        source=args.source,
        lane_id=args.lane,
        enable_kafka=args.kafka,
        save_output=args.save,
        show_display=not args.no_display
    )
    
    system.run()


if __name__ == "__main__":
    main()
