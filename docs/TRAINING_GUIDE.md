# ForensiRoad: Road Damage Training & Fine-Tuning Guide

This guide details the procedure for training, fine-tuning, and exporting dedicated YOLO26 models for road damage perception (RDD2022 standards: Longitudinal Cracks, Transverse Cracks, Alligator Cracks, and Potholes).

---

## 1. Dataset Architecture & Ontology (RDD2022)

The Crowdsensing-based Road Damage Detection Challenge (RDD2022) establishes 4 canonical road surface distress categories:

| RDD Code | Canonical Name | Class ID | Damage Description | Safety Implication |
| :--- | :--- | :---: | :--- | :--- |
| **D00** | `longitudinal_crack` | 0 | Linear crack parallel to traffic flow | Vehicle trajectory instability in wet conditions |
| **D10** | `transverse_crack` | 1 | Linear crack perpendicular to traffic flow | Bump impact, ride harshness, pavement fatigue |
| **D20** | `alligator_crack` | 2 | Interconnected polygonal fatigue cracking | Imminent pavement breakup and pothole formation |
| **D40** | `pothole` | 3 | Bowl-shaped depression/cavity in asphalt | Severe structural rim/tire damage, loss of control |

---

## 2. Dataset Preparation Pipeline

### 2.1 Automated Format Conversion
Run the dataset preparation script to convert raw Pascal VOC XML annotations into normalized YOLO coordinate labels (`class_id x_center y_center width height`):

```powershell
.\.venv\Scripts\python.exe scripts/prepare_road_damage_dataset.py
```

If raw RDD2022 image directories are not present, the script automatically constructs a verified synthetic validation set under `datasets/rdd2022/`:
- `datasets/rdd2022/images/train/`
- `datasets/rdd2022/images/val/`
- `datasets/rdd2022/labels/train/`
- `datasets/rdd2022/labels/val/`

### 2.2 Dataset Configuration (`configs/road_damage.yaml`)
```yaml
path: datasets/rdd2022
train: images/train
val: images/val
test: images/test

names:
  0: D00
  1: D10
  2: D20
  3: D40
```

---

## 3. Fine-Tuning Execution

### 3.1 Training Command
To train with pre-trained `yolo26n.pt` backbone weights:

```powershell
.\.venv\Scripts\python.exe scripts/train_road_damage.py --data configs/road_damage.yaml --base models/yolo26n.pt --epochs 50 --batch 16 --imgsz 640
```

### 3.2 Hyperparameter Configuration
- **Backbone:** YOLO26n initialized with COCO pre-trained weights.
- **Image Resolution:** $640\times 640$ pixels.
- **Optimizer:** AdamW with cosine learning rate scheduling ($lr_0 = 0.00125, \text{momentum}=0.9$).
- **Data Augmentations:** Mosaic augmentation ($p=1.0$), horizontal flips ($p=0.5$), HSV jittering.

### 3.3 Checkpoint Export
Upon completion of training, the pipeline automatically strips optimizer states and copies `best.pt` to:
`models/road_damage_yolo26n.pt`

---

## 4. Operational Verification

To test the newly fine-tuned checkpoint in the full autonomous perception pipeline:

```powershell
.\.venv\Scripts\python.exe src/main.py --source data/images/pothole_hazard.jpg --enable-damage --enable-fusion --headless
```
