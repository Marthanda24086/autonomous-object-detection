# Road Damage & Pothole Detection Training and Integration Guide

## 1. Overview
The Road Damage Detection module targets structural asphalt defects, potholes, and road surface hazards using standards established by the Global Road Damage Detection Challenge (RDD2022).

---

## 2. Supported Damage Categories (RDD2022 Standard)

The system classifies road damage according to the official four-tier RDD taxonomy:

| Code | Damage Category | Description | Severity Impact |
| :---: | :--- | :--- | :---: |
| **`D00`** | **Longitudinal Crack** | Linear cracks parallel to the road centerline, typically caused by wheel track fatigue or paving joint failure. | Moderate / Monitor |
| **`D10`** | **Transverse Crack** | Cracks perpendicular to the direction of travel, usually induced by thermal shrinkage and sub-base movement. | Moderate / Caution |
| **`D20`** | **Alligator / Fatigue Crack** | Interconnected network of hexagonal cracks indicating structural sub-base failure under repeated vehicle loads. | Significant / Caution |
| **`D40`** | **Pothole / Cavity** | Bowl-shaped structural depression in the pavement surface exceeding 25mm depth, presenting an immediate tire, suspension, or rollover hazard. | Critical / Immediate STOP / Evasive Action |

---

## 3. Dual-Layer Perception Architecture

To balance real-time execution with robust defect localization, the system utilizes a hybrid perception architecture:

```mermaid
flowchart TD
    Frame[Input Video Frame] --> Horizon[Adaptive Horizon Slicing: Lower 60% of Frame]
    Horizon --> BranchA[Branch A: YOLO26 Object Detection]
    Horizon --> BranchB[Branch B: Computer-Vision Edge & Cavity Extraction]
    BranchA --> Merge[Spatial NMS & Multi-Candidate Fusion]
    BranchB --> Merge
    Merge --> Temporal[TemporalDamageTracker: Centroid Proximity & Hit Confirmation]
    Temporal --> PathClass[3-Tier Corridor Analysis: Inside / Near / Outside Driving Path]
    PathClass --> Risk[Explainable Collision & Hazard Risk Assessment]
```

### Branch A: Deep Learning Model Integration
- Checkpoint: `models/yolo26n-damage.pt` (fine-tuned on RDD2022 dataset).
- Executed on a scheduled interval (default: every 3rd frame) or on-demand.
- Detects multi-class damage boundaries with calibrated confidence thresholds.

### Branch B: Algorithmic Cavity & Shadow Fallback
- Activated when the dedicated DL checkpoint is unavailable or during intermediate frames.
- Slices the lower 55% road region to eliminate irrelevant sky and horizon content.
- Applies **CLAHE** (Contrast Limited Adaptive Histogram Equalization, `clipLimit=2.5, tileGridSize=(8,8)`) to normalize deep shadows, wet patches, and harsh direct sunlight.
- Uses morphological opening and gradient thresholding to isolate localized asphalt voids and sunken depressions.

---

## 4. Multi-Frame Temporal Consistency (`TemporalDamageTracker`)

Single-frame defect detection on raw video frequently suffers from transient false positives caused by vehicle shadows, manhole covers, dark oil stains, or passing tree silhouettes. 

The `TemporalDamageTracker` class eliminates these artifacts:
1. **Centroid Proximity Association**: Matches incoming detections against active tracks using Euclidean distance thresholding ($\le 65.0\text{ px}$).
2. **Hit Counter Confirmation**: Requires a defect to persist for at least $2$ consecutive frames before marking `is_confirmed = True`. Transient 1-frame spikes are suppressed from triggering false braking warnings.
3. **Temporal Confidence Smoothing**: Averages confidence scores over an 8-frame moving window.
4. **Stale Track Eviction**: Purges tracks that remain unobserved for more than $4$ frames.

---

## 5. Path-Relative Risk Classification

Detected defects are evaluated relative to the vehicle's adaptive navigation corridor:

1. **`INSIDE_DRIVING_PATH`**: The defect directly intersects the current vehicle corridor. If classified as `D40` (Pothole) with `NEAR` proximity, an immediate **STOP / Evasive Maneuver** alert is triggered.
2. **`NEAR_DRIVING_PATH`**: The defect is situated within 60 px of the corridor boundary. Triggers **CAUTION** with advisory steering guidance.
3. **`OUTSIDE_DRIVING_PATH`**: The defect is located on the shoulder or adjacent lane. Recorded in the damage inventory without interrupting vehicle cruising speed.

---

## 6. Training Pipeline from RDD2022 Dataset

To retrain or fine-tune YOLO26 on custom road damage footage:

```bash
# 1. Prepare dataset structure
python scripts/prepare_rdd2022.py --data-dir data/rdd2022/ --output data/datasets/rdd2022_yolo/

# 2. Train YOLO26 nano checkpoint
yolo train model=models/yolo26n.pt data=data/datasets/rdd2022_yolo/dataset.yaml epochs=50 imgsz=640 batch=16
```
