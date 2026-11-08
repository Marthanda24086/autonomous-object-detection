# Advanced Deep Learning-Based Autonomous Road Perception and Hazard Detection System Using YOLO26

An end-to-end academic vision perception prototype for Advanced Driver Assistance Systems (ADAS) and autonomous vehicles. Implemented in Python using **Ultralytics YOLO26**, **PyTorch**, and **OpenCV**, the system unifies 2D object detection, Cityscapes semantic segmentation, monocular relative depth estimation, pavement defect detection (potholes and cracks), road boundary fitting, and an explainable multi-hazard collision risk engine.

---

## 1. Key System Capabilities

- **YOLO26 Deep Learning Backbone:**
  - 2D Multi-Class Detection: `models/yolo26n.pt` / `models/yolo26s.pt` (vehicles, pedestrians, cyclists, signs).
  - Urban Semantic Segmentation: `models/yolo26n-sem.pt` (19 Cityscapes classes for road, sidewalk, barriers).
  - Monocular Relative Depth Estimation: `models/yolo26n-depth.pt` (dense relative depth maps).
  - Road Damage & Defect Detection: RDD2022 dataset preparation pipeline and dual-mode cavity detection.
- **Road Geometry & Surface Analysis:**
  - Second-order polynomial curve fitting for left and right road boundaries ($x = Ay^2 + By + C$).
  - Curvature categorization (`STRAIGHT`, `CURVE_LEFT`, `CURVE_RIGHT`).
  - Road divider, central median, and metal guardrail identification with lateral vehicle clearance.
- **Side Roads & Intersections:**
  - Lateral opening detection and side-entry junction monitoring to anticipate cross-traffic intrusion.
- **Multi-Object Tracking & Motion Dynamics:**
  - Real-time centroid tracking, velocity estimation, and scale growth rate $\frac{\Delta \text{Area}}{\Delta t}$ (approaching vs receding).
- **Adaptive Navigation Corridor & Risk Engine:**
  - Fuses road boundaries, lane lines, and barrier clearance into a dynamic drivable corridor polygon.
  - Deterministic priority decision matrix generating explainable safety states: `SAFE`, `CAUTION`, `STOP`.
  - Temporal hysteresis latching to prevent state oscillation and false actuation chatter.
- **Universal Input Ingestion:**
  - Ingests single images (`.jpg`, `.png`), video containers (`.mp4`, `.mkv`, `.avi`), webcam devices (`0`), and network streams (`rtsp://`).
  - Bilateral letterbox preprocessing preserving native aspect ratios from 480p up to 4K UHD.

---

## 2. Repository Directory Structure

```
D:\ML_CBP
├── src/                                # Core Application Source Code
│   ├── main.py                         # CLI entry point and pipeline orchestrator
│   ├── detector.py                     # Primary YOLO26 object detection wrapper
│   ├── models_manager.py               # Singleton model loading, caching & device routing
│   ├── config.py                       # System thresholds, constants, and color palettes
│   ├── input_handler.py                # Universal multi-source input resolver
│   ├── video_pipeline.py               # Aspect-preserving letterboxing & video writer
│   ├── visualization.py                # Telemetry HUD dashboard & overlay renderer
│   ├── tracker.py                      # Compatibility wrapper for multi-object tracking
│   ├── risk_assessment.py              # Compatibility wrapper for risk assessment
│   ├── create_sample_data.py           # Synthetic test data generation utility
│   └── perception/                     # Specialized Perception Modules
│       ├── depth_estimation.py         # Monocular depth map computation
│       ├── intersection_detection.py   # Side road and intersection analysis
│       ├── lane_detection.py           # Lane marking extraction & departure warning
│       ├── navigation_corridor.py      # Dynamic drivable corridor construction
│       ├── proximity_estimation.py     # 2D screen occupancy & depth fusion
│       ├── risk_assessment.py          # Deterministic multi-hazard risk engine
│       ├── road_damage_detection.py    # Pothole and road distress detection
│       ├── road_detection.py           # Road surface polygon & polynomial boundaries
│       ├── road_divider_detection.py   # Medians, concrete barriers, and guardrails
│       ├── road_segmentation.py        # Cityscapes semantic segmentation wrapper
│       ├── roadside_detection.py       # Peripheral obstacle classifier
│       ├── tracker.py                  # Centroid tracker & velocity estimator
│       └── traffic_recognition.py      # Traffic signal state recognition (RED/YELLOW/GREEN)
├── configs/                            # Configuration Files
│   └── road_damage.yaml                # RDD2022 dataset training configuration
├── scripts/                            # Operational & Training Scripts
│   ├── prepare_road_damage_dataset.py  # Pascal VOC XML to YOLO format converter
│   └── train_road_damage.py            # Supervised YOLO26 fine-tuning script
├── tests/                              # Automated Test Suite (70 Unit & Integration Tests)
│   ├── conftest.py                     # Pytest fixtures and synthetic frame synthesis
│   └── test_*.py                       # 19 dedicated test modules covering all subsystems
├── models/                             # YOLO26 Model Checkpoints
│   ├── yolo26n.pt                      # Primary nano detection checkpoint
│   ├── yolo26s.pt                      # Small high-accuracy detection checkpoint
│   ├── yolo26n-sem.pt                  # Cityscapes 19-class semantic segmentation
│   ├── yolo26n-seg.pt                  # 80-class instance segmentation checkpoint
│   ├── yolo26n-depth.pt                # Monocular depth estimation checkpoint
│   └── README.md                       # Model documentation and provenance
├── data/                               # Sample Input Data
│   ├── images/test.jpg                 # Sample roadway static test image
│   └── videos/sample.mp4               # Sample dashcam video sequence
├── docs/                               # Consolidated Technical Documentation
│   ├── ARCHITECTURE.md                 # System architecture and data flow
│   ├── IMPLEMENTATION.md               # Algorithmic and mathematical implementation details
│   ├── DATASETS.md                     # Benchmark datasets (COCO, Cityscapes, RDD2022)
│   └── TESTING.md                      # Test suite documentation and verification results
├── report_assets/                      # Publication Assets
│   ├── diagrams/                       # 6 high-resolution academic architecture diagrams
│   └── screenshots/                    # 7 genuine application output screenshots
├── output/                             # Project Deliverables
│   ├── CBP_Report_Final.docx           # Final academic report in Word format
│   └── REPORT_VERIFICATION_NOTES.md    # Human verification checklist
├── requirements.txt                    # Python dependencies
├── .gitignore                          # Git exclude rules
└── README.md                           # Main repository guide
```

