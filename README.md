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
├── tests/                              # Automated Test Suite (114 Unit & Integration Tests)
│   ├── conftest.py                     # Pytest fixtures and synthetic frame synthesis
│   └── test_*.py                       # 27 dedicated test modules covering all subsystems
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
│   ├── OPTIMIZATION_AUDIT.md           # 15-point issue resolution & performance audit
│   ├── VIDEO_PIPELINE.md               # 3-tier resolution decoupling & coordinate mapping
│   ├── ROAD_DAMAGE_TRAINING.md         # RDD2022 dataset & cavity detection architecture
│   ├── PERFORMANCE_BENCHMARKS.md       # Empirical latency percentiles (RTX 5060 + Ryzen 7 AI)
│   ├── FINAL_VALIDATION_REPORT.md      # Mathematical formulations & ISO 26262 alignment
│   ├── IMPLEMENTATION.md               # Algorithmic and mathematical implementation details
│   ├── DATASETS.md                     # Benchmark datasets (COCO, Cityscapes, RDD2022)
│   ├── TESTING.md                      # Test suite documentation and verification results
│   ├── VIVA_QUESTIONS.md               # Evaluator defense preparation and Q&A guide
│   └── DEMO_SCRIPT.md                  # Minute-by-minute live review and demonstration walkthrough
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

> **Note for Windows Users:** If PowerShell blocks script execution (`PSSecurityException`), you do not need to alter system policies. You can either use `.\.venv\Scripts\python.exe` directly, or simply double-click any of the **Turnkey One-Click Launchers (`.bat`)** described in Section 4.0 below!

# Upgrade pip and install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## 4. How to Run the Application

### 4.0 Turnkey One-Click Launchers (Windows Explorer)
For immediate demonstration and evaluator reviews, nine standalone `.bat` files are preconfigured in the root directory:

| Launcher Script | Modality | Input Source / Action | Features Enabled |
| :--- | :--- | :--- | :--- |
| **`demo_menu.bat`** | **All-in-One CLI** | **Interactive Numbered Menu** | Terminal launcher menu (0–14) to run scenarios, launch GUI, run health check, test suite, and open reports. |
| **`launch_gui.bat`** | **Desktop GUI** | **Interactive Control Center** | Graphical desktop control panel: file browser, layer toggles, true-to-size controls, and live console. |
| **`run_health_check.bat`** | Diagnostic | Preflight System Check | Inspects Python runtime, CUDA/CPU hardware, YOLO26 checkpoints, and runs 1-frame smoke test. |
| **`validate_media.bat`** | Diagnostic | Any Media (Drag-and-Drop) | Rapid technical inspector reporting resolution, aspect ratio, codec, duration, and hardware throughput estimates. |
| **`run_batch.bat`** | Batch Suite | Folder (Drag-and-Drop) | Evaluates an entire directory of mixed videos/photos and generates standalone HTML, CSV, and JSON reports. |
| **`open_dashboard.bat`** | Web Dashboard | Default Web Browser | Interactive HTML5 visual evaluation dashboard with scenario gallery and viva guide. |
| **`run_all_scenarios.bat`**| Automated Demo | All 5 Scenarios | Sequentially evaluates Highway, Potholes, Curves, Intersections, and Night scenes, then opens dashboard. |
| **`run_benchmark.bat`** | Profiler | 50-Frame Automated Benchmark | Runs empirical latency profiler and computes percentiles (p50, p90, p99) and FPS. |
| **`run_demo.bat`** | Video | `data/videos/sample3.mp4` (Drag-and-Drop) | 1080p navigation with YOLO26 detection, ByteTrack kinematics, lane lines, and road segmentation. |
| **`run_full_system.bat`** | Video | `data/videos/sample3.mp4` (Drag-and-Drop) | Full 12-layer perception stack: Lanes, Road, Medians, Intersections, Potholes/Damage, and Risk Arbiter. |
| **`run_image.bat`** | Photo | `data/images/test.jpg` (Drag-and-Drop) | Static scene analysis: potholes, road boundaries, pedestrian proximity, and safety rationales. |
| **`run_webcam.bat`** | Live Stream | Device 0 (Laptop / USB Camera) | Real-time laptop/USB camera feed with HUD overlays and collision warnings. |
| **`run_tests.bat`** | QA Suite | 27 Test Suites | Runs the 114-unit automated test suite with full verbose reporting. |

#### Interactive Real-Time Playback Hotkeys:
- **`[SPACE]`**: Pause / Resume video stream.
- **`[ . ]`**: Step forward one frame (while paused).
- **`[ r ]`**: Rewind video back to frame 0.
- **`[ f ]`**: Toggle fullscreen mode.
- **`[ s ]`**: Save current frame screenshot to `results/screenshots/`.
- **`[ q ]` / `ESC`**: Exit cleanly and print the latency summary table.

### 4.1 Running on Static Images
```powershell
# Basic object detection on sample image (using venv Python directly)
.\.venv\Scripts\python.exe src/main.py --source data/images/test.jpg

# Full integrated perception (road boundaries, semantic segmentation, damage, depth)
.\.venv\Scripts\python.exe src/main.py --source data/images/test.jpg --enable-road --enable-damage --enable-seg --enable-depth --save-output results/demo_output/test_annotated.jpg
```

### 4.2 Running on Video Files
```powershell
# Run on dashcam video sequence with real-time HUD display (True-to-Size native resolution)
.\.venv\Scripts\python.exe src/main.py --source data/videos/sample3.mp4 --enable-road --enable-damage

# Run in headless mode (accelerated benchmarking without GUI window)
.\.venv\Scripts\python.exe src/main.py --source data/videos/sample3.mp4 --enable-road --headless --save-output results/demo_output/sample_output.mp4
```

