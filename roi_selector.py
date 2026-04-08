"""
🎯 POLYGON ROI Selector Tool
=============================

Slanted road ke liye polygon draw karo!
Multiple points click karke apni shape banao.

CONTROLS:
---------
  LEFT CLICK  = Point add karo
  RIGHT CLICK = Last point remove karo
  C = Close polygon (connect first & last point)
  R = Reset all points
  S = Save coordinates and exit
  Q = Quit without saving
  N = Next frame
  P = First frame
"""

import cv2
import numpy as np
import sys

# ============================================
# 📹 VIDEO PATH - Same as test_single.py
# ============================================
VIDEO_PATH = r"C:\Users\HP\Videos\Captures\traffic.mp4"
# ============================================

# Global variables
points = []
polygon_closed = False

def mouse_callback(event, x, y, flags, param):
    global points, polygon_closed
    
    if event == cv2.EVENT_LBUTTONDOWN:
        if not polygon_closed:
            points.append((x, y))
            print(f"➕ Point {len(points)}: ({x}, {y})")
            
            if len(points) >= 3:
                print("   💡 Press 'C' to close polygon, or add more points")
    
    elif event == cv2.EVENT_RBUTTONDOWN:
        if points and not polygon_closed:
            removed = points.pop()
            print(f"➖ Removed point: {removed}")


def print_coordinates():
    """Print coordinates in format ready to copy."""
    if len(points) < 3:
        print("⚠️ Minimum 3 points required!")
        return False
    
    print("\n" + "="*60)
    print("📋 POLYGON ROI COORDINATES")
    print("   Copy these lines to test_single.py:")
    print("="*60)
    print("ROI_ENABLED = True")
    print("ROI_POLYGON = [")
    for i, (x, y) in enumerate(points):
        comma = "," if i < len(points) - 1 else ""
        print(f"    ({x}, {y}){comma}")
    print("]")
    print("="*60)
    
    # Also print as single line
    pts_str = ", ".join([f"({x}, {y})" for x, y in points])
    print(f"\nSingle line: ROI_POLYGON = [{pts_str}]")
    print("="*60 + "\n")
    return True


def main():
    global points, polygon_closed
    
    print("="*60)
    print("🎯 POLYGON ROI SELECTOR")
    print("="*60)
    print(f"\n📹 Loading video: {VIDEO_PATH}\n")
    
    # Open video
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        print("❌ Error: Cannot open video!")
        return
    
    ret, frame = cap.read()
    if not ret:
        print("❌ Error: Cannot read frame!")
        cap.release()
        return
    
    original_frame = frame.copy()
    h, w = frame.shape[:2]
    
    print(f"📐 Video size: {w} x {h}")
    print("\n" + "-"*60)
    print("CONTROLS:")
    print("  LEFT CLICK  = Add point")
    print("  RIGHT CLICK = Remove last point")
    print("  C = Close polygon")
    print("  R = Reset all points")
    print("  S = Save and exit")
    print("  Q = Quit")
    print("  N = Next frame")
    print("-"*60 + "\n")
    
    # Create fullscreen window
    window_name = "Polygon ROI Selector - Click to add points"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    cv2.setMouseCallback(window_name, mouse_callback)
    
    frame_count = 0
    
    while True:
        display = original_frame.copy()
        
        # Draw polygon
        if len(points) > 0:
            pts = np.array(points, np.int32)
            
            # Draw filled polygon with transparency
            if len(points) >= 3:
                overlay = display.copy()
                
                if polygon_closed:
                    # Darken outside polygon
                    mask = np.zeros((h, w), dtype=np.uint8)
                    cv2.fillPoly(mask, [pts], 255)
                    
                    # Darken everything
                    dark = cv2.addWeighted(display, 0.4, np.zeros_like(display), 0.6, 0)
                    
                    # Keep polygon area bright
                    display = np.where(mask[:,:,np.newaxis] == 255, display, dark)
                    
                    # Draw filled polygon border
                    cv2.polylines(display, [pts], True, (0, 255, 0), 3)
                else:
                    # Draw lines between points
                    cv2.polylines(display, [pts], False, (0, 255, 255), 2)
            
            # Draw points
            for i, (x, y) in enumerate(points):
                # Point circle
                color = (0, 255, 0) if polygon_closed else (0, 255, 255)
                cv2.circle(display, (x, y), 8, color, -1)
                cv2.circle(display, (x, y), 8, (255, 255, 255), 2)
                
                # Point number
                cv2.putText(display, str(i+1), (x+12, y+5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Draw line from last point to mouse (if not closed)
            if not polygon_closed and len(points) > 0:
                # This would need mouse position - skip for simplicity
                pass
        
        # Instructions
        status = "CLOSED ✓" if polygon_closed else f"{len(points)} points"
        cv2.putText(display, f"Polygon: {status} | Click=Add | C=Close | R=Reset | S=Save | Q=Quit", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(display, f"Frame: {frame_count}", 
                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        
        if polygon_closed:
            cv2.putText(display, "✓ Polygon closed! Press S to save", 
                       (10, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        
        cv2.imshow(window_name, display)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            print("❌ Quit without saving")
            break
        
        elif key == ord('r'):
            points = []
            polygon_closed = False
            print("🔄 All points reset")
        
        elif key == ord('c'):
            if len(points) >= 3:
                polygon_closed = True
                print("✅ Polygon closed!")
                print_coordinates()
            else:
                print("⚠️ Need at least 3 points to close polygon")
        
        elif key == ord('s'):
            if len(points) >= 3:
                polygon_closed = True
                if print_coordinates():
                    print("✅ SAVED!")
                    break
            else:
                print("⚠️ Need at least 3 points!")
        
        elif key == ord('n'):
            ret, frame = cap.read()
            if ret:
                original_frame = frame.copy()
                frame_count += 1
            else:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = cap.read()
                if ret:
                    original_frame = frame.copy()
                    frame_count = 0
        
        elif key == ord('p'):
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = cap.read()
            if ret:
                original_frame = frame.copy()
                frame_count = 0
    
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
