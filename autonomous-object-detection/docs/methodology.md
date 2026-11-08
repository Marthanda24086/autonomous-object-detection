# System Methodology & Technical Rationale

**Title**: Deep Learning-Based Real-Time Object Detection for Autonomous Navigation Systems  
**Project Milestone**: Academic Prototype for Intermediate/Final Review  

---

## 1. Problem Definition & Scope

Autonomous navigation systems require robust, low-latency perception capabilities to detect obstacles, assess spatial relationships, and prevent collisions. While commercial autonomous vehicles rely on expensive multi-sensor arrays (LiDAR, Radar, Stereo Cameras), monocular vision systems provide a cost-effective, accessible platform for preliminary perception research.

This project implements a **demonstrable, real-time perception prototype** designed to run on standard hardware (e.g., student laptops). The system integrates single-shot object detection, heuristic spatial estimation, and explainable safety rules.

---

## 2. Deep Learning Object Detection (YOLO)

### Why YOLO (You Only Look Once)?
Traditional two-stage detectors (e.g., Faster R-CNN) achieve high accuracy but incur significant computational latency due to region proposal networks (RPNs). YOLO reformulates object detection as a single regression problem, directly predicting bounding boxes and class probabilities from full images in a single forward pass.

### Model Selection: YOLOv8 Nano (`yolov8n.pt`)
- **Parameter Count**: ~3.2 Million parameters.
- **Floating Point Operations (FLOPs)**: ~8.7 GFLOPs.
- **Target Latency**: 15–30 ms per frame on modern x86 CPUs.
- **Pre-trained Dataset**: COCO (Common Objects in Context), supporting 80 classes including pedestrians, vehicles, cyclists, and traffic signals.

---

## 3. Bounding-Box Relative Proximity Heuristic

### Mathematical Formulation
True 3D range estimation from a monocular 2D camera is mathematically under-constrained without camera intrinsic calibration or depth sensors. Therefore, this system uses a **relative proximity heuristic** derived from 2D bounding box geometry:

$$\text{Area Ratio } (A_{\text{ratio}}) = \frac{\text{Width}_{\text{bbox}} \times \text{Height}_{\text{bbox}}}{\text{Width}_{\text{frame}} \times \text{Height}_{\text{frame}}}$$

### Proximity Categorization Rules

$$\text{Proximity Level} = \begin{cases} 
\text{FAR} & \text{if } A_{\text{ratio}} \le 0.04 \\
\text{MEDIUM} & \text{if } 0.04 < A_{\text{ratio}} \le 0.15 \\
\text{NEAR} & \text{if } A_{\text{ratio}} > 0.15 
\end{cases}$$

### Technical Honesty Statement
> **Crucial Academic Distinction**:  
> The area ratio $A_{\text{ratio}}$ indicates *relative screen occupancy*, not physical distance in meters. Large objects (e.g., a bus) will reach the `NEAR` threshold at a greater physical distance than small objects (e.g., a pedestrian). This heuristic is suitable for preliminary prototype evaluation but does NOT replace calibrated metric depth sensors (LiDAR/Stereo) in real-world deployment.

---

## 4. Central Navigation Corridor & Risk Assessment Logic

### Navigation Corridor Model
The camera view is partitioned into three conceptual vertical zones:
1. **Left Lane** ($0.0 \le x / W < 0.30$)
2. **Primary Navigation Corridor** ($0.30 \le x / W \le 0.70$)
3. **Right Lane** ($0.70 < x / W \le 1.00$)

The central corridor represents the ego-vehicle's projected path corridor.

### Explainable Risk Matrix

| Object Proximity | In Navigation Corridor? | Assigned Risk Level | Vehicle Action Trigger |
| :--- | :--- | :--- | :--- |
| **NEAR** ($A_{\text{ratio}} > 0.15$) | **YES** | **STOP** | Emergency Hazard / Brake Signal |
| **NEAR** ($A_{\text{ratio}} > 0.15$) | NO (Side Lanes) | **CAUTION** | Warning / Prepare to Slow |
| **MEDIUM** ($0.04 < A_{\text{ratio}} \le 0.15$) | **YES** | **CAUTION** | Maintain Distance / Slow Down |
| **MEDIUM** ($0.04 < A_{\text{ratio}} \le 0.15$) | NO (Side Lanes) | **SAFE** | Clear Path |
| **FAR** ($A_{\text{ratio}} \le 0.04$) | YES or NO | **SAFE** | Nominal Cruise |

---

## 5. Object Tracking & Basic Motion Estimation

### Centroid Displacement Tracking
When object tracking is enabled (via ByteTrack / centroid history), each object is assigned a persistent track ID $k$. Bounding box centroids $(c_x^t, c_y^t)$ are recorded over a rolling window of $T=10$ frames.

$$dx = c_x^t - c_x^{t-\Delta t}, \quad dy = c_y^t - c_y^{t-\Delta t}$$

$$\text{Displacement } d = \sqrt{dx^2 + dy^2}$$

### Motion Direction Classification
- If $d < 6.0\text{ px}$: **Stationary**
- If $|dx| > |dy|$: **Moving Right** ($dx > 0$) or **Moving Left** ($dx < 0$)
- If $|dy| \ge |dx|$: **Moving Down** ($dy > 0$) or **Moving Up** ($dy < 0$)
- If $A_{\text{ratio}}^t / A_{\text{ratio}}^{t-\Delta t} > 1.25$: **Approaching**

---

## 6. System Trade-offs & Limitations Summary

1. **Monocular Perception Limitations**: Lack of absolute 3D depth metric bounds precision.
2. **2D Optical Tracking Sensitivity**: Severe occlusions or abrupt camera pan movements can cause track ID switching.
3. **Static Driving Corridor Assumption**: Current corridor geometry assumes straight driving on flat ground.