### 4.3 Running on Live Camera
```powershell
# Run on default USB/webcam device
.\.venv\Scripts\python.exe src/main.py --source 0 --enable-road
```

### 4.4 Alternative Entry Point
You can also run the root-level wrapper:
```powershell
.\.venv\Scripts\python.exe autonomous_object_detection.py --source data/videos/sample3.mp4 --enable-road --enable-damage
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
| `--enable-sahi` | `False` | Enables Sliced Aided Hyper Inference (SAHI) for small horizon obstacle recall |
| `--enable-weather-adapt` | `False` | Enables adaptive low-light/night CLAHE & anti-glare filtering |
| `--enable-fusion` | `False` | Enables multi-head perception fusion & canonical ontology normalization |
| `--save-output` | `None` | Path to save annotated image or recorded video |
| `--headless` | `False` | Suppresses GUI display window for batch or benchmark execution |

---

## 4. Execution Guide

### 4.1 One-Click Windows Demo Launcher
Double-click `run_demo.bat` in File Explorer or run it directly from PowerShell/CMD:
```powershell
.\run_demo.bat
```
The launcher automatically pins the project root directory, validates the `.venv` Python runtime, verifies core dependencies, checks video file existence, and launches the full perception pipeline with interactive keyboard controls.

### 4.2 Direct Command-Line Execution
Always use the virtual environment interpreter (`.\.venv\Scripts\python.exe`):

```powershell
# Full perception pipeline (Lanes, Road Boundaries, Potholes & Collision Risk)
.\.venv\Scripts\python.exe src/main.py --source data/videos/sample3.mp4 --enable-lanes --enable-road --enable-damage

# Smooth 4K UHD processing (sample2.mp4)
.\.venv\Scripts\python.exe src/main.py --source data/videos/sample2.mp4 --skip-frames 2 --enable-lanes --enable-road

# Live Webcam demo
.\.venv\Scripts\python.exe src/main.py --source 0 --enable-lanes

# Save annotated video with telemetry HUD
.\.venv\Scripts\python.exe src/main.py --source data/videos/sample3.mp4 --save-output output/demo_annotated.mp4 --enable-lanes --enable-road
```

### 4.3 Interactive Keyboard Controls During Live Playback

| Key | Action | Function |
| :---: | :--- | :--- |
| **`[SPACE]`** | **Pause / Resume** | Freeze on a critical detection to explain metrics to the evaluation panel. |
| **`[.]`** | **Step 1 Frame** | Advance forward by exactly 1 frame while paused to demonstrate tracking IDs. |
| **`[r]`** | **Rewind to Start** | Reset playback to frame 0 and restart tracking without restarting python. |
| **`[f]`** | **Toggle Fullscreen** | Expand view to full monitor or projector display. |
| **`[s]`** | **Take Screenshot** | Save high-resolution PNG snapshot to `results/screenshots/`. |
| **`[q]` / `ESC`** | **Exit** | Cleanly flush video writers and print final benchmark telemetry report. |

---

## 5. Troubleshooting Common Issues

### Issue 1: `ModuleNotFoundError: No module named 'cv2'`
- **Cause:** Running `python` without activating `.venv` invokes the global Windows Python interpreter (`AppData\Local\Microsoft\WindowsApps\python.exe`), which lacks installed packages.
- **Solution:** Always invoke the virtual environment executable directly:
  ```powershell
  .\.venv\Scripts\python.exe src/main.py ...
  ```
  Or use the one-click launcher `run_demo.bat`.

### Issue 2: `[WinError 4551] An Application Control policy has blocked this file`
- **Cause:** Windows Smart App Control or WDAC blocks untrusted, unsigned C-extension binary wheels (e.g. legacy `lap-0.5.14` containing `_lapjv.cp314-win_amd64.pyd`).
- **Solution:** The project utilizes `lapx` and `scipy.optimize.linear_sum_assignment` which are fully signed and compliant with Windows Code Integrity and Smart App Control policies. If an unsigned wheel is flagged, run:
  ```powershell
  .\.venv\Scripts\python.exe -m pip install lapx scipy
  ```

### Issue 3: Missing Video Codec / Black Frame on Output Video
- **Cause:** Windows Media Player lacking H.264 DirectShow filters when OpenCV writes with standard `mp4v`.
- **Solution:** The built-in `src/video_pipeline.py` automatically cascades through `avc1` (H.264) $\to$ `mp4v` $\to$ `XVID`, ensuring recorded videos play natively across all players and browsers.

---

## 6. Automated Testing & Quantitative Evaluation

### 6.1 Automated Regression Test Suite
The repository contains **76 unit and integration tests** validating all perception modules, risk logic, and accuracy upgrade components deterministically:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Execution takes approximately 10–12 seconds with 100% test pass rate.

### 6.2 Quantitative Benchmark Evaluation Harness
To evaluate mAP@0.50, mAP@0.75, precision, recall, ECE calibration error, and inference latency across model configurations:

```powershell
.\.venv\Scripts\python.exe evaluation/scripts/run_detection_evaluation.py
```

Outputs are automatically generated at:
- `evaluation/results/detection_metrics.json`
- `evaluation/reports/EVALUATION_SUMMARY.md`

---

## 7. Technical Honesty and Scope Boundaries

1. **Monocular Relative Depth:** Monocular depth estimates provide relative depth statistics (`NEAR`, `MEDIUM`, `FAR`) for visual proximity categorization. They do not constitute certified millimeter-accurate LiDAR rangefinding.
2. **Safety State Scope:** The safety states (`SAFE`, `CAUTION`, `STOP`) are visual decision-support indicators developed for academic research. They are not certified for direct drive-by-wire vehicular braking or steering actuation.