---

## 3. Installation and Setup

### 3.1 Prerequisites
- Python 3.10 – 3.14 (Verified on Python 3.14.6)
- Git
- Microsoft Windows, Linux, or macOS

### 3.2 Environment Setup
```powershell
# Navigate to the project root
cd D:\ML_CBP

# Create a virtual environment
python -m venv .venv

# Activate the virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 4. How to Run the Application

### 4.1 Running on Static Images
```powershell
# Basic object detection on sample image
python src/main.py --source data/images/test.jpg

# Full integrated perception (road boundaries, semantic segmentation, damage, depth)
python src/main.py --source data/images/test.jpg --enable-road --enable-damage --enable-seg --enable-depth --save-output results/demo_output/test_annotated.jpg
```

### 4.2 Running on Video Files
```powershell
# Run on dashcam video sequence with real-time HUD display
python src/main.py --source data/videos/sample.mp4 --enable-road --enable-damage

# Run in headless mode (accelerated benchmarking without GUI window)
python src/main.py --source data/videos/sample.mp4 --enable-road --headless --save-output results/demo_output/sample_output.mp4
```

### 4.3 Running on Live Camera
```powershell
# Run on default USB/webcam device
python src/main.py --source 0 --enable-road
```

### 4.4 Command-Line Options Reference

| Argument | Default | Description |
|:---|:---:|:---|
| `--source` | `'0'` | Input source: image path, video path, folder, webcam index (`0`), or RTSP URL |
| `--model` | `'yolo26n.pt'` | Checkpoint filename in `models/` or path |
| `--device` | `None` | Compute device (`'cuda:0'`, `'cpu'`, or automatic detection) |
| `--conf` | `0.35` | Confidence threshold for object detection |
| `--resize-to` | `None` | Optional target width (e.g. `1280`) for accelerated processing of 4K streams |
| `--skip-frames` | `1` | Frame skip factor for fast offline video analysis |
| `--enable-road` | `False` | Enables road surface polygon and polynomial boundary fitting |
| `--enable-lanes` | `False` | Enables lane marking extraction and departure warnings |
| `--enable-dividers`| `False` | Enables central median and barrier detection |
| `--enable-intersections` | `False` | Enables side-road and intersection analysis |
| `--enable-damage` | `False` | Enables pothole and road distress detection (RDD2022) |
| `--enable-seg` | `False` | Enables Cityscapes semantic segmentation (`yolo26n-sem.pt`) |
| `--enable-depth` | `False` | Enables monocular relative depth estimation (`yolo26n-depth.pt`) |
| `--save-output` | `None` | Path to save annotated image or recorded video |
| `--headless` | `False` | Suppresses GUI display window for batch or benchmark execution |

---

## 5. Automated Testing

The repository contains **70 unit and integration tests** validating all perception modules and risk logic deterministically:

```powershell
.venv\Scripts\pytest.exe tests/ -v
```

Execution takes approximately 6 seconds on standard CPU hardware with 100% test pass rate.

---

## 6. Technical Honesty and Scope Boundaries

1. **Monocular Relative Depth:** Monocular depth estimates provide relative depth statistics (`NEAR`, `MEDIUM`, `FAR`) for visual proximity categorization. They do not constitute certified millimeter-accurate LiDAR rangefinding.
2. **Safety State Scope:** The safety states (`SAFE`, `CAUTION`, `STOP`) are visual decision-support indicators developed for academic research. They are not certified for direct drive-by-wire vehicular braking or steering actuation.
