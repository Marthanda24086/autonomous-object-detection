# Autonomous Road Perception and Hazard Detection System Architecture

**Project Title:** Deep Learning-Based Real-Time Object Detection for Autonomous Navigation Systems [YOLO26 Upgrade]  
**Target Hardware:** AMD Ryzen 7 AI + NVIDIA RTX 5060 (8GB VRAM) + 16GB RAM  
**Software Stack:** Python 3.14, Ultralytics YOLO26, OpenCV, PyTorch, NumPy, ByteTrack  

---

## 1. System Pipeline Architecture

```mermaid
flowchart TD
    VideoSource[Camera / Video / Image Source] --> UniversalResolver[Universal Input Resolver src/input_handler.py]
    UniversalResolver --> Downscaler[Optional Resolution Downscaler --resize-to 1280]
    
    Downscaler --> YOLO_Detect[YOLO26 Object Detector yolo26n.pt / yolo26s.pt]
    Downscaler --> YOLO_Seg[Semantic Road Segmentation yolo26n-sem.pt]
    Downscaler --> YOLO_Depth[Monocular Depth Estimation yolo26n-depth.pt]
    
    YOLO_Detect --> Tracker[ByteTrack Multi-Object Tracker]
    Tracker --> MotionDynamics[2D Motion Dynamics & Scale Change]
    
    YOLO_Seg --> RoadEngine[Road Detection: Surface, Boundaries, Curvature]
    YOLO_Seg --> DividerEngine[Road Dividers, Medians, Guardrails]
    YOLO_Seg --> IntersectionEngine[Side Roads, T-Junctions, Cross Intersections]
    
    Downscaler --> LaneEngine[OpenCV Lane Detection & Departure Warning]
    Downscaler --> DamageEngine[Pothole & Road Damage Detection RDD2022]
    
    YOLO_Detect & YOLO_Seg --> RoadsideEngine[Roadside vs Corridor Partitioning]
    
    LaneEngine & RoadEngine & DividerEngine --> CorridorEngine[Adaptive Navigation Corridor]
    
    CorridorEngine & YOLO_Depth & MotionDynamics --> ProximityEngine[Proximity Estimation NEAR / MEDIUM / FAR]
    
    ProximityEngine & DamageEngine & DividerEngine & IntersectionEngine & LaneEngine --> RiskEngine[Multi-Hazard Safety Risk Assessor]
    
    RiskEngine --> Status[Safety Decision: SAFE / CAUTION / STOP]
    Status --> Visualizer[Resolution-Adaptive HUD Dashboard & Overlay]
```

---

## 2. Perception Modules Summary

| Module | Implementation | Primary Output |
| :--- | :--- | :--- |
| **Universal Input Handler** | `src/input_handler.py` | Handles any image, video container, network stream, or batch folder. |
| **Object Detection & Tracking** | `src/detector.py`, `src/perception/tracker.py` | Vehicles, pedestrians, cyclists, tracking IDs, motion vectors. |
| **Road Surface & Boundaries** | `src/perception/road_detection.py` | Drivable polygon, outer road boundaries, road curvature. |
| **Lane Detection & Departure** | `src/perception/lane_detection.py` | Lane lines, center offset, departure alert (CENTERED, DEPARTING_LEFT/RIGHT). |
| **Road Dividers & Medians** | `src/perception/road_divider_detection.py` | Central medians, concrete barriers, metal guardrails, curbs. |
| **Intersections & Side Roads** | `src/perception/intersection_detection.py` | Left/right side branches, cross intersections, junction entry zones. |
| **Potholes & Road Damage** | `src/perception/road_damage_detection.py` | Potholes (D40), longitudinal/transverse/alligator cracks (D00, D10, D20). |
| **Roadside Hazard Classifier** | `src/perception/roadside_detection.py` | Separates active lane obstacles from peripheral roadside objects. |
| **Adaptive Corridor** | `src/perception/navigation_corridor.py` | Multi-source travel path polygon with divider avoidance. |
| **Multi-Hazard Risk Engine** | `src/perception/risk_assessment.py` | Explainable SAFE / CAUTION / STOP status with safety hysteresis. |
| **HUD Visualization** | `src/visualization.py` | Real-time telemetry, danger halo, translucent overlays, layer toggles. |

---

## 3. Technical Honesty & Academic Standards
- **Monocular Depth:** Relative depth metrics are used for spatial categorization (NEAR / MEDIUM / FAR), not certified metric millimeter LiDAR.
- **Safety Status:** Driver-assistance indicators, not certified drive-by-wire brake actuation.
- **Model Checkpoints:** Clearly identifies when standard COCO, Cityscapes semantic segmentation, or custom fine-tuned checkpoints are active.
