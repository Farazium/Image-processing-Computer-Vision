"""
Video Processor Module

This module handles video ingestion and frame processing using OpenCV.
Supports webcam, video files, and RTSP streams.

Provides efficient frame extraction with configurable FPS.
"""

import cv2
import numpy as np
from typing import Generator, Optional, Tuple, Callable
from dataclasses import dataclass
import time
import logging

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import settings

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FrameInfo:
    """
    Metadata for a video frame.
    
    Attributes:
        frame_number: Sequential frame number
        timestamp: Time in seconds from video start
        fps: Current processing FPS
        original_size: Original frame dimensions (width, height)
    """
    frame_number: int
    timestamp: float
    fps: float
    original_size: Tuple[int, int]


class VideoProcessor:
    """
    Video ingestion and processing handler.
    
    Supports multiple video sources:
    - Webcam (source="0", "1", etc.)
    - Video file (source="/path/to/video.mp4")
    - RTSP stream (source="rtsp://...")
    
    Example:
        processor = VideoProcessor("0")  # Webcam
        for frame, info in processor.process_frames():
            # Process each frame
            cv2.imshow("Frame", frame)
    """
    
    def __init__(self, source: str = None, config=None):
        """
        Initialize video processor.
        
        Args:
            source: Video source (webcam index, file path, or URL)
            config: VideoConfig instance (uses global settings if None)
        """
        self.config = config or settings.video
        self.source = source or self.config.source
        
        # Convert "0", "1" to integers for webcam
        if self.source.isdigit():
            self.source = int(self.source)
        
        self.cap = None
        self.is_running = False
        self.frame_count = 0
        self.start_time = None
        
        # FPS tracking
        self.fps_counter = 0
        self.fps_start_time = None
        self.current_fps = 0.0
        
        logger.info(f"🎥 Video source: {self.source}")
    
    def open(self) -> bool:
        """
        Open video source.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.cap = cv2.VideoCapture(self.source)
            
            if not self.cap.isOpened():
                logger.error(f"❌ Failed to open video source: {self.source}")
                return False
            
            # Get video properties
            self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            self.source_fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
            
            logger.info(f"✅ Opened video: {self.width}x{self.height} @ {self.source_fps:.1f} FPS")
            
            self.is_running = True
            self.start_time = time.time()
            self.fps_start_time = time.time()
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error opening video: {e}")
            return False
    
    def read_frame(self) -> Tuple[bool, Optional[np.ndarray], Optional[FrameInfo]]:
        """
        Read a single frame from the video source.
        
        Returns:
            Tuple of (success, frame, frame_info)
        """
        if not self.cap or not self.is_running:
            return False, None, None
        
        ret, frame = self.cap.read()
        
        if not ret:
            return False, None, None
        
        self.frame_count += 1
        self._update_fps()
        
        # Resize if configured
        if self.config.resize:
            frame = cv2.resize(frame, self.config.resize)
        
        info = FrameInfo(
            frame_number=self.frame_count,
            timestamp=time.time() - self.start_time,
            fps=self.current_fps,
            original_size=(self.width, self.height)
        )
        
        return True, frame, info
    
    def _update_fps(self):
        """Update FPS counter."""
        self.fps_counter += 1
        elapsed = time.time() - self.fps_start_time
        
        if elapsed >= 1.0:  # Update every second
            self.current_fps = self.fps_counter / elapsed
            self.fps_counter = 0
            self.fps_start_time = time.time()
    
    def process_frames(
        self,
        frame_callback: Optional[Callable] = None,
        skip_frames: int = None
    ) -> Generator[Tuple[np.ndarray, FrameInfo], None, None]:
        """
        Generator that yields processed frames.
        
        Args:
            frame_callback: Optional callback function for each frame
            skip_frames: Skip N frames between processing (for performance)
        
        Yields:
            Tuple of (frame, frame_info)
        """
        if not self.open():
            return
        
        # Calculate frame skip for target FPS
        if skip_frames is None:
            skip_frames = max(0, int(self.source_fps / self.config.target_fps) - 1)
        
        frame_idx = 0
        
        try:
            while self.is_running:
                ret, frame, info = self.read_frame()
                
                if not ret:
                    # For video files, check if we've reached the end
                    if isinstance(self.source, str) and not self.source.startswith("rtsp"):
                        logger.info("📼 End of video file")
                    break
                
                # Skip frames if needed
                frame_idx += 1
                if frame_idx % (skip_frames + 1) != 0:
                    continue
                
                # Apply callback if provided
                if frame_callback:
                    frame = frame_callback(frame, info)
                
                yield frame, info
                
        except KeyboardInterrupt:
            logger.info("⏹️ Processing interrupted by user")
        finally:
            self.close()
    
    def close(self):
        """Release video resources."""
        self.is_running = False
        if self.cap:
            self.cap.release()
            logger.info("🔌 Video source closed")
    
    def get_frame_dimensions(self) -> Tuple[int, int]:
        """Get current frame dimensions (after resize)."""
        if self.config.resize:
            return self.config.resize
        return (self.width, self.height)


class VideoWriter:
    """
    Video output writer.
    
    Saves processed frames to video file.
    """
    
    def __init__(self, output_path: str, fps: float = 30.0, frame_size: Tuple[int, int] = None):
        """
        Initialize video writer.
        
        Args:
            output_path: Path to output video file
            fps: Output video FPS
            frame_size: Frame dimensions (width, height)
        """
        self.output_path = output_path
        self.fps = fps
        self.frame_size = frame_size
        self.writer = None
        
        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    
    def write(self, frame: np.ndarray):
        """Write a frame to the video file."""
        if self.writer is None:
            h, w = frame.shape[:2]
            self.frame_size = (w, h)
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            self.writer = cv2.VideoWriter(
                self.output_path, fourcc, self.fps, self.frame_size
            )
            logger.info(f"📹 Started recording to: {self.output_path}")
        
        self.writer.write(frame)
    
    def close(self):
        """Release video writer."""
        if self.writer:
            self.writer.release()
            logger.info(f"💾 Saved video: {self.output_path}")


class DisplayManager:
    """
    Manages OpenCV display windows.
    
    Provides consistent window management and keyboard handling.
    """
    
    def __init__(self, window_name: str = "Traffic Signal System"):
        """
        Initialize display manager.
        
        Args:
            window_name: Name of the display window
        """
        self.window_name = window_name
        self.is_active = True
    
    def show(self, frame: np.ndarray) -> bool:
        """
        Display frame and handle keyboard input.
        
        Args:
            frame: Frame to display
        
        Returns:
            True to continue, False to quit
        """
        cv2.imshow(self.window_name, frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q') or key == 27:  # 'q' or ESC
            self.is_active = False
            return False
        elif key == ord('p'):  # Pause
            logger.info("⏸️ Paused. Press any key to continue...")
            cv2.waitKey(0)
        elif key == ord('s'):  # Screenshot
            filename = f"screenshot_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(filename, frame)
            logger.info(f"📸 Screenshot saved: {filename}")
        
        return True
    
    def close(self):
        """Close all windows."""
        cv2.destroyAllWindows()
        logger.info("🖼️ Display closed")


def draw_info_overlay(
    frame: np.ndarray,
    info: FrameInfo,
    extra_text: str = None
) -> np.ndarray:
    """
    Draw information overlay on frame.
    
    Args:
        frame: Input frame
        info: Frame metadata
        extra_text: Additional text to display
    
    Returns:
        Frame with overlay
    """
    output = frame.copy()
    h, w = output.shape[:2]
    
    # Draw semi-transparent bar at top
    overlay = output.copy()
    cv2.rectangle(overlay, (0, 0), (w, 35), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.5, output, 0.5, 0, output)
    
    # Draw info text
    text = f"Frame: {info.frame_number} | FPS: {info.fps:.1f} | Time: {info.timestamp:.1f}s"
    cv2.putText(output, text, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    # Draw extra text at bottom if provided
    if extra_text:
        cv2.rectangle(output, (0, h-35), (w, h), (0, 0, 0), -1)
        cv2.putText(output, extra_text, (10, h-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    return output


if __name__ == "__main__":
    # Test video processor
    print("🎥 Video Processor Test Mode")
    print("Press 'q' to quit, 'p' to pause, 's' for screenshot")
    
    # Use webcam for testing
    processor = VideoProcessor("0")
    display = DisplayManager("Video Test")
    
    for frame, info in processor.process_frames():
        # Add overlay
        frame = draw_info_overlay(frame, info)
        
        # Display
        if not display.show(frame):
            break
    
    display.close()
    print("✅ Test complete!")
