# Minute-by-Minute Live Demonstration & Viva Defense Script
**Project Title:** Advanced Deep Learning-Based Autonomous Road Perception and Hazard Detection System [YOLO26 Upgrade]  
**Target Duration:** 5 to 10 Minutes Live Review  

---

## 1. Quick-Start Pre-Flight Checklist (1 Minute Before Review)

1. Open File Explorer to `D:\ML_CBP`.
2. Confirm the PowerPoint presentation is open:
   `D:\ML_CBP\Autonomous_Navigation_Perception_Defense_Deck.pptx`
3. Have your desktop ready so evaluators can see the live demo windows side-by-side.

---

## 2. Recommended 7-Minute Demonstration Timeline

```
[00:00 - 01:30]  Problem Statement & System Architecture (Slides 1 - 4)
[01:30 - 03:30]  Live Video Highway Perception & BEV Top-Down Radar Demo (run_full_system.bat)
[03:30 - 05:00]  Challenging Driving Scenarios (run_all_scenarios.bat & Dashboard)
[05:00 - 06:00]  Automated Quality Assurance & 114 Passing Tests (run_tests.bat)
[06:00 - 07:00+] Evaluator Q&A & Mathematical Defense (docs/VIVA_QUESTIONS.md)
```

---

## 3. Step-by-Step Walkthrough Guide

### Step 1: Presentation & Technical Motivation (00:00 - 01:30)
- **Action:** Present Slides 1 through 4 from `Autonomous_Navigation_Perception_Defense_Deck.pptx`.
- **Key Talking Points:**
  - *"Our system addresses multi-hazard perception for autonomous navigation using Ultralytics YOLO26 on an edge-efficient hybrid architecture."*
  - *"Rather than running heavy segmentation on every frame, we implement a decoupled dual-stream scheduler where primary object detection runs real-time on every frame, while semantic road segmentation and medians run on scheduled intervals via single-pass mask sharing, saving 51% compute."*

---

### Step 2: Live Highway Video Demonstration (01:30 - 03:30)
- **Action:** Double-click **`run_full_system.bat`** in `D:\ML_CBP` (or drag and drop `data\videos\sample3.mp4` onto it).
- **What Evaluators Will See:**
  1. A video window appears showing highway navigation with green drivable corridor polygons, polynomial lane boundaries, and tracked vehicle boxes.
  2. **HUD Telemetry Panel (Left):** Displays real-time System Status (`SAFE`, `CAUTION`, `STOP`), Active Hazard count, and Safety Rationale.
  3. **Bird's-Eye-View (BEV) Radar Inset (Top-Right):** Displays an orthographic top-down IPM map showing ego vehicle at the bottom, forward distance range rings (10m, 20m, 30m, 40m, 50m), and surrounding obstacles with velocity vectors.
- **Interactive Actions to Showcase:**
  - **Press `[SPACE]`:** Pause the video stream to freeze a frame.
    - *Say:* *"Notice how our sub-array memory slicing operates with zero full-canvas copies, keeping memory bandwidth under 150 KB per frame instead of thrashing 25 MB on 4K footage."*
  - **Press `[ . ]`:** Step forward frame-by-frame to demonstrate ByteTrack velocity vectors ($v_x, v_y$).
    - *Say:* *"Our ByteTrack scale expansion ratio distinguishes approaching hazards ($S_r > 1.22$) from traffic accelerating away ($S_r < 0.82$)."*
  - **Press `[s]`:** Save an instant screenshot to `results/screenshots/`.
  - **Press `[q]`:** Exit cleanly. Point out the latency summary table automatically printed in the console.

---

### Step 3: Multi-Scenario Automated Showcase (03:30 - 05:00)
- **Action:** Double-click **`run_all_scenarios.bat`** in `D:\ML_CBP`.
- **What Happens:**
  1. The console sequentially analyzes 5 challenging edge-case scenarios:
     - Highway Multi-Modal
     - Pothole Cavity Hazard (RDD2022 D40)
     - Curved Road Polynomial Boundary ($x = Ay^2 + By + C$)
     - Urban Intersection & Stop Sign
     - Low-Light Night Driving with Headlight Cones
  2. Upon completion, it automatically opens the **Interactive Evaluation Dashboard** (`results/evaluation_dashboard.html`) in your default web browser.
- **Talking Points on the Dashboard:**
  - Show the **Visual Gallery** with side-by-side annotated images.
  - Click on the **Viva Voce Accordion** to show the structured answers to evaluator questions.
  - Point to the **Expected Calibration Error (ECE)** and Brier score metrics demonstrating prediction reliability.

---

### Step 4: Automated Test Suite & Code Integrity (05:00 - 06:00)
- **Action:** Double-click **`run_tests.bat`** in `D:\ML_CBP`.
- **What Evaluators Will See:**
  - All 114 automated tests execute cleanly across 27 test modules, terminating in a green summary:
    ```text
    ============================= 114 passed in 15.24s =============================
    ```
- **Talking Point:**
  - *"Our prototype enforces rigorous software engineering with 114 unit tests across 27 modules covering coordinate roundtrip mapping, memory bounds, tracker eviction, and risk hysteresis."*

---

### Step 5: Evaluator Q&A Defense Cheatsheet (06:00+)

| Likely Question from Evaluator | Core Answer to Deliver | Detailed Reference |
| :--- | :--- | :--- |
| **"How do you evaluate distance without LiDAR?"** | Relative horizon disparity ($Z_{\text{rel}} = 1 - \frac{y_{\text{bottom}} - y_h}{H - y_h}$) + YOLO26 dense depth map median sampling across the inner 66% bounding box core. | [VIVA_QUESTIONS.md](file:///D:/ML_CBP/docs/VIVA_QUESTIONS.md) (Q2) |
| **"Why doesn't your HUD flicker between SAFE and STOP?"** | 3-frame asymmetric safety hysteresis (`HYSTERESIS_FRAMES = 3`). Upgrades to STOP occur instantly in 1 frame; downgrades require 3 consecutive calm frames. | [VIVA_QUESTIONS.md](file:///D:/ML_CBP/docs/VIVA_QUESTIONS.md) (Q5) |
| **"How do you detect potholes if COCO doesn't have them?"** | Dual-engine architecture: dedicated RDD2022 fine-tuned model (`road_damage_yolo26n.pt`) with a computer vision fallback using CLAHE contrast and a 2-frame persistence filter. | [ROAD_DAMAGE_TRAINING.md](file:///D:/ML_CBP/docs/ROAD_DAMAGE_TRAINING.md) |
| **"How does your pipeline handle 4K without lag?"** | Zero-copy sub-array HUD slicing (`canvas[y1:y2, x1:x2]`), saving 99.4% memory bandwidth, and letterbox coordinate decoupling. | [OPTIMIZATION_AUDIT.md](file:///D:/ML_CBP/docs/OPTIMIZATION_AUDIT.md) (Issue 2) |
| **"Is this ISO 26262 certified?"** | It is an academic perception prototype aligned with ISO 26262 principles: Freedom from Interference (FFI), deterministic CV fallbacks, and explainable safety rationales. | [FINAL_VALIDATION_REPORT.md](file:///D:/ML_CBP/docs/FINAL_VALIDATION_REPORT.md) |
