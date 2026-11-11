# Autonomous Road Perception and Hazard Detection System [YOLO26]
## Executive Quick-Start & Demonstration Guide

Welcome to the **Autonomous Road Perception and Hazard Detection System** academic research prototype. This guide provides instructions for launching live demonstrations, evaluating custom videos/photos, running preflight health diagnostics, and reviewing project deliverables.

---

### 1. One-Click Demonstration Launchers (Windows Explorer)

All batch files are located in the project root (`D:\ML_CBP`). Double-click any of the following to launch immediately:

| Launcher Script | Mode | What It Does |
| :--- | :--- | :--- |
| **`demo_menu.bat`** | **All-in-One CLI** | **Interactive Demonstration Menu**: Terminal numbered menu (0–14) to launch scenarios, batch tools, health check, tests, and reports. |
| **`launch_gui.bat`** | **Desktop GUI** | **Interactive Control Center**: Browse any media file, toggle 8 perception layers, view live thumbnail preview, and stream logs. |
| **`run_demo.bat`** | Video Demo | Ingests `data/videos/sample3.mp4` (or any dragged-and-dropped video) with YOLO26 detection, tracking, lanes, and damage detection. |
| **`run_full_system.bat`** | Video Demo | Full 12-layer perception stack: Lanes, Road Surfaces, Medians, Intersections, Potholes, Drivable Corridor, and Bird's-Eye-View (BEV) Radar. |
| **`run_image.bat`** | Photo Demo | Analyzes `data/images/test.jpg` (or any dragged-and-dropped photo) with road boundary regression, potholes, and safety state. |
| **`run_all_scenarios.bat`** | Multi-Scenario | Sequentially evaluates Highway, Pothole Hazard, Curved Road, Intersection, and Night Scene. |
| **`run_batch.bat`** | Batch Processing | Ingests an entire folder of photos/videos and generates an interactive HTML report, summary CSV, and summary JSON. |
| **`run_health_check.bat`** | System Diagnostic | 5-point automated check: Python runtime, GPU/CPU hardware, YOLO26 checkpoints, datasets, and 1-frame smoke test. |
| **`validate_media.bat`** | Media Diagnostic | Inspects video resolution, aspect ratio, codec, framerate, duration, and hardware throughput estimates. |
| **`open_dashboard.bat`** | Web Dashboard | Opens the standalone interactive HTML5 visual evaluation dashboard in your default web browser. |
| **`run_tests.bat`** | Automated QA | Executes all **114 automated unit & integration tests** across 27 perception modules (100% pass rate). |

---

### 2. Interactive Keyboard Controls During Video Playback

When running any video demonstration:
- **`[SPACE]`**: Pause / Resume playback.
- **`[ . ]`**: Step forward exactly 1 frame (while paused) for fine-grained inspection.
- **`[ r ]`**: Rewind video back to frame 0.
- **`[ f ]`**: Toggle Fullscreen display mode.
- **`[ s ]`**: Save current frame screenshot to `results/screenshots/`.
- **`[ q ]` or `ESC`**: Quit cleanly and print the empirical latency metrics table.

---

### 3. Drag-and-Drop Ingestion of Any Video or Photo

You can test custom media without typing commands:
1. Drag any video file (`.mp4`, `.mov`, `.mkv`, `.avi`, `.webm`, `.ts`, etc.) and drop it onto **`run_demo.bat`** or **`run_full_system.bat`**.
2. Drag any image file (`.jpg`, `.png`, `.heic`, `.heif`, `.webp`, `.bmp`, `.tiff`, `.gif`) and drop it onto **`run_image.bat`**.
3. Drag any directory containing mixed photos and videos and drop it onto **`run_batch.bat`**.

All inputs are displayed **True-to-Size at 100% native pixel resolution** (`fit_window=False` default) without distortion or letterbox bars.

---

### 4. Command-Line Interface (PowerShell or CMD)

> **Note:** You do not need to activate the virtual environment (`activate.ps1`). Simply invoke `.\.venv\Scripts\python.exe` directly:

```powershell
# Navigate to project root
cd D:\ML_CBP

# Run full 12-layer perception on a video
.\.venv\Scripts\python.exe src\main.py --source data\videos\sample3.mp4 --enable-lanes --enable-road --enable-damage

# Run perception on a static photo
.\.venv\Scripts\python.exe src\main.py --source data\images\pothole_hazard.jpg --enable-road --enable-damage

# Run using the root-level wrapper
.\.venv\Scripts\python.exe autonomous_object_detection.py --source data\videos\sample3.mp4 --enable-road

# Run the 114-unit automated test suite
.\.venv\Scripts\python.exe -m pytest tests\ -v
```

---

### 5. Academic Submission Deliverables

- **33-Page Thesis Final Report (PDF)**: [`Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.pdf`](Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.pdf)
- **33-Page Thesis Final Report (Word DOCX)**: [`Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.docx`](Deep_Learning_Based_Real_Time_Object_Detection_Final_Report.docx)
- **16:9 Defense Presentation Deck (PPTX)**: [`Autonomous_Navigation_Perception_Defense_Deck.pptx`](Autonomous_Navigation_Perception_Defense_Deck.pptx)
- **Interactive Evaluation Dashboard**: [`results/evaluation_dashboard.html`](results/evaluation_dashboard.html)
- **Batch Processing Visual Report**: [`results/batch_output/report.html`](results/batch_output/report.html)
- **Viva Voce Defense Q&A Cheatsheet**: [`docs/VIVA_QUESTIONS.md`](docs/VIVA_QUESTIONS.md)
- **Minute-by-Minute Live Demo Script**: [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md)
