"""
🚦 Single Video Test - Quick & Simple
======================================

Test the traffic signal system with ONE video file.
Now with ACTUAL signal state toggling (RED/YELLOW/GREEN)!

USAGE:
------
    python test_single.py
"""

import sys
import os
import time
import cv2
from threading import Thread
from queue import Queue

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.vehicle_detector import VehicleDetector
from src.signal_controller import SignalController
from src.kafka_producer import MockKafkaProducer

# ============================================
# 📹 SET YOUR VIDEO PATH HERE
# ============================================
VIDEO_PATH = r"C:\Users\HP\Videos\Captures\traffic.mp4"
# ============================================

# ============================================
# ⚡ PERFORMANCE SETTINGS
# ============================================
FRAME_SKIP = 1          # Process every frame for real-time
RESIZE_WIDTH = 0        # 0 = no resize (needed for ROI)
USE_NANO_MODEL = True   # Use YOLOv8n (fastest)
FULLSCREEN = True       # Show video in fullscreen
BINARY_MODE = True      # True = just count vehicles, False = show car/bus/truck
# ============================================

# ============================================
# 🎯 REGION OF INTEREST (ROI) - POLYGON
# Run roi_selector.py to get coordinates!
# Only vehicles INSIDE this polygon will be counted
# ============================================
ROI_ENABLED = True      # Set to True to enable ROI

# Polygon points - run roi_selector.py and paste here
ROI_POLYGON = [(528, 356), (802, 405), (1046, 213), (912, 189), (531, 354)]
# ============================================


class TrafficSignal:
    """Manages actual traffic signal state with countdown timer."""
    
    def __init__(self):
        self.state = "RED"  # RED, GREEN, YELLOW
        self.time_remaining = 5  # Start with short red
        self.green_duration = 15
        self.yellow_duration = 3
        self.red_duration = 5  # Minimum red time
        self.last_update = time.time()
        self.vehicle_count = 0
    
    def update(self, vehicle_count: int, recommended_green: int):
        """Update signal state based on timer and traffic."""
        current_time = time.time()
        elapsed = current_time - self.last_update
        self.last_update = current_time
        self.vehicle_count = vehicle_count
        
        # Countdown timer
        self.time_remaining -= elapsed
        
        if self.time_remaining <= 0:
            self._transition(recommended_green)
    
    def _transition(self, recommended_green: int):
        """Transition to next signal state."""
        if self.state == "RED":
            # Stay RED if no traffic detected
            if self.vehicle_count == 0:
                self.time_remaining = 2  # Check again in 2 seconds
                print(f"\n🔴 SIGNAL: Staying RED (no traffic detected)")
                return
            
            # Red -> Green (only when vehicles are waiting)
            self.state = "GREEN"
            self.green_duration = recommended_green
            self.time_remaining = self.green_duration
            print(f"\n🟢 SIGNAL: GREEN for {self.green_duration}s (based on {self.vehicle_count} vehicles)")
        
        elif self.state == "GREEN":
            # Green -> Yellow
            self.state = "YELLOW"
            self.time_remaining = self.yellow_duration
            print(f"\n🟡 SIGNAL: YELLOW for {self.yellow_duration}s")
        
        elif self.state == "YELLOW":
            # Yellow -> Red
            self.state = "RED"
            # Red duration is shorter if few vehicles waiting
            self.red_duration = 5 if self.vehicle_count > 5 else 3
            self.time_remaining = self.red_duration
            print(f"\n🔴 SIGNAL: RED for {self.red_duration}s")
    
    def get_display_info(self):
        """Get info for display overlay."""
        return {
            "state": self.state,
            "time_remaining": max(0, int(self.time_remaining)),
            "green_duration": self.green_duration
        }


def point_in_polygon(x, y, polygon):
    """Check if point (x,y) is inside polygon using ray casting."""
    n = len(polygon)
    inside = False
    
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    
    return inside


def filter_by_roi(result, polygon):
    """
    Filter detections to only include those inside the polygon ROI.
    Returns a new result with filtered counts.
    """
    from dataclasses import dataclass
    from typing import List, Optional
    import numpy as np
    
    # Filter detections that are inside polygon
    filtered_detections = []
    vehicle_count = 0
    
    for detection in result.detections:
        # detection has: bbox (x1,y1,x2,y2), class_name, center, confidence
        center_x, center_y = detection.center
        
        # Check if center is inside polygon
        if point_in_polygon(center_x, center_y, polygon):
            filtered_detections.append(detection)
            vehicle_count += 1
    
    # Create new result with filtered data
    @dataclass
    class FilteredResult:
        detections: list
        vehicle_counts: dict
        total_vehicles: int
        frame: Optional[np.ndarray] = None
    
    return FilteredResult(
        detections=filtered_detections,
        vehicle_counts={"vehicle": vehicle_count},  # Binary: just vehicle count
        total_vehicles=vehicle_count,
        frame=result.frame
    )


