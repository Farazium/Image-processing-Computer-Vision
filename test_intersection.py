"""
🚦 Multi-Camera Intersection Test
==================================

Easy testing with multiple video feeds simulating a real intersection.

USAGE:
------
1. Download 4 traffic videos and place them in the 'videos' folder
2. Run: python test_intersection.py

Or specify videos directly:
    python test_intersection.py --north video1.mp4 --south video2.mp4 --east video3.mp4 --west video4.mp4
"""

import argparse
import sys
import os
import time
import threading
from queue import Queue
from typing import Dict, Optional
import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.vehicle_detector import VehicleDetector
from src.signal_controller import SignalController
from src.kafka_producer import MockKafkaProducer


class CameraFeed:
    """Handles a single camera feed (video file)."""
    
    def __init__(self, lane_id: str, video_path: str, detector: VehicleDetector):
        self.lane_id = lane_id
        self.video_path = video_path
        self.detector = detector
        self.cap = None
        self.latest_count = 0
        self.latest_breakdown = {}
        self.is_running = False
        self.frame = None
    
    def open(self) -> bool:
        if not os.path.exists(self.video_path):
            print(f"  ❌ Video not found: {self.video_path}")
            return False
        
        self.cap = cv2.VideoCapture(self.video_path)
        if not self.cap.isOpened():
            print(f"  ❌ Cannot open: {self.video_path}")
            return False
        
        self.is_running = True
        print(f"  ✅ {self.lane_id}: {self.video_path}")
        return True
    
    def read_and_detect(self) -> bool:
        if not self.cap or not self.is_running:
            return False
        
        ret, frame = self.cap.read()
        if not ret:
            # Loop video
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()
            if not ret:
                return False
        
        # Resize for consistency
        frame = cv2.resize(frame, (640, 480))
        
        # Detect vehicles
        result = self.detector.detect(frame)
        self.latest_count = result.total_vehicles
        self.latest_breakdown = result.vehicle_counts
        
        # Draw detections
        self.frame = self.detector.draw_detections(frame, result)
        
        # Add lane label
        cv2.putText(self.frame, f"Lane: {self.lane_id}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.putText(self.frame, f"Vehicles: {self.latest_count}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return True
    
    def close(self):
        self.is_running = False
        if self.cap:
            self.cap.release()


def create_intersection_view(feeds: Dict[str, CameraFeed], signal_info: Dict[str, int]) -> Optional[any]:
    """Create a 2x2 grid view of all cameras."""
    frames = []
    
    # Get frames in order: North, South, East, West
    order = ["North", "South", "East", "West"]
    
    for lane_id in order:
        if lane_id in feeds and feeds[lane_id].frame is not None:
            frame = feeds[lane_id].frame.copy()
            
            # Add signal timing overlay
            green_time = signal_info.get(lane_id, 0)
            cv2.putText(frame, f"Green: {green_time}s", (10, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            frames.append(frame)
        else:
            # Placeholder for missing feed
            placeholder = create_placeholder(lane_id)
            frames.append(placeholder)
    
    if len(frames) < 4:
        return None
    
    # Create 2x2 grid
    top_row = cv2.hconcat([frames[0], frames[1]])     # North, South
    bottom_row = cv2.hconcat([frames[2], frames[3]])  # East, West
    grid = cv2.vconcat([top_row, bottom_row])
    
    return grid


def create_placeholder(lane_id: str) -> any:
    """Create placeholder image for missing camera."""
    import numpy as np
    placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(placeholder, f"{lane_id} Camera", (200, 220),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (100, 100, 100), 2)
    cv2.putText(placeholder, "No Video", (230, 260),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (100, 100, 100), 2)
    return placeholder


def print_status_table(feeds: Dict[str, CameraFeed], signal_info: Dict[str, int]):
    """Print intersection status to console."""
    print("\n" + "=" * 60)
    print("🚦 INTERSECTION STATUS")
    print("=" * 60)
    print(f"{'Lane':<10} {'Vehicles':<12} {'Green Time':<12} {'Breakdown'}")
    print("-" * 60)
    
    for lane_id, feed in feeds.items():
        count = feed.latest_count
        green = signal_info.get(lane_id, 0)
        breakdown = ", ".join([f"{k}:{v}" for k, v in feed.latest_breakdown.items() if v > 0])
        print(f"{lane_id:<10} {count:<12} {green}s{'':<10} {breakdown}")
    
    print("=" * 60)


def run_intersection_test(video_paths: Dict[str, str], show_display: bool = True):
    """
    Run the multi-camera intersection test.
    
    Args:
        video_paths: Dict mapping lane names to video file paths
                    e.g., {"North": "video1.mp4", "South": "video2.mp4", ...}
    """
    print("\n" + "=" * 60)
    print("🚦 MULTI-CAMERA INTERSECTION TEST")
    print("=" * 60)
    
    # Initialize components
    print("\n📦 Loading YOLOv8 model...")
    detector = VehicleDetector()
    controller = SignalController()
    producer = MockKafkaProducer()
    
    # Initialize camera feeds
    print("\n📹 Opening video feeds...")
    feeds: Dict[str, CameraFeed] = {}
    
    for lane_id, video_path in video_paths.items():
        feed = CameraFeed(lane_id, video_path, detector)
        if feed.open():
            feeds[lane_id] = feed
    
    if not feeds:
        print("\n❌ No valid video feeds! Please check your video paths.")
        return
    
    print(f"\n✅ {len(feeds)} cameras active")
    print("\n🚀 Starting intersection monitoring...")
    print("   Press 'q' to quit, 's' for screenshot\n")
    
    frame_count = 0
    last_publish_time = 0
    
    try:
        while True:
            frame_count += 1
            signal_info = {}
            
            # Process each camera
            for lane_id, feed in feeds.items():
                if not feed.read_and_detect():
                    continue
                
                # Calculate signal timing
                timing = controller.calculate_green_time(feed.latest_count)
                signal_info[lane_id] = timing.green_time
            
            # Publish to Kafka every second
            current_time = time.time()
            if current_time - last_publish_time >= 1.0:
                for lane_id, feed in feeds.items():
                    producer.publish_traffic_data(
                        lane_id=lane_id,
                        vehicle_count=feed.latest_count,
                        recommended_green_time=signal_info.get(lane_id, 15),
                        vehicle_breakdown=feed.latest_breakdown,
                        intersection_id="INTERSECTION_001"
                    )
                last_publish_time = current_time
                
                # Print status every 2 seconds
                if frame_count % 20 == 0:
                    print_status_table(feeds, signal_info)
            
            # Display
            if show_display:
                grid = create_intersection_view(feeds, signal_info)
                if grid is not None:
                    # Resize for display
                    display = cv2.resize(grid, (1280, 960))
                    cv2.imshow("Intersection View (Press Q to quit)", display)
                    
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        break
                    elif key == ord('s'):
                        filename = f"intersection_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
                        cv2.imwrite(filename, grid)
                        print(f"📸 Screenshot saved: {filename}")
            
            # Small delay
            time.sleep(0.03)
    
    except KeyboardInterrupt:
        print("\n⏹️ Stopped by user")
    
    finally:
        # Cleanup
        for feed in feeds.values():
            feed.close()
        cv2.destroyAllWindows()
        
        print("\n✅ Test complete!")


def find_videos_in_folder(folder: str = "videos") -> Dict[str, str]:
    """Auto-detect videos in the videos folder."""
    video_dir = os.path.join(os.path.dirname(__file__), folder)
    
    if not os.path.exists(video_dir):
        os.makedirs(video_dir)
        return {}
    
    videos = {}
    lanes = ["North", "South", "East", "West"]
    extensions = ('.mp4', '.avi', '.mov', '.mkv', '.webm')
    
    video_files = [f for f in os.listdir(video_dir) if f.lower().endswith(extensions)]
    video_files.sort()
    
    for i, video_file in enumerate(video_files[:4]):
        lane = lanes[i] if i < len(lanes) else f"Lane_{i+1}"
        videos[lane] = os.path.join(video_dir, video_file)
    
    return videos


def interactive_setup() -> Dict[str, str]:
    """Interactive setup for video paths."""
    print("\n" + "=" * 60)
    print("🎥 INTERSECTION VIDEO SETUP")
    print("=" * 60)
    print("""
You can provide videos in two ways:

  1. AUTO-DETECT: Place videos in the 'videos' folder
     └── videos/
         ├── traffic1.mp4  → North
         ├── traffic2.mp4  → South  
         ├── traffic3.mp4  → East
         └── traffic4.mp4  → West

  2. MANUAL: Enter paths when prompted

""")
    
    # Check for auto-detect
    auto_videos = find_videos_in_folder()
    
    if auto_videos:
        print(f"📂 Found {len(auto_videos)} videos in 'videos' folder:")
        for lane, path in auto_videos.items():
            print(f"   • {lane}: {os.path.basename(path)}")
        
        choice = input("\nUse these videos? (Y/n): ").strip().lower()
        if choice != 'n':
            return auto_videos
    
    # Manual input
    print("\n📝 Enter video paths (or press Enter to skip):\n")
    
    videos = {}
    lanes = ["North", "South", "East", "West"]
    
    for lane in lanes:
        path = input(f"   {lane} camera video: ").strip().strip('"')
        if path and os.path.exists(path):
            videos[lane] = path
        elif path:
            print(f"   ⚠️  File not found: {path}")
    
    return videos


def main():
    parser = argparse.ArgumentParser(
        description="Test intersection with multiple camera feeds",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
EXAMPLES:
---------
  # Auto-detect videos in 'videos' folder
  python test_intersection.py

  # Specify videos directly
  python test_intersection.py --north north.mp4 --south south.mp4 --east east.mp4 --west west.mp4

  # Use same video for all lanes (for testing)
  python test_intersection.py --all traffic.mp4

SETUP:
------
  1. Download traffic videos from:
     - https://www.pexels.com/search/videos/traffic/
     - https://pixabay.com/videos/search/traffic/
  
  2. Place them in the 'videos' folder or specify paths directly
        """
    )
    
    parser.add_argument("--north", "-n", type=str, help="North camera video path")
    parser.add_argument("--south", "-s", type=str, help="South camera video path")
    parser.add_argument("--east", "-e", type=str, help="East camera video path")
    parser.add_argument("--west", "-w", type=str, help="West camera video path")
    parser.add_argument("--all", "-a", type=str, help="Use same video for all cameras")
    parser.add_argument("--no-display", action="store_true", help="Disable visual display")
    
    args = parser.parse_args()
    
    # Determine video sources
    if args.all:
        # Same video for all lanes
        videos = {
            "North": args.all,
            "South": args.all,
            "East": args.all,
            "West": args.all
        }
    elif any([args.north, args.south, args.east, args.west]):
        # Specific videos provided
        videos = {}
        if args.north: videos["North"] = args.north
        if args.south: videos["South"] = args.south
        if args.east: videos["East"] = args.east
        if args.west: videos["West"] = args.west
    else:
        # Interactive setup
        videos = interactive_setup()
    
    if not videos:
        print("\n❌ No videos provided!")
        print("\n📥 Download sample traffic videos and place them in the 'videos' folder.")
        print("   Or run: python test_intersection.py --help")
        
        # Create videos folder if needed
        videos_dir = os.path.join(os.path.dirname(__file__), "videos")
        if not os.path.exists(videos_dir):
            os.makedirs(videos_dir)
            print(f"\n📁 Created folder: {videos_dir}")
            print("   Place your traffic videos here and run again!")
        return
    
    # Run the test
    run_intersection_test(videos, show_display=not args.no_display)


if __name__ == "__main__":
    main()
