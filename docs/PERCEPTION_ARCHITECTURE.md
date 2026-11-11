# ForensiRoad Perception Architecture Specification

## 1. System Overview
**ForensiRoad** is a modular, multi-task computer vision and deep learning perception system engineered for autonomous driving perception, road geometry understanding, surface hazard detection, and explainable collision risk assessment.

Unlike single-purpose detection frameworks, ForensiRoad integrates distinct perception heads into a unified data contract (`FramePerceptionResult`), executing spatial reasoning across ego and adjacent road corridors.

---

## 2. Layered Perception Architecture

```
                    +------------------------------------------+
                    |           Raw Camera Stream              |
                    |        (Image / Video / Webcam)          |
                    +--------------------+---------------------+
                                         |
                                         v
                    +--------------------+---------------------+
                    |       Input Pipeline & Calibration       |
                    |    (Aspect-Preserved Resizing / CLAHE)   |
                    +--------------------+---------------------+
                                         |
     +-------------------+---------------+-------------------+-------------------+
     |                   |                                   |                   |
     v                   v                                   v                   v
+----+----+      +-------+-------+                   +-------+-------+   +-------+-------+
| YOLO26  |      | Road Surface  |                   | Polynomial    |   | Depth /       |
| Primary |      | Segmentation  |                   | Lane Markings |   | Proximity     |
| 80-cls  |      | (Drivable/Sem)|                   | (|A| <= 6e-4) |   | Monocular     |
+----+----+      +-------+-------+                   +-------+-------+   +-------+-------+
     |                   |                                   |                   |
     +---------+---------+                                   |                   |
               |                                             |                   |
               v                                             v                   |
     +---------+---------+                       +-----------+-----------+       |
     | Multi-Head Fusion |                       | Navigation Corridor & |       |
     | (RDD2022 Hazards) |                       | Multi-Lane Polygon    |       |
     +---------+---------+                       +-----------+-----------+       |
               |                                             |                   |
               +----------------------+----------------------+                   |
                                      |                                          |
                                      v                                          v
                         +------------+------------+                 +-----------+-----------+
                         | Blocked Lane Intel      |                 | Multi-Object Tracking |
                         | (Ground-Contact Spatial)|                 | (ByteTrack / Smooth)  |
                         +------------+------------+                 +-----------+-----------+
                                      |                                          |
                                      +--------------------+---------------------+
                                                           |
                                                           v
                                            +--------------+--------------+
                                            | Risk Assessment Arbiter     |
                                            | (SAFE/CAUTION/STOP/UNKNOWN) |
                                            +--------------+--------------+
                                                           |
                                                           v
                                            +--------------+--------------+
                                            | Telemetry HUD & Annotator   |
                                            | (Aspect-Preserved Display)  |
                                            +-----------------------------+
```

---

## 3. Core Modules & Data Contracts

### 3.1 Central Data Contract (`src/perception/data_contract.py`)
All downstream perception modules communicate using strict, strongly-typed Python dataclasses:

- **`Detection`**: Represents localized actors. Enforces spatial boundary invariants $0 \le x_1 < x_2 \le W - 1$ and $0 \le y_1 < y_2 \le H - 1$. Automatically computes ground contact baseline:
  $$\mathbf{p}_{\text{ground}} = \left(\frac{x_1 + x_2}{2}, y_2\right)$$
- **`LaneGeometry`**: Stores left and right polynomial curves, lane width, departure offset, and curvature categorization (`STRAIGHT`, `CURVE_LEFT`, `CURVE_RIGHT`).
- **`RoadSurfaceGeometry`**: Drivable surface area polygon, paved boundaries, and confidence score.
- **`RoadDamageHazard`**: Structural road defects (RDD2022: D40 Pothole, D00 Longitudinal Crack, D10 Transverse Crack, D20 Alligator Crack) with path intersection relations.
- **`BlockedLaneEvent`**: Corridor blockage state (`CLEAR`, `PARTIALLY_OBSTRUCTED`, `FULLY_OBSTRUCTED`), lateral clearance in pixels, and alternative escape routes.
- **`FramePerceptionResult`**: Unified snapshot containing all perception telemetry per frame.

---

