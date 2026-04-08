# 🚦 AI-Driven Adaptive Traffic Signal System

> **AI Partner Catalyst (Google Cloud × Confluent) Hackathon Project**

An intelligent traffic management system that uses real-time vehicle detection to dynamically optimize traffic signal timing. Built with YOLOv8 for detection, OpenCV for video processing, and Confluent Kafka for real-time event streaming.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-purple.svg)
![Kafka](https://img.shields.io/badge/Kafka-Confluent-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Configuration](#-configuration)
- [Kafka Integration](#-kafka-integration)
- [API Reference](#-api-reference)
- [Future Roadmap](#-future-roadmap)
- [Project Structure](#-project-structure)

## ✨ Features

- **Real-time Vehicle Detection** - YOLOv8s pretrained on COCO dataset
- **Multi-class Recognition** - Detects cars, buses, trucks, and motorcycles
- **Adaptive Signal Timing** - Dynamic green light duration based on traffic density
- **Real-time Streaming** - Publishes traffic events to Confluent Kafka
- **Visual Dashboard** - Live visualization with detection overlays
- **Modular Design** - Easy to extend and integrate with other systems

## 🏗 Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Video Source   │────▶│  Vehicle         │────▶│  Signal         │
│  (Webcam/File)  │     │  Detector        │     │  Controller     │
└─────────────────┘     │  (YOLOv8)        │     │  (Timing Logic) │
                        └──────────────────┘     └────────┬────────┘
                                                          │
                        ┌──────────────────┐              │
                        │  Visualization   │◀─────────────┤
                        │  (OpenCV)        │              │
                        └──────────────────┘              ▼
                                                ┌─────────────────┐
                                                │  Kafka Producer │
                                                │  (Confluent)    │
                                                └────────┬────────┘
                                                         │
                                                         ▼
                                                ┌─────────────────┐
                                                │  Downstream     │
                                                │  Consumers      │
                                                └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Webcam or video file for testing
- (Optional) Confluent Kafka cluster

### Installation

1. **Clone the repository**
   ```bash
   cd d:\CV\traffic_signal_system
   ```

2. **Run the setup script**
   
   PowerShell:
   ```powershell
   .\setup.ps1
   ```
   
   Or Command Prompt:
   ```cmd
   setup.bat
   ```

3. **Activate virtual environment**
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

4. **Run the system**
   ```bash
   python main.py
   ```

### Manual Installation

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Windows CMD)
venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt

# Run
python main.py
```

## 📖 Usage

### Basic Usage

```bash
# Use default webcam
python main.py

# Use specific webcam
python main.py --source 1

# Process video file
python main.py --source path/to/video.mp4

# Enable Kafka publishing
python main.py --kafka

# Save output video
python main.py --save

# Run headless (no display)
python main.py --no-display
```

### Command Line Options

| Option | Short | Description | Default |
|--------|-------|-------------|---------|
| `--source` | `-s` | Video source (webcam index or file path) | `0` |
| `--lane` | `-l` | Lane identifier for this camera | `A` |
| `--kafka` | `-k` | Enable Kafka message publishing | `false` |
| `--save` | `-o` | Save processed video to output folder | `false` |
| `--no-display` | | Disable visualization window | `false` |
| `--confidence` | | Detection confidence threshold (0-1) | `0.5` |

### Keyboard Controls

| Key | Action |
|-----|--------|
| `q` | Quit application |
| `p` | Pause/Resume processing |
| `s` | Save screenshot |
| `ESC` | Quit application |

## ⚙️ Configuration

### Environment Variables

Create a `.env` file from the example:

```bash
cp .env.example .env
```

Configure the following:

```env
# Kafka Settings
KAFKA_ENABLED=false
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC=traffic-signals

# Confluent Cloud (if using)
KAFKA_API_KEY=your-api-key
KAFKA_API_SECRET=your-api-secret

# GPU Settings
USE_GPU=true
```

### Signal Timing Rules

The default timing rules (configurable in `config/settings.py`):

| Vehicle Count | Green Time |
|--------------|------------|
| 0-5 vehicles | 15 seconds |
| 6-12 vehicles | 30 seconds |
| 13+ vehicles | 45 seconds |

## 📡 Kafka Integration

### Message Schema

Messages are published in JSON format:

```json
{
  "timestamp": "2025-01-01T12:00:00Z",
  "lane_id": "A",
  "vehicle_count": 18,
  "recommended_green_time": 45,
  "vehicle_breakdown": {
    "car": 12,
    "bus": 2,
    "truck": 3,
    "motorcycle": 1
  }
}
```

### Confluent Cloud Setup

1. Create a Confluent Cloud account
2. Create a Kafka cluster
3. Create a topic named `traffic-signals`
4. Generate API keys
5. Update `.env` with your credentials:

```env
KAFKA_ENABLED=true
KAFKA_BOOTSTRAP_SERVERS=pkc-xxxxx.region.cloud.confluent.io:9092
KAFKA_API_KEY=your-api-key
KAFKA_API_SECRET=your-api-secret
```

### Testing Without Kafka

The system runs in **mock mode** by default, logging messages locally without requiring a Kafka connection.

## 📚 API Reference

### VehicleDetector

```python
from src.vehicle_detector import VehicleDetector

detector = VehicleDetector()
result = detector.detect(frame)

print(f"Total vehicles: {result.total_vehicles}")
print(f"Breakdown: {result.vehicle_counts}")
```

### SignalController

```python
from src.signal_controller import SignalController

controller = SignalController()
timing = controller.calculate_green_time(vehicle_count=15)

print(f"Recommended green time: {timing.green_time}s")
```

### KafkaProducer

```python
from src.kafka_producer import KafkaTrafficProducer

producer = KafkaTrafficProducer()
producer.publish_traffic_data(
    lane_id="A",
    vehicle_count=15,
    recommended_green_time=45,
    vehicle_breakdown={"car": 10, "bus": 5}
)
```

## 🔮 Future Roadmap

### Google Vertex AI Integration
- Traffic flow prediction using AutoML
- Time-series forecasting for peak hours
- Anomaly detection for unusual patterns

### Gemini Integration
- Natural language reasoning for decisions
- Multi-modal analysis with sensor data
- Explainable AI for signal recommendations

### Additional Features
- [ ] Vehicle tracking (ByteTrack/DeepSORT)
- [ ] Multi-intersection coordination
- [ ] Emergency vehicle priority
- [ ] Pedestrian detection
- [ ] Historical data analytics dashboard

## 📁 Project Structure

```
traffic_signal_system/
├── config/
│   ├── __init__.py
│   └── settings.py          # Configuration settings
├── src/
│   ├── __init__.py
│   ├── vehicle_detector.py  # YOLOv8 detection
│   ├── kafka_producer.py    # Kafka messaging
│   ├── signal_controller.py # Timing logic
│   └── video_processor.py   # Video handling
├── output/                   # Saved videos/screenshots
├── main.py                   # Main application
├── requirements.txt          # Python dependencies
├── setup.ps1                 # PowerShell setup script
├── setup.bat                 # CMD setup script
├── .env.example              # Environment template
└── README.md                 # This file
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) for object detection
- [Confluent](https://www.confluent.io/) for Kafka streaming
- [Google Cloud](https://cloud.google.com/) for AI/ML platform
- AI Partner Catalyst Hackathon organizers

---

**Built with ❤️ for the AI Partner Catalyst Hackathon**
