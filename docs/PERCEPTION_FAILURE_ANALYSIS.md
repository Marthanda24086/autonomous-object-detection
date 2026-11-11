# ForensiRoad: Perception Failure Analysis & Empirical Diagnostic Report

## 1. Executive Diagnostic Summary
Following the audit of representative scenario frames (`sample3_frame_0000`, `sample_frame_0000`, `pothole_hazard`, `curved_road`), every visible perception error highlighted in the field report was successfully reproduced, isolated, and traced to specific failure mechanisms in the pipeline.

---

## 2. Forensic Failure Breakdown & Root Causes

### Failure 1: Massive Pothole Bounding Boxes Covering Road Sections
- **Observed Symptom:** Pothole detections span up to $210 \times 245\text{ px}$ (spanning the entire bottom of the frame from $y=474$ to $y=719$), covering multiple lanes and triggering emergency stops.
- **Root Cause:**
  1. The deep-learning checkpoint `models/road_damage_yolo26n.pt` predicted 0 bounding boxes on test frames (`test.jpg`, `sample_frame_0000`).
  2. In `src/perception/road_damage_detection.py`, when deep learning predictions are empty, execution falls back to `_detect_cavities_multiscale`.
  3. `_detect_cavities_multiscale` applies Gaussian adaptive thresholding on dark pixel intensities without perspective height constraints. Asphalt curbs, road shoulders, and shadowed lane margins at the bottom of the camera view are segmented as dark blobs and classified as "D40 Potholes" with aspect ratios within $[0.35, 2.6]$.
  4. The bounding box reaches $y=719$ because the car hood/bottom edge of the camera view forms a continuous dark contour.

---

### Failure 2: Questionable Transverse Crack (D10) Localization
- **Observed Symptom:** A narrow bounding box $[1696, 505, 1911, 531]$ ($215 \times 26\text{ px}$) appears on the extreme right border of `sample3_frame_0300`.
- **Root Cause:**
  1. The CV fallback in `_detect_cavities_multiscale` classifies contours with aspect ratio $> 2.6$ as "D10 Transverse Crack" or $< 0.35$ as "D00 Longitudinal Crack".
  2. On highway scenes with guardrails or road berms at the horizon ($y \approx 500$), the horizontal edge of the guardrail or roadside curb produces high gradient contours, erroneously labeled as a transverse road crack with static confidence $0.65$.

---

### Failure 3: Lane Boundaries Not Following Curved Markings
- **Observed Symptom:** In `data/images/curved_road.jpg` and `sample3`, lane markings curve towards the vanishing point, but the detector either fails completely or drops the right boundary.
- **Root Cause:**
  1. In `src/perception/lane_detection.py`, the slope filtering condition strictly requires:
     $$\text{left lane: } \text{slope} < 0 \text{ and } x_1, x_2 < 0.53W$$
     $$\text{right lane: } \text{slope} > 0 \text{ and } x_1, x_2 > 0.47W$$
  2. In sharp right curves, the right lane marking often curves past center or exhibits near-vertical/negative slopes in the upper horizon. Such Hough segments are discarded.
  3. Furthermore, when only one boundary (e.g. left) is extracted, `LaneDetector` returned `polygon = []`, forcing `NavigationCorridor` to drop the detected lane lines and fall back to rectangular central geometry.

---

### Failure 4: Drivable-Area Overlay Alignment & Key Mismatch
- **Observed Symptom:** Drivable corridor is geometrically disconnected from lane markings or snaps to a generic central box.
- **Root Cause:**
  1. Key mismatch bug: `NavigationCorridor.construct_corridor()` returns `{"polygon": polygon, ...}`, but `src/main.py` (line 424) and downstream modules queried `corridor_info.get("corridor_polygon")`!
  2. Because `"corridor_polygon"` was `None`, downstream `BlockedLaneIntelligence` fell back to a static rectangular trapezoid spanning $0.32W$ to $0.68W$ ($691\text{ px}$ wide on 1080p).

---

### Failure 5: False FULLY_OBSTRUCTED Classification
- **Observed Symptom:** `sample3_frame_0000` is declared `FULLY_OBSTRUCTED` by a car with 100% occupancy, even though the road ahead is completely clear.
- **Root Cause:**
  1. In `sample3_frame_0000`, a vehicle is traveling in the right adjacent lane at $[843.0, 389.7, 1580.3, 1021.3]$ ($737\text{ px}$ wide).
  2. Due to the fallback trapezoid spanning from $x=614$ to $x=1305$, the right-lane vehicle's ground contact point ($x=1211.6, y=1021.3$) fell inside the broad fallback trapezoid.
  3. Its horizontal bounding box width ($737\text{ px}$) exceeded `ego_bottom_width` ($1920 \times 0.36 = 691.2\text{ px}$), producing `occupancy_ratio = 1.0` and declaring 100% full lane obstruction.

---

### Failure 6: Incorrect Damage-to-Lane Occupancy Interaction
- **Observed Symptom:** Potholes detected on road shoulders trigger `PARTIALLY_OBSTRUCTED` and system `STOP`.
- **Root Cause:**
  1. In `road_damage_detection.py`, `in_corridor` tested against bounding box extents `corr_x_min` and `corr_x_max` of the entire trapezoid rather than testing the pothole's physical coordinates against the true polygon.
  2. In `blocked_lane_intelligence.py`, any D40 pothole with `in_corridor=True` automatically forced `max_occupancy_ratio = max(max_occupancy_ratio, 0.40)`.
  3. A surface defect is a road roughness hazard requiring `CAUTION`, not a physical barricade that halts the vehicle.

---

### Failure 7: CPU Fallback Reason (Hardware & PyTorch ABI Audit)
- **Observed Symptom:** System runs on CPU fallback despite an RTX 5060 Laptop GPU.
- **Empirical Proof:**
  - Physical GPU: NVIDIA GeForce RTX 5060 Laptop GPU (8151 MiB VRAM, Driver 592.82, CUDA 13.1 capability).
  - Virtual Environment: `D:\ML_CBP\.venv` runs **Python 3.14.6** (`cp314`).
  - PyTorch Official Releases: As confirmed via `uv pip install "torch==2.6.0+cu124" --dry-run`, PyTorch officially builds CUDA wheels for Windows only up to Python 3.13 (`cp39`, `cp310`, `cp311`, `cp312`, `cp313`). Python 3.14 (`cp314`) has no official CUDA binary distributions on PyPI; only CPU wheels exist.
  - Python 3.12 (`cp312`) runtime is installed at `C:\Users\chilu\AppData\Roaming\uv\python\cpython-3.12.13-windows-x86_64-none\python.exe`.
