"""
🎬 Video Converter - MOV to MP4
===============================

Simple script to convert .mov video to .mp4 format
"""

import os
import cv2

# ============================================
# 📹 INPUT/OUTPUT PATHS
# ============================================
INPUT_PATH = r"D:\CV\input.mov"
OUTPUT_PATH = r"D:\CV\input.mp4"
# ============================================


def convert_video():
    """Convert MOV to MP4 using OpenCV"""
    
    print("="*50)
    print("🎬 VIDEO CONVERTER - MOV to MP4")
    print("="*50)
    
    # Check input exists
    if not os.path.exists(INPUT_PATH):
        print(f"❌ Error: File not found: {INPUT_PATH}")
        return
    
    print(f"📹 Opening: {INPUT_PATH}")
    cap = cv2.VideoCapture(INPUT_PATH)
    
    if not cap.isOpened():
        print("❌ Error: Cannot open video!")
        return
    
    # Get video properties
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    print(f"📐 Resolution: {width}x{height}")
    print(f"🎬 FPS: {fps}")
    print(f"📊 Total frames: {total_frames}")
    
    # Output writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(OUTPUT_PATH, fourcc, fps, (width, height))
    
    print(f"\n🔄 Converting to: {OUTPUT_PATH}")
    
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        out.write(frame)
        frame_count += 1
        
        # Progress
        if frame_count % 100 == 0:
            progress = frame_count / total_frames * 100
            print(f"   ⏳ {progress:.1f}% ({frame_count}/{total_frames})")
    
    cap.release()
    out.release()
    
    print(f"\n✅ Done! Saved: {OUTPUT_PATH}")


if __name__ == "__main__":
    convert_video()
