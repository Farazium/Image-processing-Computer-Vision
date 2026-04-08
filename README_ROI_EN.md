# ROI (Road Boundary) Setup & Run Guide

This guide explains how to set a Region Of Interest (ROI) in the camera frame so detection runs only on the road area, and how to run the project locally.

File to edit: `config/settings.py`

1) How to define ROI

- In `config/settings.py` the `LaneConfig.lane_regions` is a dict:
  `{ "A": (x1, y1, x2, y2), ... }`
- Coordinates are relative (0-1):
  - `x1, y1` = top-left (relative)
  - `x2, y2` = bottom-right (relative)
- Example: `(0.0, 0.0, 0.5, 1.0)` → left half of the frame

```python
# config/settings.py
lane_regions = {
    "A": (0.0, 0.0, 0.5, 1.0),   # Left half
    "B": (0.5, 0.0, 1.0, 1.0),   # Right half
}
```

2) Converting pixel coordinates to relative coordinates

- Get the frame size: `width, height` (pixels)
- Pick the box pixel coordinates: `(x1_px, y1_px, x2_px, y2_px)`
- Convert to relative:
  - `x1 = x1_px / width`
  - `y1 = y1_px / height`
  - `x2 = x2_px / width`
  - `y2 = y2_px / height`

3) Enabling multi-lane detection

- Set `LaneConfig.multi_lane_enabled = True` in `config/settings.py`.
- Add the ROI tuples for each lane in `LaneConfig.lane_regions`.

4) Using ROI in `VehicleDetector`

- Call `VehicleDetector.detect(frame, lane_roi)` with a relative ROI tuple.
- Internally `_apply_roi()` crops the frame and inference runs only on the crop.

5) Quick test

- Keep `LaneConfig.multi_lane_enabled = False` and run a small script that calls `detector.detect(frame, settings.lane.lane_regions['A'])` to verify ROI behavior quickly.

6) Run commands (Windows PowerShell)

```powershell
# Create virtual environment (one-time)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Run using default webcam
python main.py

# Process a video file
python main.py --source path\to\video.mp4

# Enable Kafka (set KAFKA_ENABLED=true and credentials in .env)
python main.py --kafka

# Save output video
python main.py --save

# Headless mode (no display)
python main.py --no-display
```

7) Tips

- GPU: If you have CUDA, set `DetectionConfig.device = "cuda"` in `config/settings.py` for faster inference.
- Confidence: Adjust detection threshold with `--confidence` (example: `--confidence 0.4`).
- Kafka: When `KAFKA_ENABLED=false` the project uses the mock producer and logs messages locally. To publish, enable Kafka and set `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_API_KEY`, and `KAFKA_API_SECRET` in `.env`.

8) Want a helper script?

I can add a small utility that lets you draw an ROI on screen and writes the relative coordinates into `config/settings.py`. Tell me if you want a CLI or simple GUI helper and I'll add it.
