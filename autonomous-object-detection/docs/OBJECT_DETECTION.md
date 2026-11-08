# Road Object Detection & Classification

## 1. Scope & Road Categories

The object detection subsystem operates on COCO pre-trained weights (`yolo26n.pt` / `yolo26s.pt`), explicitly parsing autonomous-driving relevant categories:

### 1. Motor Vehicles
- `car` (Class 2)
- `motorcycle` (Class 3)
- `bus` (Class 5)
- `truck` (Class 7)
- `train` (Class 6)

### 2. Vulnerable Road Users (VRUs)
- `person` (Class 0)
- `bicycle` (Class 1)
- `cyclist` (Derived dynamically when a detected `person` overlaps a `bicycle` bounding box with $> 25\%$ intersection area).

### 3. Traffic Infrastructure
- `traffic light` (Class 9)
- `stop sign` (Class 11)

### 4. Road Obstacles & Animals
- `dog` (Class 16), `cat` (Class 15), `horse` (Class 17), `fire hydrant` (Class 10).

---

## 2. Technical Honesty on COCO-Trained Detectors

> **Academic Honesty Notice**:  
> The standard COCO 80 dataset contains traffic lights and stop signs, but does NOT contain specific annotations for potholes, construction cones, speed breakers, or foreign road debris.  
> The prototype honestly reports only classes supported by the trained weights. Detecting potholes and construction barriers in future milestones requires custom fine-tuning on specialized datasets (e.g., BDD100K or RDD2020).

---

## 3. Structured Perception Records

Every detection record returned by `YOLO26Detector` contains:
```python
{
    "object_id": 1,
    "class_id": 2,
    "class_name": "car",
    "confidence": 0.89,
    "bbox": [210.0, 320.0, 450.0, 480.0],
    "bbox_area": 38400.0,
    "center": (330.0, 400.0),
    "horizontal_position": "center",
    "vertical_position": "medium",
    "track_id": 4,
    "proximity": "MEDIUM",
    "risk": "CAUTION",
    "motion": "moving right",
    "depth_m": 2.4
}
```
