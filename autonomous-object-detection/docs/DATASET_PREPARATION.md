# Road Damage Dataset Preparation Guide (RDD2022)

## 1. Overview
This guide provides complete instructions for downloading, structuring, converting, and validating the **Road Damage Dataset 2022 (RDD2022)** for fine-tuning YOLO26.

---

## 2. Dataset Sources & Licenses
RDD2022 is released under the **Crowdsensing Road Damage Detection Challenge** and contains road surface images from multiple countries (Japan, India, Czech Republic, Norway, United States, China).
- **Official Portal:** [RDD2022 Challenge Website](https://crddc2022.sekilab.global/)
- **License:** Open Access for academic and non-commercial research.

---

## 3. Directory Structure

```
datasets/rdd2022/
├── images/
│   ├── train/
│   │   ├── India_00001.jpg
│   │   └── ...
│   ├── val/
│   │   ├── India_00050.jpg
│   │   └── ...
│   └── test/
└── labels/
    ├── train/
    │   ├── India_00001.txt
    │   └── ...
    └── val/
        ├── India_00050.txt
        └── ...
```

---

## 4. Automated Format Conversion

Raw RDD2022 annotations are distributed in Pascal VOC XML format. Run the automated conversion script:

```powershell
.venv\Scripts\python.exe scripts/prepare_road_damage_dataset.py
```

The script converts bounding boxes to normalized YOLO format:
$$\text{Class ID} \quad X_{\text{center}} \quad Y_{\text{center}} \quad \text{Width} \quad \text{Height}$$

**Class Mappings:**
- `0`: `D00` (Longitudinal Crack)
- `1`: `D10` (Transverse Crack)
- `2`: `D20` (Alligator Crack)
- `3`: `D40` (Pothole)

---

## 5. Preventing Video Sequence Data Leakage
When splitting train and validation sets, images captured within the same driving video sequence are assigned as an atomic block to either train or validation, preventing near-identical consecutive frames from leaking across splits.
