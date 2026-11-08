# Testing and Quality Assurance Documentation

## 1. Testing Framework and Architecture

The project incorporates an automated, hardware-independent test suite built on **pytest (v9.1.1)**. 

### Core Testing Principles
1. **Zero External Hardware Dependency:** All 70 test cases run completely on standard CPU without requiring CUDA or physical camera devices.
2. **Deterministic Synthetic Test Data:** Synthetic geometric frames, gradient patterns, and simulated detection dictionaries are constructed in-memory (`tests/conftest.py`) to validate boundary conditions and algorithmic logic deterministically.
3. **Comprehensive Subsystem Coverage:** Tests cover every perception module, model manager caching, video aspect-ratio transforms, and multi-hazard risk engine state transitions.

---

## 2. Test Execution and Results

### 2.1 Execution Command
From the project root directory:
```powershell
.venv\Scripts\pytest.exe tests/ -v
```

### 2.2 Verified Execution Summary
```
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-9.1.1, pluggy-1.6.0 -- D:\ML_CBP\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: D:\ML_CBP
plugins: anyio-4.15.1
collected 70 items

tests/test_damage_temporal_tracking.py ......................... [  4%]
tests/test_depth_and_proximity.py .............................. [  8%]
tests/test_detection.py ........................................ [ 12%]
tests/test_input_handler.py .................................... [ 22%]
tests/test_intersections.py .................................... [ 27%]
tests/test_lane_detection.py ................................... [ 31%]
tests/test_model_manager.py .................................... [ 35%]
tests/test_navigation_and_risk.py .............................. [ 45%]
tests/test_potholes.py ......................................... [ 48%]
tests/test_risk_assessment.py .................................. [ 58%]
tests/test_road_detection.py ................................... [ 62%]
tests/test_road_dividers.py .................................... [ 67%]
tests/test_road_segmentation.py ................................ [ 70%]
tests/test_roadside.py ......................................... [ 71%]
tests/test_tracking_and_motion.py .............................. [ 77%]
tests/test_traffic_recognition.py .............................. [ 84%]
tests/test_velocity_risk.py .................................... [ 88%]
tests/test_video_pipeline.py ................................... [ 95%]
tests/test_video_playback_controls.py .......................... [100%]

============================= 70 passed in 6.05s ==============================
```

---

## 3. Subsystem Test Modules Breakdown

| Test Module | Test Functions | Focus Area & Verified Behaviors |
|:---|:---:|:---|
| `test_damage_temporal_tracking.py` | 3 | Multi-frame temporal confirmation buffer; transient single-frame noise rejection; path-relative classification. |
| `test_depth_and_proximity.py` | 3 | Bounding-box depth ROI extraction; 2D area ratio + depth percentile fusion; proximity categorization (`NEAR`, `MEDIUM`, `FAR`). |
| `test_detection.py` | 3 | Cyclist heuristic derivation (person + bike overlap); empty/corrupt frame handling; detection dictionary structure validation. |
| `test_input_handler.py` | 7 | Resolving webcams (`0`), video files (`.mp4`), static images (`.jpg`), directories, and RTSP streams; output path suggestion. |
| `test_intersections.py` | 3 | Lateral road boundary divergence; side branch classification; cross-traffic intrusion detection. |
| `test_lane_detection.py` | 3 | Second-order polynomial curve fitting; missing boundary fallbacks; lane departure warning calculation. |
| `test_model_manager.py` | 3 | Singleton instantiation; device resolution (CUDA vs CPU); model caching and safe memory release. |
| `test_navigation_and_risk.py` | 7 | Adaptive corridor construction; geometric fallback polygon; pedestrian stop override; traffic light red state override; hysteresis latching. |
| `test_potholes.py` | 2 | Detector initialization; computer vision cavity/gradient defect extraction on synthetic potholes. |
| `test_risk_assessment.py` | 7 | Corridor occupancy boundary checks; single-object risk evaluations; frame-level safety state assignment. |
| `test_road_detection.py` | 3 | Empty frame resilience; fallback road mask synthesis; boundary extraction and road curvature estimation (`STRAIGHT`, `CURVE_LEFT`, `CURVE_RIGHT`). |
| `test_road_dividers.py` | 3 | Central median identification; Jersey barrier and guardrail classification; lateral clearance evaluation. |
| `test_road_segmentation.py` | 2 | Cityscapes mask resizing; label tensor extraction; invalid frame graceful degradation. |
| `test_roadside.py` | 1 | Classification of peripheral non-hazardous objects (parked cars, utility poles) vs active travel corridor hazards. |
| `test_tracking_and_motion.py` | 4 | Track initialization; centroid velocity vectors; approaching scale growth rate; stale track eviction. |
| `test_traffic_recognition.py` | 5 | HSV color thresholding; red, yellow, and green traffic signal classification; traffic sign filtering. |
| `test_velocity_risk.py` | 3 | Velocity computation across temporal histories; approaching vs receding risk escalation; depth buffer cleanup. |
| `test_video_pipeline.py` | 5 | Aspect-ratio-preserving letterboxing; portrait and landscape handling; forward and inverse coordinate restoration; display fitting. |
| `test_video_playback_controls.py` | 3 | Frame resize with preserved aspect ratio; synthetic video property reading; robust OpenCV video writer initialization. |

---

## 4. Key Test Cases and Scenarios

### 4.1 Safety Latching & Hysteresis Test (`test_navigation_and_risk.py`)
- **Scenario:** A pedestrian enters the navigation corridor on frame $t$, triggering an emergency `STOP`. On frame $t+1$, detection briefly drops out due to occlusion.
- **Verification:** The test verifies that the `RiskAssessor` enforces temporal hysteresis, holding the `STOP` state for at least 3 frames before transitioning to `CAUTION` or `SAFE`, preventing rapid actuation chatter.

### 4.2 Traffic Signal Override Test (`test_navigation_and_risk.py`)
- **Scenario:** The roadway ahead is completely clear of physical obstacles, but a traffic signal is detected in the `RED` state.
- **Verification:** The test validates that the `RED` traffic signal immediately forces the system safety state to `STOP` with rationale `"RED Traffic Light detected active: Immediate stop required"`, superseding the clear corridor state.

### 4.3 Coordinate Restoration Roundtrip (`test_video_pipeline.py`)
- **Scenario:** A high-resolution $1920 \times 1080$ frame is letterboxed into a $640 \times 640$ tensor with asymmetric top/bottom padding.
- **Verification:** The test creates bounding boxes in the letterboxed coordinate system and passes them through `restore_coordinates`. It verifies with floating-point tolerance ($\epsilon < 10^{-4}$) that the restored bounding boxes align precisely with original canvas pixels without aspect skew.

---

## 5. Known Limitations and Test Boundaries

1. **Hardware In-Loop Testing:** The automated test suite evaluates algorithmic correctness and software interfaces on synthetic and sample data. Dynamic vehicular hardware-in-the-loop (HIL) latency testing and CAN bus brake actuation testing are outside the scope of this unit test suite.
2. **Adverse Weather Data:** Synthetic tests validate dark cavity detection and boundary fitting, but full quantitative benchmarking under extreme adverse weather (heavy snowfall, deluge rain, dense fog) remains future work.
