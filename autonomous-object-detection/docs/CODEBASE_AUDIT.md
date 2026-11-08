# Codebase Audit: Autonomous Road Perception and Hazard Detection System

**Date:** March 2026  
**Target Hardware:** AMD Ryzen 7 AI (CPU) + NVIDIA GeForce RTX 5060 (8GB VRAM) + 16GB RAM  
**Base Architecture:** Ultralytics YOLO26  
**Repository:** `d:\ML_CBP\autonomous-object-detection`

---

## 1. Executive Summary

This audit assesses the state of the perception codebase before implementing the advanced road perception, divider detection, intersection recognition, pothole/road damage detection, and multi-layer hazard evaluation components. 

The existing application successfully upgraded from YOLOv8 to YOLO26, providing real-time 2D object detection, ByteTrack tracking, monocular depth estimation, initial semantic segmentation, and universal media ingestion (yielding 44.16 FPS in accelerated mode). However, to evolve into a complete, academic autonomous road perception and hazard detection prototype, several key capabilities require dedicated architectural expansion.

---

## 2. Component-by-Component Assessment

| Component | Current State | Deficiencies & Gaps | Required Enhancement |
| :--- | :--- | :--- | :--- |
| **Main Engine (`src/main.py`)** | Orchestrates detection, tracking, universal media, batch mode, downscaling. | Lacks modular dispatch for new perception layers (dividers, intersections, potholes, roadside hazards). | Integrate toggles and processing pipelines for all 6 new perception modules. |
| **Configuration (`src/config.py`, `config.yaml`)** | Hardware detection, color palettes, scheduling intervals. | Missing thresholds/classes for medians, guardrails, intersections, RDD2022 road damages. | Add divider categories, RDD2022 class mappings, intersection thresholds, and visualization colors. |
| **Model Manager (`src/models_manager.py`)** | Caching, dynamic loading, FP16 flag. | Models are loaded synchronously; no explicit check for custom-trained road damage checkpoints. | Support custom checkpoint resolution (`best.pt`, `road_damage_yolo26.pt`) with graceful fallback. |
| **Detection Engine (`src/detector.py`)** | Wraps YOLO26 COCO classes (`person`, `car`, `truck`, `bicycle`, etc.). Cyclist derivation. | Does not recognize road damage (potholes/cracks) as COCO lacks these classes. | Maintain separation between COCO general detection and dedicated road damage detector. |
| **Road Detection (`road_segmentation.py`)** | Basic mask extraction for Cityscapes class 0 (`road`) and class 1 (`sidewalk`). | No boundary extraction (left/right road edges), no drivable polygon calculation, no curvature estimation. | Build `road_detection.py` computing smoothed road boundaries, road center, and drivable polygon. |
| **Lane Detection (`lane_detection.py`)** | OpenCV Hough transform + quadratic polyfit on synthetic lanes. | Fails on real dashcam footage without adaptive ROI; lacks explicit lane departure warning states (`CENTERED`, `DEPARTING_LEFT`, `DEPARTING_RIGHT`). | Add multi-stage edge thresholding, adaptive ROI, and 4-state lane departure estimation. |
| **Road Divider Detection** | *Missing* | System cannot differentiate medians, guardrails, concrete barriers, or curbs from generic background. | Build `src/perception/road_divider_detection.py` leveraging Cityscapes semantic masks (`wall`, `fence`) + spatial geometry. |
| **Intersection Detection** | *Missing* | System cannot detect branching roads, side junctions, or merge points. | Build `src/perception/intersection_detection.py` analyzing drivable mask contours, lateral expansions, and aspect ratios. |
| **Road Damage & Potholes** | *Missing* | System cannot detect potholes, cracks, or surface failures. | Build `src/perception/road_damage_detection.py` + RDD2022 dataset preparation and YOLO26 training pipeline. |
| **Roadside Detection** | *Missing* | Cannot distinguish objects in the driving lane from parked vehicles, utility poles, or sidewalk pedestrians. | Build `src/perception/roadside_detection.py` cross-referencing road mask and corridor boundaries. |
| **Navigation Corridor (`navigation_corridor.py`)** | Static geometric 3-lane corridor fallback. | Does not dynamically reshape based on road boundaries or dividers; only adapts to simple lane lines. | Build adaptive corridor fusing lane curves, road edges, and divider clearance zones. |
| **Risk Assessment (`risk_assessment.py`)** | Rule engine for vehicles and pedestrians based on corridor occupancy. | Does not account for potholes, road dividers, side road traffic, or roadside hazards. | Expand rule engine to evaluate road damage, divider proximity, and intersection cross-traffic. |
| **Visualization (`visualization.py`)** | HUD panel, corridor, bounding boxes, safety halo. | Missing overlays for dividers, intersections, potholes, road boundaries, and roadside hazards. | Add dedicated translucent overlays and toggles for each new perception layer. |

---

## 3. Model Assumption & Architectural Realities

1. **Pretrained COCO Classes:**  
   Standard `yolo26n.pt` and `yolo26s.pt` recognize 80 COCO classes. They **do not** recognize potholes, road cracks, concrete dividers, or road medians.
2. **Cityscapes Pretrained Checkpoint (`yolo26n-sem.pt`):**  
   Recognizes 19 classes:
   - `0: road`, `1: sidewalk`, `2: building`, `3: wall`, `4: fence`, `5: pole`, `6: traffic light`, `7: traffic sign`, `8: vegetation`, `9: terrain`, `10: sky`, `11: person`, `12: rider`, `13: car`, `14: truck`, `15: bus`, `16: train`, `17: motorcycle`, `18: bicycle`.  
   *Engineering Opportunity:* Classes `wall` (3) and `fence` (4) can be combined with spatial filtering and geometric aspect ratio to accurately detect concrete medians and metal guardrails! Class `pole` (5) provides direct roadside utility infrastructure.
3. **Road Damage Model:**  
   Must be supported via an independent, custom-trained model architecture using RDD2022 categories (`D00`: longitudinal crack, `D10`: transverse crack, `D20`: alligator crack, `D40`: pothole).

---

## 4. Implementation Action Plan

- [x] Phase 1: Codebase Audit (`docs/CODEBASE_AUDIT.md`)
- [ ] Phase 2: Advanced Road Surface & Boundary Detection (`src/perception/road_detection.py`)
- [ ] Phase 3: Enhanced Lane Detection & Lane Departure Warning (`src/perception/lane_detection.py`)
- [ ] Phase 4: Road Divider & Median Detection (`src/perception/road_divider_detection.py`)
- [ ] Phase 5: Side Road & Intersection Recognition (`src/perception/intersection_detection.py`)
- [ ] Phase 6: Road Damage & Pothole Detection (`src/perception/road_damage_detection.py`)
- [ ] Phase 7: RDD2022 Dataset Preparation & YOLO26 Training Scripts (`scripts/`, `configs/`)
- [ ] Phase 8: Roadside Obstacle Differentiation (`src/perception/roadside_detection.py`)
- [ ] Phase 9: Adaptive Multi-Source Navigation Corridor (`src/perception/navigation_corridor.py`)
- [ ] Phase 10: Multi-Hazard Collision & Road Safety Risk Engine (`src/perception/risk_assessment.py`)
- [ ] Phase 11: Multi-Layer Perception HUD Visualization (`src/visualization.py`)
- [ ] Phase 12: Main Pipeline Dispatch & Performance Tuning (`src/main.py`, `src/config.py`)
- [ ] Phase 13: Expanded Unit Testing (target 55+ tests) & Complete Documentation Suite
