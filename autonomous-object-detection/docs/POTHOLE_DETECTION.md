# Pothole and Road Damage Detection (RDD2022)

## 1. Overview
The **Road Damage Detection** module (`src/perception/road_damage_detection.py`) detects surface defects and structural pavement damage. It conforms to the international Road Damage Detection Challenge (RDD2022) categorization standards.

---

## 2. Damage Categories

| Category Code | Description | Visual Characteristics | Safety Severity |
| :--- | :--- | :--- | :--- |
| **D40** | **Pothole** | Localized structural cavity or depression in asphalt with dark interior and steep rim. | **CRITICAL (STOP / CAUTION)** |
| **D00** | **Longitudinal Crack** | Linear crack running parallel to the direction of travel (aspect ratio $< 0.40$). | **LOW (CAUTION)** |
| **D10** | **Transverse Crack** | Linear crack running across the lane perpendicular to travel (aspect ratio $> 2.50$). | **LOW (CAUTION)** |
| **D20** | **Alligator Crack** | Interconnected mesh or spiderweb fatigue cracking across the pavement surface. | **MEDIUM (CAUTION)** |
| **BROKEN** | **Broken Pavement** | Fragmented asphalt with missing aggregate sections. | **MEDIUM (CAUTION)** |

---

## 3. Dual Detection Engine Architecture

```mermaid
flowchart TD
    Frame[Input Road Frame] --> ModelCheck{Is Custom YOLO26 Road Damage Model Available?}
    ModelCheck -->|Yes| YOLOInference[YOLO26 Prediction road_damage_yolo26n.pt]
    ModelCheck -->|No| CVFallback[Adaptive Cavity & Gradient Analysis Pipeline]
    
    CVFallback --> DarkThresh[Adaptive Thresholding for Localized Surface Cavities]
    DarkThresh --> ShapeFilter[Aspect Ratio & Area Filter 0.4 <= AR <= 2.5 for Potholes]
    ShapeFilter --> CVOutput[Damage Candidates with Calibrated Confidence]
    
    YOLOInference --> StandardFormat[Standardized Damage Record]
    CVOutput --> StandardFormat
    StandardFormat --> CorridorCheck[Corridor Overlap & Proximity Evaluation]
```

---

## 4. Technical Honesty Statement

Pretrained standard COCO checkpoints (like `yolo26n.pt` and `yolo26s.pt`) **do not** recognize potholes or asphalt cracks. When a custom-trained checkpoint (`road_damage_yolo26n.pt`) is absent, the system uses an adaptive dark-cavity and gradient analysis engine. Every detection record explicitly provides an `is_deep_learning: bool` flag to ensure scientific honesty during evaluation.
