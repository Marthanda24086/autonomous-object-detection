# Implementation & Developer Guide

## 1. Environment Setup

### Prerequisites
- Python 3.10 / 3.11 / 3.14 (Tested on Windows 11 with AMD Ryzen 7 AI & NVIDIA RTX 5060)
- Virtual environment tool (`venv` or `uv`)

### Installation Commands
```powershell
# Navigate to project root
cd autonomous-object-detection

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 2. Running Modes & Command Reference

### Default Webcam Mode
Uses default camera index 0 with YOLO26 Nano:
```powershell
python src/main.py
```

### Video File Execution
Processes a pre-recorded driving video:
```powershell
python src/main.py --source data/videos/sample.mp4
```

### Static Image Execution
Analyzes a single road scene snapshot:
```powershell
python src/main.py --source data/images/test.jpg
```

### Enabling Heavy Models (Segmentation & Depth)
```powershell
python src/main.py --source data/videos/sample.mp4 --enable-seg --enable-depth
```

### Switching to High-Accuracy Model (`yolo26s.pt`)
```powershell
python src/main.py --source data/videos/sample.mp4 --model yolo26s.pt
```

### Exporting Annotated Output Video
```powershell
python src/main.py --source data/videos/sample.mp4 --save-output results/demo_output/annotated_run.mp4
```

### Automated Benchmark (Headless Mode)
Logs detailed latency percentiles without opening display windows:
```powershell
python src/main.py --source data/videos/sample.mp4 --headless --benchmark
```

---

## 3. Configuration Customization (`src/config.py`)

Key parameters can be tailored in `src/config.py`:
- `DEFAULT_IMGSZ`: 640 (Inference resolution)
- `CONF_THRESHOLD`: 0.35 (Detection sensitivity)
- `SEGMENTATION_INTERVAL`: 4 (Run segmentation every 4 frames)
- `DEPTH_INTERVAL`: 3 (Run depth estimation every 3 frames)
- `LANE_DEPARTURE_THRESHOLD_PX`: 45 (Offset triggering lane departure warning)
- `PROXIMITY_FAR_MAX`: 0.04 (Screen occupancy threshold)
- `PROXIMITY_MEDIUM_MAX`: 0.15 (Screen occupancy threshold)
