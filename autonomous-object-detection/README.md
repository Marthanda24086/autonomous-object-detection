# Advanced Deep Learning-Based Autonomous Road Perception and Hazard Detection System [YOLO26]

A comprehensive academic perception prototype for autonomous driving perception using **Ultralytics YOLO26**, PyTorch, and OpenCV. Capable of understanding complex road environments through monocular camera input: road surfaces, boundaries, lane markings, medians/dividers, side-road intersections, potholes/damage, roadside hazards, multi-object tracking, and explainable collision risk assessment.

---

## 🌟 Key Features

1. **YOLO26 Deep Learning Perception Engine:**
   - Primary 2D Object Detection: `yolo26n.pt` / `yolo26s.pt` (vehicles, pedestrians, cyclists, signs).
   - Cityscapes Semantic Segmentation: `yolo26n-sem.pt` (road, sidewalk, wall, fence, pole).
   - Monocular Depth Estimation: `yolo26n-depth.pt` (dense relative depth maps).
   - Dedicated Road Damage Workflow: RDD2022 dataset preparation and fine-tuning pipeline.
2. **Advanced Road Surface & Boundary Detection (`road_detection.py`):**
   - Extracts pixel-level drivable road surface mask, sidewalks, and unpaved terrain.
   - Computes smoothed outer left and right road boundaries (2nd-order polynomial fit).
   - Generates drivable polygon and estimates road curvature (`STRAIGHT`, `CURVE_LEFT`, `CURVE_RIGHT`).
3. **Road Divider & Median Detection (`road_divider_detection.py`):**
   - Distinguishes central road medians, concrete barriers (Jersey barriers), and metal guardrails.
   - Evaluates spatial position (central vs lateral) and traffic separation role.
4. **Side Road & Intersection Detection (`intersection_detection.py`):**
   - Identifies left/right branching side roads, T-junctions, and cross intersections.
   - Constructs junction entry zones to detect entering cross-traffic.
5. **Pothole & Road Damage Detection (`road_damage_detection.py`):**
   - Recognizes potholes (`D40`), longitudinal cracks (`D00`), transverse cracks (`D10`), and alligator cracks (`D20`).
   - Evaluates whether road defects directly obstruct the driving path.
6. **Roadside Hazard Classifier (`roadside_detection.py`):**
   - Separates active travel corridor obstacles from peripheral roadside objects (parked cars, utility poles).
7. **Adaptive Multi-Source Navigation Corridor (`navigation_corridor.py`):**
   - Dynamically fuses lane markings, road boundaries, and road divider clearance constraints.
8. **Explainable Multi-Hazard Collision Risk Engine (`risk_assessment.py`):**
   - Synthesizes all hazard sources into human-readable rationales and safety states: `SAFE`, `CAUTION`, `STOP`.
9. **Universal Input Resolver (`input_handler.py`):**
   - Ingests any image (`.jpg`, `.png`, `.webp`, `.tiff`, etc.), video container (`.mp4`, `.mkv`, `.avi`, `.mov`), network stream (`rtsp://`), or entire folder for batch processing.
10. **High-Performance Acceleration:**
    - On-the-fly resolution scaling (`--resize-to 1280`) yields **44+ FPS on 4K UHD video**.

---

## 🚀 Quick Start Guide

### 1. Setup Environment
```powershell
cd d:\ML_CBP\autonomous-object-detection
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Run Interactive Perception Demos

```powershell
# Run on high-resolution road video with 1280 downscaling (44+ FPS)
.venv\Scripts\python.exe src\main.py --source data\videos\sample2.mp4 --resize-to 1280

# Run with full road surface, dividers, intersections, and damage detection enabled
.venv\Scripts\python.exe src\main.py --source data\videos\sample1.mp4 --enable-road --enable-dividers --enable-intersections --enable-damage --resize-to 1280

# Run on static photo
.venv\Scripts\python.exe src\main.py --source data\images\test.jpg --enable-road --enable-damage

# Run batch processing on an entire directory
.venv\Scripts\python.exe src\main.py --source data\images\

# Run live webcam feed
.venv\Scripts\python.exe src\main.py --source 0
```

---

## 🛠️ Command-Line Options

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--source` | `'0'` | Input source: webcam index (`0`), file (`.mp4`, `.jpg`), directory (`data/images/`), or RTSP stream. |
| `--model` | `'yolo26n.pt'` | Primary YOLO26 model checkpoint. |
| `--resize-to` | `None` | Downscales frame width (e.g. `1280`) for accelerated inference on 4K footage. |
| `--skip-frames` | `1` | Processes every Nth frame (useful for high-speed offline analysis). |
| `--enable-road` | `False` | Enables advanced road surface, boundaries, and drivable area polygon. |
| `--enable-lanes` | `False` | Enables road lane curve overlays and departure warning. |
| `--enable-dividers` | `False` | Enables road divider, median, and guardrail detection. |
| `--enable-intersections`| `False` | Enables side-road, branching path, and intersection recognition. |
| `--enable-damage` | `False` | Enables pothole and road damage detection (RDD2022). |
| `--enable-seg` | `False` | Enables semantic road segmentation (`yolo26n-sem.pt`). |
| `--enable-depth` | `False` | Enables monocular depth estimation (`yolo26n-depth.pt`). |
| `--save-output` | `None` | Path or folder to save annotated video/image output. |
| `--headless` | `False` | Disables OpenCV GUI display window (ideal for benchmarking). |

---

## 🧪 Automated Testing

The repository contains **56 unit tests** validating all perception modules without requiring external hardware or GPU:

```powershell
.venv\Scripts\pytest.exe tests/ -v
```

---

## 📚 Technical Documentation

- [Codebase Audit](docs/CODEBASE_AUDIT.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Advanced Road Surface & Boundaries](docs/ROAD_DETECTION.md)
- [Road Dividers & Medians](docs/ROAD_DIVIDER_DETECTION.md)
- [Side Roads & Intersections](docs/INTERSECTION_DETECTION.md)
- [Pothole & Road Damage Detection](docs/POTHOLE_DETECTION.md)
- [Roadside Object Classification](docs/ROADSIDE_OBJECT_DETECTION.md)
- [RDD2022 Dataset Preparation](docs/DATASET_PREPARATION.md)
- [YOLO26 Custom Training Guide](docs/TRAINING_GUIDE.md)
- [YOLO26 Architecture Integration](docs/YOLO26_INTEGRATION.md)
- [Performance Benchmarks](docs/PERFORMANCE_BENCHMARKS.md)
- [Viva Questions & Academic Answers](docs/VIVA_QUESTIONS.md)
- [Presentation Guide](docs/PRESENTATION_CONTENT.md)

---

## ⚖️ Technical Honesty & Academic Statement
1. **Monocular Depth:** Depth outputs are relative statistical indicators for spatial categorization (`NEAR`, `MEDIUM`, `FAR`), not certified metric LiDAR millimeter measurements.
2. **Safety Status:** `SAFE / CAUTION / STOP` outputs are explainable academic driver-assistance indicators, not certified drive-by-wire brake actuation systems.
