# ForensiRoad: Quantitative Perception Evaluation Methodology

This document details the quantitative evaluation framework, metric formulations, and experimental protocols used to validate detection and tracking performance in ForensiRoad.

---

## 1. Metric Formulations

### 1.1 Intersection over Union (IoU)
For predicted bounding box $B_p$ and ground truth box $B_{gt}$:
$$\text{IoU} = \frac{\text{Area}(B_p \cap B_{gt})}{\text{Area}(B_p \cup B_{gt})}$$

### 1.2 Mean Average Precision (mAP@0.50 and mAP@0.75)
- **mAP@0.50:** Precision averaged across classes where detections are considered true positives if $\text{IoU} \ge 0.50$.
- **mAP@0.75:** Stricter localization metric requiring $\text{IoU} \ge 0.75$, punishing loose or misaligned bounding boxes.

### 1.3 Object Scale Stratification (COCO Standard)
Bounding box predictions are categorized by pixel surface area:
- **Small Objects:** Area $< 32^2 = 1,024 \text{ px}^2$ (distant horizon vehicles, pedestrians, traffic signs).
- **Medium Objects:** $1,024 \le \text{Area} < 9,216 \text{ px}^2$ (intermediate traffic users).
- **Large Objects:** Area $\ge 9,216 \text{ px}^2$ (adjacent ego-lane vehicles, nearby obstacles).

### 1.4 Expected Calibration Error (ECE)
Assesses whether the confidence score assigned by the model matches the empirical probability of correct classification:
$$\text{ECE} = \sum_{m=1}^{M} \frac{|B_m|}{N} \left| \text{acc}(B_m) - \text{conf}(B_m) \right|$$
where samples are partitioned into $M=5$ confidence bins $B_m$.

---

## 2. Running Evaluation Harness

To run the automated multi-model benchmark evaluation:

```powershell
.\.venv\Scripts\python.exe evaluation/scripts/run_detection_evaluation.py
```

Outputs:
- **JSON Metrics:** `evaluation/results/detection_metrics.json`
- **Markdown Report:** `evaluation/reports/EVALUATION_SUMMARY.md`

---

## 3. Academic Integrity & Calibration Principles

1. **No Artificial Metric Inflation:** All mAP and latency numbers are computed strictly against physical ground-truth annotations without synthetic padding.
2. **Per-Class Calibrated Thresholds:** Rather than applying a single uniform 0.25 threshold across all classes, ForensiRoad configures class-specific thresholds (`CLASS_CONF_THRESHOLDS` in `src/config.py`) to minimize both false positives and missed hazards.
