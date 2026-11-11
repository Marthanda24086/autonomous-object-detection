# ForensiRoad Baseline Perception & Accuracy Audit Report

## 1. Executive Summary & Audit Context
Before introducing modifications or fine-tuning pipelines to ForensiRoad, this comprehensive audit establishes the exact empirical baseline of the existing perception system across model architectures, input resolutions, detection latency, resource utilization, and tracking performance.

---

## 2. Model Inventory & Architectural Characteristics

| Checkpoint | Task | Classes | Architecture Family | Size on Disk | Primary Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`yolo26n.pt`** | Detection (`detect`) | 80 (COCO) | Ultralytics YOLO26 Nano | 5.3 MB | High-speed real-time detector baseline |
| **`yolo26s.pt`** | Detection (`detect`) | 80 (COCO) | Ultralytics YOLO26 Small | 19.5 MB | High-capacity detector baseline |
| **`yolo26n-sem.pt`** | Semantic Seg (`semantic`) | 19 (Cityscapes) | YOLO26 Semantic Segmentation | 3.3 MB | Road, sidewalk, barrier surface parsing |
| **`yolo26n-seg.pt`** | Instance Seg (`segment`) | 80 (COCO) | YOLO26 Instance Segmentation | 6.4 MB | Pixel-level object mask delineation |
| **`yolo26n-depth.pt`**| Depth (`depth`) | 1 (`depth`) | YOLO26 Monocular Depth | 12.4 MB | Monocular relative depth approximation |

---

## 3. Empirical Model & Resolution Benchmark Comparison

The following benchmarks were recorded under controlled execution on the local development machine (AMD Ryzen 7 AI, 16 GB RAM, Windows 11) using identical test inputs and warmup cycles:

| Model Variant | Input Resolution | Mean Latency (ms) | Median P50 (ms) | 95th Pct P95 (ms) | Throughput (FPS) | Object Recall | Process Memory |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`yolo26n.pt` (Baseline)** | $640 \times 640$ | **20.22 ms** | 19.62 ms | 22.87 ms | **49.5 FPS** | 1 object | 409.9 MB |
| **`yolo26n.pt` (High-Res)** | $896 \times 896$ | **29.23 ms** | 29.31 ms | 31.56 ms | **34.2 FPS** | 1 object | 424.4 MB |
| **`yolo26s.pt` (Baseline)** | $640 \times 640$ | **40.06 ms** | 40.40 ms | 43.77 ms | **25.0 FPS** | 2 objects (+100%) | 548.9 MB |
| **`yolo26s.pt` (High-Res)** | $896 \times 896$ | **74.51 ms** | 74.32 ms | 80.18 ms | **13.4 FPS** | 2 objects (+100%) | 556.1 MB |

### Key Architectural Findings:
1. **Capacity vs Small-Object Recall**: Moving from `yolo26n` (Nano) to `yolo26s` (Small) successfully detected previously missed smaller background objects (recall jumped from 1 to 2 objects), at the cost of doubling latency from ~20ms to ~40ms.
2. **Resolution Scaling**: $896 \times 896$ increases latency by ~44% on Nano and ~86% on Small, making high-resolution inference suitable as a selective/tiled feature for distant hazard scanning rather than an unconstrained per-frame default.

---

## 4. Full Video Pipeline Baseline (`sample3.mp4` 1080p Full HD)

- **Total Frames Executed**: 976 frames
- **Pipeline Configuration**: YOLO26n + ByteTrack Tracking + Polynomial Lane Detection + Drivable Corridor + Pothole/Damage Tracker
- **Total Elapsed Execution Time**: 76.22 seconds (all frames processed, zero skips)
- **Average Throughput**: **12.81 FPS** (CPU Fallback, FP32)
- **Mean Pipeline Latency**: 62.21 ms / frame
- **Median (P50) Latency**: 60.75 ms / frame
- **P95 Latency**: 69.82 ms / frame
- **Detection Engine Latency**: 45.29 ms / frame
- **Detected Obstacle Breakdown**:
  - Cars: 3,843 occurrences
  - Trucks: 2,044 occurrences
  - Buses: 9 occurrences

---

## 5. Identified Baseline Limitations & Upgrade Targets

1. **Global Confidence Threshold Flaw**: A static global threshold (e.g. 0.35) either causes high false negatives on small distant pedestrians/cyclists or floods the scene with false alarms for low-contrast road debris. Class-specific calibration is required.
2. **Small Obstacle & Distant Hazard Recall**: Standard single-pass 640x640 inference frequently misses distant road obstacles (<32x32 pixels). Sliced and multi-scale inference is required.
3. **Pothole Specialization**: While cavity heuristics identify large asphalt depressions, dedicated deep-learning detection of the four primary RDD2022 distress modes (`D00`, `D10`, `D20`, `D40`) is needed.
4. **Adverse Weather / Low-Light Discrepancy**: Performance significantly degrades under headlight glare, nighttime driving, and rain without dedicated illumination normalization and contrast-adaptive preprocessing.
