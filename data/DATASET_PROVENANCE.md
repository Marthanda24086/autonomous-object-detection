# ForensiRoad Dataset Provenance & Governance Registry

## 1. Overview and Legal Compliance
ForensiRoad adheres to academic research ethics, reproducibility standards, and data governance policies. This registry tracks provenance, licenses, download channels, and usage restrictions for all evaluated datasets.

---

## 2. Dataset Registry Summary

| Dataset ID | Full Title | Primary Task in ForensiRoad | License | Total Scale | Official Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`bdd100k`** | BDD100K Diverse Driving Dataset | General 2D Object Detection, Adverse Weather, Lane Markings, Drivable Corridor | BSD 3-Clause | 100,000 images | [bdd100k.com](https://www.bdd100k.com/) |
| **`rdd2022`** | Global Road Damage Detection Challenge | 4-Class Road Distress (D00, D10, D20, D40 Pothole) | CC BY-SA 4.0 | 47,420 images across 6 countries | [crddc2022.sekilab.global](https://crddc2022.sekilab.global/) |
| **`cityscapes`**| Cityscapes Urban Scene Understanding | 19-Class Semantic Segmentation (Road, Sidewalk, Barrier) | Academic License | 5,000 fine annotated frames | [cityscapes-dataset.com](https://www.cityscapes-dataset.com/) |
| **`acdc`** | Adverse Conditions Dataset with Correspondences | Night, Rain, Fog, Snow robustness evaluation & uncertainty | Academic License | 4,006 fine annotated frames | [acdc.vision.ee.ethz.ch](https://acdc.vision.ee.ethz.ch/) |
| **`coco`** | Microsoft COCO | Pretrained 80-Class Detection/Segmentation Backbone | CC BY 4.0 | 123,287 images | [cocodataset.org](https://cocodataset.org/) |
| **`custom_dashcam`**| ForensiRoad Local Dashcam Benchmarks | Real-world continuous driving verification (`sample.mp4`, `sample1.mp4`, `sample2.mp4`, `sample3.mp4`) | User Owned / Project Data | 4 HD/4K videos (4,200+ frames) | Local project repo |

---

## 3. Class Taxonomy & Ontology Harmonization

Different datasets utilize conflicting label schemas and numerical IDs. ForensiRoad integrates a centralized ontology resolver in [`src/perception/class_ontology.py`](file:///d:/ML_CBP/src/perception/class_ontology.py):

```mermaid
flowchart LR
    COCO[COCO 80 classes] --> Resolver[Canonical Ontology Resolver]
    BDD[BDD100K 10 classes] --> Resolver
    RDD[RDD2022 4 classes] --> Resolver
    Cityscapes[Cityscapes 19 classes] --> Resolver
    Resolver --> ForensiRoad[ForensiRoad Unified Perception Engine]
```

### Core Categories Supported:
1. **Road Users**: Car, SUV, Van, Truck, Bus, Motorcycle, Bicycle, Pedestrian, Rider, Animals.
2. **Traffic Infrastructure**: Traffic Lights, Traffic Signs, Stop Signs, Speed Restrictions, Guardrails, Central Medians, Cones.
3. **Road Distress & Hazards**: Potholes (`D40`), Longitudinal Cracks (`D00`), Transverse Cracks (`D10`), Alligator Cracking (`D20`), Debris.
4. **Road Geometry & Drivable Space**: Drivable Road, Sidewalk, Lane Markings, Crosswalks.

---

## 4. Redistribution and Privacy Restrictions
- **No Third-Party Dataset Uploads**: Complete raw datasets must never be committed to Git. Only download scripts, manifest generators, and preprocessing pipelines are tracked in version control.
- **Privacy Protection**: Forward-facing vehicle cameras can capture faces and vehicle license plates. Production fine-tuning pipelines require face and plate blurring prior to dataset redistribution.
- **Test Integrity**: Held-out test sets are never utilized for hyperparameter tuning or confidence threshold selection.
