"""
Vehicle Detector Module

This module provides YOLOv8-based vehicle detection and counting.
Uses pretrained COCO weights to detect: car, motorcycle, bus, truck.

No retraining required - uses Ultralytics YOLOv8s out of the box.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from ultralytics import YOLO
import cv2

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import settings


@dataclass
class Detection:
    """
    Represents a single vehicle detection.
    
    Attributes:
        class_id: COCO class ID
        class_name: Human-readable class name (car, bus, truck, motorcycle)
        confidence: Detection confidence score (0-1)
        bbox: Bounding box as (x1, y1, x2, y2)
        center: Center point of the bounding box
    """
    class_id: int
    class_name: str
    confidence: float
    bbox: Tuple[int, int, int, int]
    center: Tuple[int, int]


@dataclass
class DetectionResult:
    """
    Container for detection results from a single frame.
    
    Attributes:
        detections: List of individual detections
        vehicle_counts: Dict mapping vehicle type to count
        total_vehicles: Total number of vehicles detected
        frame: Original frame (optional, for visualization)
    """
    detections: List[Detection]
    vehicle_counts: Dict[str, int]
    total_vehicles: int
    frame: Optional[np.ndarray] = None


class VehicleDetector:
    """
    YOLOv8-based vehicle detector.
    
    Uses pretrained COCO weights to detect vehicles in real-time.
    Designed for traffic monitoring applications.
    
    Example:
        detector = VehicleDetector()
        result = detector.detect(frame)
        print(f"Total vehicles: {result.total_vehicles}")
    """
    
    def __init__(self, config=None):
        """
        Initialize the vehicle detector with YOLOv8.
        
        Args:
            config: DetectionConfig instance (uses global settings if None)
        """
        self.config = config or settings.detection
        
        # Load YOLOv8 model (downloads automatically if not present)
        print(f"🚗 Loading YOLOv8 model: {self.config.model_name}")
        self.model = YOLO(self.config.model_name)
        
        # Set device (CUDA/CPU)
        self.device = self.config.device
        print(f"📱 Using device: {self.device}")
        
        # Vehicle class mapping (COCO IDs → names)
        self.vehicle_classes = self.config.vehicle_classes
        self.vehicle_class_ids = set(self.vehicle_classes.keys())
        
        print(f"🎯 Detecting: {list(self.vehicle_classes.values())}")
    
    def detect(self, frame: np.ndarray, lane_roi: Optional[Tuple[float, float, float, float]] = None) -> DetectionResult:
        """
        Detect vehicles in a single frame.
        
        Args:
            frame: BGR image as numpy array (OpenCV format)
            lane_roi: Optional region of interest as (x1, y1, x2, y2) in relative coords (0-1)
        
        Returns:
            DetectionResult containing all detections and counts
        """
        # Apply ROI mask if specified (for multi-lane detection)
        if lane_roi:
            frame = self._apply_roi(frame, lane_roi)
        
        # Run YOLOv8 inference
        results = self.model(
            frame,
            conf=self.config.confidence_threshold,
            iou=self.config.iou_threshold,
            device=self.device,
            verbose=False,  # Suppress inference logs
            classes=list(self.vehicle_class_ids)  # Only detect vehicle classes
        )
        
        # Parse detections
        detections = self._parse_results(results[0])
        
        # Count vehicles by type
        vehicle_counts = self._count_vehicles(detections)
        
        return DetectionResult(
            detections=detections,
            vehicle_counts=vehicle_counts,
            total_vehicles=sum(vehicle_counts.values()),
            frame=frame
        )
    
    def _parse_results(self, result) -> List[Detection]:
        """
        Parse YOLOv8 results into Detection objects.
        
        Args:
            result: Single YOLOv8 result object
        
        Returns:
            List of Detection objects
        """
        detections = []
        
        if result.boxes is None or len(result.boxes) == 0:
            return detections
        
        # Extract detection data
        boxes = result.boxes.xyxy.cpu().numpy()  # Bounding boxes
        confidences = result.boxes.conf.cpu().numpy()  # Confidence scores
        class_ids = result.boxes.cls.cpu().numpy().astype(int)  # Class IDs
        
        for i in range(len(boxes)):
            class_id = class_ids[i]
            
            # Only process vehicle classes
            if class_id in self.vehicle_classes:
                x1, y1, x2, y2 = boxes[i].astype(int)
                center = ((x1 + x2) // 2, (y1 + y2) // 2)
                
                detection = Detection(
                    class_id=class_id,
                    class_name=self.vehicle_classes[class_id],
                    confidence=float(confidences[i]),
                    bbox=(x1, y1, x2, y2),
                    center=center
                )
                detections.append(detection)
        
        return detections
    
    def _count_vehicles(self, detections: List[Detection]) -> Dict[str, int]:
        """
        Count vehicles by type.
        
        Args:
            detections: List of Detection objects
        
        Returns:
            Dict mapping vehicle type to count
        """
        counts = {name: 0 for name in self.vehicle_classes.values()}
        
        for detection in detections:
            counts[detection.class_name] += 1
        
        return counts
    
    def _apply_roi(self, frame: np.ndarray, roi: Tuple[float, float, float, float]) -> np.ndarray:
        """
        Apply region of interest mask to frame.
        
        Args:
            frame: Input frame
            roi: Region as (x1, y1, x2, y2) in relative coordinates (0-1)
        
        Returns:
            Cropped frame containing only the ROI
        """
        h, w = frame.shape[:2]
        x1 = int(roi[0] * w)
        y1 = int(roi[1] * h)
        x2 = int(roi[2] * w)
        y2 = int(roi[3] * h)
        
        return frame[y1:y2, x1:x2]
    
    def draw_detections(self, frame: np.ndarray, result: DetectionResult) -> np.ndarray:
        """
        Draw detection bounding boxes and labels on frame.
        
        Args:
            frame: Input frame
            result: DetectionResult from detect()
        
        Returns:
            Frame with visualizations drawn
        """
        # Color mapping for vehicle types
        colors = {
            "car": (0, 255, 0),       # Green
            "bus": (255, 0, 0),       # Blue
            "truck": (0, 0, 255),     # Red
            "motorcycle": (255, 255, 0)  # Cyan
        }
        
        output = frame.copy()
        
        for detection in result.detections:
            x1, y1, x2, y2 = detection.bbox
            color = colors.get(detection.class_name, (255, 255, 255))
            
            # Draw bounding box
            cv2.rectangle(output, (x1, y1), (x2, y2), color, 2)
            
            # Draw label background
            label = f"{detection.class_name}: {detection.confidence:.2f}"
            (label_w, label_h), baseline = cv2.getTextSize(
                label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1
            )
            cv2.rectangle(
                output, 
                (x1, y1 - label_h - 10), 
                (x1 + label_w, y1),
                color, 
                -1
            )
            
            # Draw label text
            cv2.putText(
                output, 
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 0),
                1
            )
        
        # Draw vehicle count summary
        self._draw_count_overlay(output, result)
        
        return output
    
    def _draw_count_overlay(self, frame: np.ndarray, result: DetectionResult):
        """
        Draw vehicle count overlay on frame.
        
        Args:
            frame: Frame to draw on (modified in place)
            result: DetectionResult with counts
        """
        # Semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (200, 130), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)
        
        # Draw counts
        y = 30
        cv2.putText(frame, f"Total: {result.total_vehicles}", 
                    (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        for vehicle_type, count in result.vehicle_counts.items():
            y += 25
            cv2.putText(frame, f"{vehicle_type}: {count}", 
                        (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)


# Convenience function for quick detection
def detect_vehicles(frame: np.ndarray) -> DetectionResult:
    """
    Quick vehicle detection without creating detector instance.
    
    Note: Creates a new detector each call - use VehicleDetector class
    for better performance in loops.
    
    Args:
        frame: BGR image as numpy array
    
    Returns:
        DetectionResult with all detections
    """
    detector = VehicleDetector()
    return detector.detect(frame)


if __name__ == "__main__":
    # Test the detector with webcam
    print("🚗 Vehicle Detector Test Mode")
    print("Press 'q' to quit")
    
    detector = VehicleDetector()
    cap = cv2.VideoCapture(0)
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        result = detector.detect(frame)
        output = detector.draw_detections(frame, result)
        
        cv2.imshow("Vehicle Detection", output)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
