# 📹 Videos Folder

Place your traffic videos here for testing!

## Quick Setup

1. **Download 4 traffic videos** from:
   - 🔗 https://www.pexels.com/search/videos/traffic/
   - 🔗 https://pixabay.com/videos/search/traffic/

2. **Rename them** (optional but recommended):
   ```
   north.mp4
   south.mp4
   east.mp4
   west.mp4
   ```

3. **Run the test**:
   ```powershell
   python test_intersection.py
   ```

## Supported Formats

- `.mp4`
- `.avi`
- `.mov`
- `.mkv`
- `.webm`

## How It Works

The system will automatically detect videos in this folder:

```
videos/
├── video1.mp4  → North camera
├── video2.mp4  → South camera
├── video3.mp4  → East camera
└── video4.mp4  → West camera
```

Files are assigned to lanes in alphabetical order.

## Recommended Videos

Search for these on Pexels/Pixabay:
- "traffic intersection"
- "cars highway"
- "city traffic"
- "road vehicles"

Choose videos with clear vehicle views for best detection!
