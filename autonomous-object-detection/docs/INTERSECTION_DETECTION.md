# Side Road, Branching Path, and Intersection Detection

## 1. Overview
The **Intersection Detection** module (`src/perception/intersection_detection.py`) detects road structures that branch away from or connect to the main carriageway, including left/right side roads, T-junctions, and cross intersections.

---

## 2. Detection Methodology

```mermaid
flowchart LR
    DrivableMask[Drivable Road Surface Mask] --> CropROI[Extract Mid-Horizon Band 45% to 75% Frame Height]
    CropROI --> LeftSpan[Analyze Pixels Left of Corridor X_min]
    CropROI --> RightSpan[Analyze Pixels Right of Corridor X_max]
    LeftSpan --> CheckL{Area > Threshold?}
    RightSpan --> CheckR{Area > Threshold?}
    CheckL -->|Yes| LeftBranch[LEFT_SIDE_ROAD Detected]
    CheckR -->|Yes| RightBranch[RIGHT_SIDE_ROAD Detected]
    LeftBranch & RightBranch --> CrossInt[CROSS_INTERSECTION]
    LeftBranch --> EntryL[Construct Left Junction Entry Zone]
    RightBranch --> EntryR[Construct Right Junction Entry Zone]
```

---

## 3. Supported Junction Categories

- `NONE`: Linear road without branching connections.
- `LEFT_SIDE_ROAD`: Branching path or side street connecting from the left.
- `RIGHT_SIDE_ROAD`: Branching path, exit ramp, or side street connecting from the right.
- `CROSS_INTERSECTION`: Both left and right branches detected concurrently.
- `T_JUNCTION`: Perpendicular termination of the driving path requiring a left or right turn.

---

## 4. Cross-Traffic Entry Monitoring

For each detected intersection, an **Entry Zone** polygon is constructed. The module continuously tracks object detections to identify vehicles entering from the side road (`is_vehicle_entering_from_side()`), escalating system risk to `CAUTION` to prepare the driver for potential cross-traffic intrusion.
