# Road Damage Detection & RDD2022 Training Workflow
**Project:** Advanced Deep Learning-Based Autonomous Road Perception and Hazard Detection System [YOLO26]  
**Component:** `src/perception/road_damage_detection.py`  

---

## 1. Road Damage Classification Standards (RDD2022)

Road damage detection in this system adheres to the international **Road Damage Dataset 2022 (RDD2022)** taxonomy:

| Class Code | Category | Visual Characteristics | Severity & Driving Risk |
| :--- | :--- | :--- | :--- |
| **`D00`** | Longitudinal Cracks | Linear fissures parallel to vehicle direction of travel. | Low to Moderate (Monitored). |
| **`D10`** | Transverse Cracks | Lateral fissures perpendicular to lane boundaries. | Moderate (Vibration hazard). |
| **`D20`** | Alligator Cracks | Interconnected fatigue mesh cracking. | High (Structural road failure). |
| **`D40`** | Pothole | Deep surface cavities, missing asphalt, exposed aggregate. | **CRITICAL** (Wheel/tire damage, vehicle instability). |

---

## 2. Two-Tier Detection Architecture

To ensure high accuracy while maintaining robust operation without requiring immediate GPU training, the system uses a dual-engine architecture:

```
                          [ Input Video Frame ]
                                    |
                    +---------------+---------------+
                    |                               |
    [ Checkpoint Available? ]                       |
          /           \                             |
       (Yes)          (No)                          |
        /               \                           |
  [ YOLO26 Inference ]  [ CV Fallback Engine ]      |
   (Dedicated Deep       - CLAHE Local Contrast     |
    RDD2022 Model)       - Adaptive Cavity Mask     |
                         - Morphological Filtering  |
                         - Gradient Edge Ratio      |
                    \   /                           |
                     v v                            |
          [ Raw Damage Candidates ]                 |
                    |                               |
                    v                               |
    [ Temporal Persistence Filter ]                 |
       (Requires >= 2 consecutive frames)           |
       (Eliminates transient tree/shadow artifacts) |
                    |                               |
                    v                               |
    [ Corridor Spatial Association ]                |
       - IN_PATH (Inside vehicle trajectory)        |
       - NEAR_PATH (Within 1.5m corridor margin)    |
       - OFF_PATH (Roadside shoulder)               |
                    |                               |
                    v                               |
     [ Risk Arbiter Safety Signal ]                 |
```

---

## 3. YOLO26 Custom Fine-Tuning Workflow

When training a dedicated deep learning model on RDD2022, follow this standardized procedure:

### 3.1 Dataset Formatting (`data/rdd2022/data.yaml`)
Organize the dataset in standard Ultralytics format:

```yaml
path: ../data/rdd2022
train: images/train
val: images/val
test: images/test

names:
  0: Longitudinal_Crack_D00
  1: Transverse_Crack_D10
  2: Alligator_Crack_D20
  3: Pothole_D40
```

### 3.2 Training Command (NVIDIA RTX 5060 Optimization)
Execute the fine-tuning script using mixed-precision FP16:

```bash
python -m ultralytics train \
  model=models/yolo26n.pt \
  data=data/rdd2022/data.yaml \
  epochs=100 \
  imgsz=640 \
  batch=16 \
  device=0 \
  half=True \
  workers=8 \
  project=runs/rdd2022 \
  name=road_damage_yolo26n
```

### 3.3 Model Deployment
Copy the resulting weights to the project root:
```bash
copy runs\rdd2022\road_damage_yolo26n\weights\best.pt D:\ML_CBP\road_damage_yolo26n.pt
```
When `road_damage_yolo26n.pt` is present, `RoadDamageDetector` automatically loads it; if absent, it seamlessly defaults to the computer-vision gradient engine.

---

## 4. Computer Vision Cavity Detection Engine

When operating on CPU or before model training, the fallback engine identifies potholes via photometric and geometric principles:

1. **CLAHE Local Contrast Enhancement:**
   Normalizes non-uniform roadway lighting and tree shadows using Contrast Limited Adaptive Histogram Equalization with a $3 \times 3$ tile grid.
2. **Dark Cavity Extraction:**
   Applies adaptive Gaussian thresholding with inverted polarity to extract depressed road areas that appear darker than surrounding asphalt.
3. **Morphological Filtering:**
   Performs morphological opening (kernel $5 \times 5$) followed by closing to bridge fragmented asphalt fissures.
4. **Gradient Aspect Ratio & Solitary Check:**
   Validates candidate contours based on area ($>250 \text{ px}$), circularity/solidity ($>0.3$), and Sobel texture variance to distinguish real pavement loss from painted markings or oil stains.

---

## 5. Temporal Filtering & Corridor Spatial Association

- **Persistence Filter (`TemporalDamageTracker`):** Tracks candidate centers across frames. Candidate defects must be spatially aligned ($\text{IoU} \ge 0.3$) for at least **2 consecutive frames** before triggering an alert.
- **Corridor Safety Logic:**
  - **`IN_PATH` + `D40` (Pothole):** Triggers `STOP` or `SLOW` safety response with high alert level.
  - **`NEAR_PATH` + `D40`:** Triggers advisory hazard alert on HUD.
  - **`OFF_PATH`:** Logged for municipal road maintenance telemetry but excluded from vehicle emergency braking.
