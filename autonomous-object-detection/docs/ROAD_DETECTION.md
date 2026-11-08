# Advanced Road Surface and Road Boundary Detection

## 1. Overview
The **Road Detection** module (`src/perception/road_detection.py`) identifies the traversable road surface, distinguishes drivable asphalt from non-drivable regions (sidewalks, terrain, barriers), extracts smoothed left/right outer road boundaries, and calculates road curvature.

---

## 2. Algorithm Pipeline

```mermaid
flowchart TD
    Frame[Input Video Frame] --> SemSeg[YOLO26 Semantic Segmentation yolo26n-sem.pt]
    SemSeg --> MaskCheck{Is Model Available?}
    MaskCheck -->|Yes| RawMask[Extract Class 0: Road & Class 1: Sidewalk]
    MaskCheck -->|No| FallbackMask[Adaptive Color & Edge Perspective Heuristic]
    RawMask --> CleanMask[Morphological Closing 7x7 Kernel]
    FallbackMask --> CleanMask
    CleanMask --> Scanlines[16 Horizontal Scanlines across Lower 55% Horizon]
    Scanlines --> Boundaries[Left & Right Outer Edge Points]
    Boundaries --> Polyfit[2nd-Order Polynomial Boundary Fit & Smoothing]
    Polyfit --> Polygon[Drivable Area Polygon]
    Polyfit --> Curvature[Road Curvature Trajectory: STRAIGHT / LEFT / RIGHT]
    Polygon --> Visualizer[Translucent Emerald Green Overlay]
```

---

## 3. Road Boundaries vs. Lane Lines

It is critical in autonomous driving perception not to conflate **road boundaries** with **lane boundaries**:
- **Lane Markings:** Internal dividing lines separating adjacent travel lanes in the same or opposite direction.
- **Road Boundaries:** The physical limits of the asphalt surface (e.g., asphalt edges, raised curbs, or unpaved shoulders). A single two-way road has two outer road boundaries, but may contain 2 to 6 internal lane boundaries.

The road detector extracts the physical road envelope, allowing the vehicle to understand the complete navigable domain even when lane lines are worn away or absent.

---

## 4. Key Outputs & Data Structures

```python
{
    "drivable_mask": np.ndarray,      # Binary uint8 mask (255 = road, 0 = elsewhere)
    "sidewalk_mask": np.ndarray,      # Binary uint8 mask of pedestrian sidewalks
    "left_boundary": [(x, y), ...],   # Smoothed left boundary coordinates
    "right_boundary": [(x, y), ...],  # Smoothed right boundary coordinates
    "road_center": [(x, y), ...],     # Central trajectory spine
    "drivable_polygon": np.ndarray,   # Enclosed polygon of traversable surface
    "road_area_ratio": 0.42,          # Fraction of frame occupied by road
    "curvature": "STRAIGHT",          # 'STRAIGHT', 'CURVE_LEFT', or 'CURVE_RIGHT'
    "available": True
}
```

---

## 5. Performance Characteristics

- **Inference Scheduling:** Runs every 4th frame (`SEGMENTATION_INTERVAL = 4`) during live video streaming to ensure 40+ FPS real-time operation on laptop hardware.
- **Interpolation:** Mask coordinates are maintained in temporal history buffers to provide seamless multi-frame stability.
