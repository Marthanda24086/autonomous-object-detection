# Datasets Documentation

## 1. Overview of Integrated Datasets

The system leverages three primary benchmark datasets across different visual perception tasks:
1. **MS COCO (Microsoft Common Objects in Context):** Pretrained weights for general 2D object detection and instance segmentation.
2. **Cityscapes Dataset:** Pretrained weights for urban road semantic segmentation.
3. **RDD2022 (Road Damage Dataset 2022):** Fine-tuning dataset for pothole and pavement distress recognition.

---

## 2. MS COCO (Common Objects in Context)

### 2.1 Description & Source
- **Source:** Lin et al., "Microsoft COCO: Common Objects in Context", ECCV 2014.
- **Role in Project:** Primary 2D object detection (`yolo26n.pt`, `yolo26s.pt`) and instance segmentation (`yolo26n-seg.pt`).
- **Input Resolution:** $640 \times 640$ pixels.

### 2.2 Class Mapping and Road Obstacle Subset
While COCO contains 80 classes, the system filters and maps the most safety-critical road participant classes:

| Class ID | COCO Class | System Hazard Category | Priority Tier |
|:---:|:---|:---|:---:|
| 0 | `person` | Vulnerable Road User (VRU) | Immediate / Critical |
| 1 | `bicycle` | Vulnerable Road User (VRU) | Immediate / Critical |
| 2 | `car` | Standard Motor Vehicle | High |
| 3 | `motorcycle` | Vulnerable Motorized Vehicle | High |
| 5 | `bus` | Heavy Vehicle | High |
| 7 | `truck` | Heavy Commercial Vehicle | High |
| 9 | `traffic light` | Traffic Control Signal | Critical Override |
| 11 | `stop sign` | Regulatory Traffic Sign | High |
| 15–23 | `animal` subset (dog, horse, cow) | Obstacle / Living Entity | High |

*Note on Cyclist Derivation:* The system heuristically derives a synthetic `cyclist` class when a `person` bounding box exhibits vertical co-location and $\ge 30\%$ bounding box intersection with a `bicycle` or `motorcycle`.

---

## 3. Cityscapes Dataset

### 3.1 Description & Source
- **Source:** Cordts et al., "The Cityscapes Dataset for Semantic Urban Scene Understanding", CVPR 2016.
- **Role in Project:** Semantic segmentation backbone (`yolo26n-sem.pt`).
- **Input Resolution:** Downscaled to $640 \times 640$ for real-time inference.

### 3.2 19-Class Semantic Ontology
The model segments urban environments into 19 canonical classes:

| ID | Class Label | Category | Role in Perception Pipeline |
|:---:|:---|:---|:---|
| 0 | `road` | Ground | Drivable surface mask; polynomial road boundary fitting |
| 1 | `sidewalk` | Ground | Pedestrian zone boundary; curb detection |
| 2 | `building` | Construction | Static urban boundary |
| 3 | `wall` | Construction | Roadside barrier / obstacle |
| 4 | `fence` | Construction | Guardrail / perimeter enclosure |
| 5 | `pole` | Object | Roadside obstacle classification |
| 6 | `traffic light` | Object | Signal state verification |
| 7 | `traffic sign` | Object | Roadway signage localization |
| 8 | `vegetation` | Nature | Non-drivable perimeter |
| 9 | `terrain` | Nature | Unpaved shoulder / ditch |
| 10 | `sky` | Sky | Horizon estimation |
| 11 | `person` | Human | Pixel-level VRU mask |
| 12 | `rider` | Human | Motorcyclist / cyclist mask |
| 13 | `car` | Vehicle | Vehicle mask |
| 14 | `truck` | Vehicle | Commercial vehicle mask |
| 15 | `bus` | Vehicle | Public transit mask |
| 16 | `train` | Vehicle | Rail transit mask |
| 17 | `motorcycle` | Vehicle | Two-wheeler mask |
| 18 | `bicycle` | Vehicle | Bicycle mask |

---

## 4. RDD2022 (Road Damage Dataset 2022)

### 4.1 Description & Source
- **Source:** Arya et al., "Crowdsensing-based Road Damage Detection: Challenge and Datasets (RDD2022)", IEEE Big Data 2022.
- **Role in Project:** Dedicated training and fine-tuning dataset for structural pavement defect identification.
- **Total Images:** 47,000+ dashcam images spanning multiple countries (India, Japan, Czech Republic, China, USA).

### 4.2 Class Hierarchy and Definitions

| Code | Damage Category | Description & Visual Characteristics | Severity in Corridor |
|:---:|:---|:---|:---:|
| `D00` | Longitudinal Crack | Linear cracks running parallel to vehicle heading; often between wheel paths | Medium / Caution |
| `D10` | Transverse Crack | Cracks perpendicular to vehicle direction caused by temperature contraction | Medium / Caution |
| `D20` | Alligator Crack | Interconnected pattern of polygonal cracks resembling crocodile skin | High / Caution |
| `D40` | Pothole | Bowl-shaped depression or structural cavity in asphalt surface | Critical / STOP |

### 4.3 Dataset Preparation Pipeline (`scripts/prepare_road_damage_dataset.py`)
To prepare the dataset for YOLO training:
1. Ingests RDD2022 Pascal VOC XML annotations.
2. Normalizes bounding box coordinates:
   $$x_c = \frac{x_{\min} + x_{\max}}{2 \cdot W}, \quad y_c = \frac{y_{\min} + y_{\max}}{2 \cdot H}$$
   $$w = \frac{x_{\max} - x_{\min}}{W}, \quad h = \frac{y_{\max} - y_{\min}}{H}$$
3. Splits data into 80% training and 20% validation sets.
4. Generates `configs/road_damage.yaml`:
```yaml
path: data/rdd2022
train: images/train
val: images/val
names:
  0: D00_Longitudinal_Crack
  1: D10_Transverse_Crack
  2: D20_Alligator_Crack
  3: D40_Pothole
```

### 4.4 Training Script (`scripts/train_road_damage.py`)
Fine-tuning execution using the YOLO API:
```powershell
python scripts/train_road_damage.py --epochs 50 --batch 16 --data configs/road_damage.yaml --model models/yolo26n.pt
```

---

## 5. Local Sample Test Data (`data/`)

The repository includes curated sample assets for immediate out-of-the-box evaluation without multi-gigabyte downloads:
- `data/images/test.jpg`: Complex urban roadway scene featuring active traffic signals, road pavement, and roadside obstacles.
- `data/videos/sample.mp4`: Driving sequence demonstrating multi-object tracking, traffic light state transitions, and real-time dashboard telemetry.
- `data/videos/sample3.mp4`: Roadway traversal showing lane keeping and vehicle proximity estimation.