def draw_roi(frame, polygon):
    """Draw polygon ROI on frame."""
    import numpy as np
    
    if len(polygon) < 3:
        return
    
    pts = np.array(polygon, np.int32)
    pts = pts.reshape((-1, 1, 2))
    
    # Draw polygon border
    cv2.polylines(frame, [pts], True, (0, 255, 255), 2)
    
    # Draw corner points
    for i, (x, y) in enumerate(polygon):
        cv2.circle(frame, (x, y), 5, (0, 255, 255), -1)
    
    # Label
    cv2.putText(frame, "ROI", (polygon[0][0] + 10, polygon[0][1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)


def draw_traffic_light(frame, signal_info):
    """Draw a realistic traffic light on the frame."""
    h, w = frame.shape[:2]
    
    # Position in top-right corner
    light_x = w - 100
    light_y = 60
    
    # Traffic light housing
    cv2.rectangle(frame, (light_x - 30, light_y - 10), (light_x + 30, light_y + 130), (40, 40, 40), -1)
    cv2.rectangle(frame, (light_x - 30, light_y - 10), (light_x + 30, light_y + 130), (80, 80, 80), 2)
    
    # Light colors (dim when inactive)
    red_color = (0, 0, 255) if signal_info["state"] == "RED" else (0, 0, 80)
    yellow_color = (0, 255, 255) if signal_info["state"] == "YELLOW" else (0, 80, 80)
    green_color = (0, 255, 0) if signal_info["state"] == "GREEN" else (0, 80, 0)
    
    # Draw lights
    cv2.circle(frame, (light_x, light_y + 15), 18, red_color, -1)
    cv2.circle(frame, (light_x, light_y + 55), 18, yellow_color, -1)
    cv2.circle(frame, (light_x, light_y + 95), 18, green_color, -1)
    
    # Timer display
    timer_text = f"{signal_info['time_remaining']}s"
    cv2.putText(frame, timer_text, (light_x - 20, light_y + 155),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    # State label
    state_colors = {"RED": (0, 0, 255), "YELLOW": (0, 255, 255), "GREEN": (0, 255, 0)}
    cv2.putText(frame, signal_info["state"], (light_x - 35, light_y - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, state_colors[signal_info["state"]], 2)


def run_test():
    """Run detection on the video file."""
    
    print("\n" + "=" * 50)
    print("🚦 TRAFFIC SIGNAL SYSTEM - SINGLE VIDEO TEST")
    print("=" * 50)
    
    source = VIDEO_PATH
    
    # Check if file exists
    if not os.path.exists(source):
        print(f"\n❌ ERROR: File not found: {source}")
        print("\n👉 Edit VIDEO_PATH in test_single.py to set your video path")
        return
    
    print(f"\n📹 Source: {source}")
    print(f"⚡ Performance: Skip={FRAME_SKIP}, Width={RESIZE_WIDTH}, Nano={USE_NANO_MODEL}")
    
    if ROI_ENABLED:
        print(f"🎯 ROI Enabled: Polygon with {len(ROI_POLYGON)} points")
    else:
        print("🎯 ROI: Disabled (detecting full frame)")
    
    # Initialize with faster model if enabled
    print("\n🔧 Loading YOLOv8 model...")
    
    # Override model if using nano
    if USE_NANO_MODEL:
        from config import settings
        settings.detection.model_name = "yolov8n.pt"  # Nano model - much faster!
    
    detector = VehicleDetector()
    controller = SignalController()
    producer = MockKafkaProducer()
    signal = TrafficSignal()  # Actual signal state manager
    
    # Open video
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print(f"❌ Cannot open video source!")
        return
    
    # Get video FPS for proper playback
    video_fps = cap.get(cv2.CAP_PROP_FPS) or 30
    frame_delay = int(1000 / video_fps)  # ms between frames
    
    print(f"📊 Video FPS: {video_fps:.1f}")
    print("\n✅ System ready!")
    print("\n" + "-" * 50)
    print("CONTROLS:")
    print("  Q     = Quit")
    print("  SPACE = Pause/Resume")
    print("  S     = Screenshot")
    print("-" * 50)
    print("\n🚀 Starting detection... (Press Q to quit)")
    print("\n🔴 SIGNAL: Starting with RED for 5s\n")
    
    # Create fullscreen window BEFORE loop
    window_name = "Traffic Signal System (Q=Quit, Space=Pause)"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    if FULLSCREEN:
        cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    
    frame_count = 0
    process_count = 0
    paused = False
    last_print_time = 0
    last_result = None
    last_timing = None
    fps_start = time.time()
    
    while True:
        if not paused:
            ret, frame = cap.read()
            
            if not ret:
                # Loop video
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
                if not ret:
                    break
            
            frame_count += 1
            
            # Resize for faster processing
            if RESIZE_WIDTH:
                h, w = frame.shape[:2]
                new_h = int(h * RESIZE_WIDTH / w)
                frame = cv2.resize(frame, (RESIZE_WIDTH, new_h))
            
            # Only process every Nth frame for speed
            if frame_count % FRAME_SKIP == 0:
                process_count += 1
                
                # Detect vehicles
                result = detector.detect(frame)
                
                # Filter by polygon ROI if enabled
                if ROI_ENABLED:
                    result = filter_by_roi(result, ROI_POLYGON)
                
                last_result = result
                
                # Calculate recommended signal timing
                timing = controller.calculate_green_time(result.total_vehicles)
                last_timing = timing
            
            # Use last result if we skipped this frame
            if last_result is None:
                continue
                
            result = last_result
            timing = last_timing
            
            # Update actual signal state
            signal.update(result.total_vehicles, timing.green_time)
            signal_info = signal.get_display_info()
            
            # Draw detections on frame
            output = detector.draw_detections(frame, result)
            
            # Draw polygon ROI if enabled
            if ROI_ENABLED:
                draw_roi(output, ROI_POLYGON)
            
            # Add info overlay
            h, w = output.shape[:2]
            
            # Top bar - show signal state prominently
            bar_color = {"RED": (0, 0, 180), "YELLOW": (0, 180, 180), "GREEN": (0, 180, 0)}
            cv2.rectangle(output, (0, 0), (w, 45), bar_color[signal_info["state"]], -1)
            
            # Calculate actual FPS
            elapsed = time.time() - fps_start
            actual_fps = frame_count / elapsed if elapsed > 0 else 0
            
            status_text = f"{signal_info['state']} {signal_info['time_remaining']}s | Vehicles: {result.total_vehicles} | FPS: {actual_fps:.0f}"
            cv2.putText(output, status_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Draw traffic light
            draw_traffic_light(output, signal_info)
            
            # Bottom bar - binary mode shows just "Vehicles: X"
            if BINARY_MODE:
                display_text = f"Vehicles in ROI: {result.total_vehicles}"
            else:
                display_text = " | ".join([f"{k}: {v}" for k, v in result.vehicle_counts.items() if v > 0])
            
            if display_text:
                cv2.rectangle(output, (0, h-35), (w, h), (0, 0, 0), -1)
                cv2.putText(output, display_text, (10, h-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            # Print status every second
            current_time = time.time()
            if current_time - last_print_time >= 1.0:
                state_emoji = {"RED": "🔴", "YELLOW": "🟡", "GREEN": "🟢"}
                print(f"{state_emoji[signal_info['state']]} {signal_info['state']:6} {signal_info['time_remaining']:2}s | Vehicles: {result.total_vehicles:2d} | FPS: {actual_fps:.0f}")
                
                # Publish to Kafka
                producer.publish_traffic_data(
                    lane_id="A",
                    vehicle_count=result.total_vehicles,
                    recommended_green_time=timing.green_time,
                    vehicle_breakdown={"vehicle": result.total_vehicles}
                )
                last_print_time = current_time
        
        # Show frame
        cv2.imshow(window_name, output)
        
        # Handle keys - use shorter delay for responsiveness
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q') or key == 27:  # Q or ESC
            break
        elif key == ord(' '):  # Space
            paused = not paused
            print("⏸️  PAUSED" if paused else "▶️  RESUMED")
        elif key == ord('s'):  # Screenshot
            filename = f"screenshot_{time.strftime('%H%M%S')}.jpg"
            cv2.imwrite(filename, output)
            print(f"📸 Saved: {filename}")
    
    # Cleanup
    cap.release()
    cv2.destroyAllWindows()
    
    print("\n" + "=" * 50)
    print(f"✅ Test complete! Processed {process_count} detections from {frame_count} frames")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    run_test()