## 4. Perception Pipelines in Detail

### 4.1 Primary Object Detector (`src/detector.py`)
- Checkpoints: `yolo26n.pt` (3.2M params), `yolo26s.pt` (9.6M params).
- Feature Extraction: Backbone with multi-scale feature pyramids.
- Coordinate Sanitization: Strict clamping of bounding boxes via `np.clip` preventing border overflow.
- Overlap Deduplication: Cross-class Non-Maximum Suppression ($\text{IoU} \ge 0.70$) suppressing duplicate bounding boxes across ambiguous vehicle classes (`car`, `truck`, `bus`).

### 4.2 Road Surface & Boundary Extraction (`src/perception/road_detection.py`)
- Paved surface vs. drivable area separation.
- Boundary extraction using morphological contour filtering with frame-bound clipping:
  $$x_{\text{smooth}} \in [0, W - 1]$$
- Avoids runaway polygon leaks by validating lateral boundary continuity.

### 4.3 Polynomial Lane Detection (`src/perception/lane_detection.py`)
- Dual-line 2nd-degree polynomial fitting:
  $$x(y) = A \cdot y^2 + B \cdot y + C$$
- **Curvature Stabilization Constraint:** Enforces $|A| \le 0.0006$. High quadratic coefficients from noisy edge points are clamped or degraded to linear fits ($A = 0$), completely eliminating parabolic looping artifacts across adjacent lanes.
- Boundary cross-over detection rejects intersecting left/right trajectories.

### 4.4 Road Damage & Hazard Perception (`src/perception/road_damage_detection.py`)
- Fine-tuned RDD2022 checkpoint: `models/road_damage_yolo26n.pt`.
- Area filtering: Pothole bounding box area clamped to $\le 3.5\%$ of frame area to eliminate false positives from asphalt shadows.
- Severity scoring decoupled from model confidence:
  - `MILD`: Area $< 0.8\%$ of frame.
  - `MODERATE`: Area $0.8\% - 2.0\%$ of frame.
  - `SEVERE`: Area $> 2.0\%$ or direct ego-path intersection.

### 4.5 Blocked-Lane Intelligence (`src/perception/blocked_lane_intelligence.py`)
- Evaluates ground-contact point $\mathbf{p}_{\text{ground}}$ via `cv2.pointPolygonTest` against ego corridor.
- Computes horizontal lane occupancy ratio:
  $$\text{OccRatio} = \frac{x_2 - x_1}{W_{\text{corridor}}(y_2)}$$
- Computes available lateral clearance:
  $$\text{Clearance}_{\text{px}} = (1.0 - \text{OccRatio}) \times W_{\text{corridor}}$$
- Classifies corridor blockage state:
  - `CLEAR`: $\text{OccRatio} < 0.15$.
  - `PARTIALLY_OBSTRUCTED`: $0.15 \le \text{OccRatio} < 0.70$.
  - `FULLY_OBSTRUCTED`: $\text{OccRatio} \ge 0.70$ or severe D40 pothole in path.

### 4.6 Multi-Object Tracking & Kinematics (`src/perception/tracker.py`)
- ByteTrack association with bounding box coordinate tracking.
- Temporal class stabilization: Decaying evidence accumulation ($w_t = 0.88 \cdot w_{t-1} + \text{conf}$) eliminates rapid class flickering between visually similar vehicles.
- 2D velocity estimation: $(v_x, v_y)$ in px/frame.
- Kinematic trajectory extrapolation for $t \in [5, 10, 15]$ frames ahead.

### 4.7 Risk Assessment Arbiter (`src/perception/risk_assessment.py`)
- Rule-based safety state machine with 6 discrete operational states:
  - `SAFE`: Free corridor, adequate headway, high visibility.
  - `CAUTION`: Approaching vehicles, moderate lateral intrusion, partial blockage.
  - `STOP`: Full lane obstruction, pedestrian in driving corridor, red traffic light.
  - `LOW_VISIBILITY`: Severe fog, dark conditions, contrast ratio $< 18.0$.
  - `PERCEPTION_DEGRADED`: Obscured camera lens, missing lane and road contours.
  - `UNKNOWN`: Uninitialized state or zero valid sensor telemetry.
