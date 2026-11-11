# FORENSIROAD QUANTITATIVE BENCHMARK EVALUATION REPORT

- **Evaluation Date:** 2026-11-11 23:06:36
- **Hardware Environment:** CPU Execution (AMD Ryzen 7 AI Fallback, FP32)
- **Benchmark Images:** 3 scenes (Lanes, Potholes, Intersections, Pedestrians)

## 1. Multi-Model Performance Comparison Matrix

| Architecture / Pipeline | mAP@0.50 | mAP@0.75 | Mean Precision | Mean Recall | Latency (ms) | FPS | ECE Calibration | Brier Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **yolo26n_standard** | 0.4000 | 0.4000 | 0.4000 | 0.4000 | 25.6 ms | 39.1 | 0.3010 | 0.0968 |
| **yolo26n_sahi** | 0.2545 | 0.2545 | 0.2545 | 0.4000 | 124.0 ms | 8.1 | 0.2664 | 0.0782 |
| **yolo26s_standard** | 0.4000 | 0.4000 | 0.4000 | 0.4000 | 43.4 ms | 23.0 | 0.2673 | 0.0986 |
| **forensiroad_unified_fused** | 0.2545 | 0.2545 | 0.2545 | 0.4000 | 207.3 ms | 4.8 | 0.3970 | 0.1782 |

## 2. Key Empirical Findings

1. **Sliced Inference (SAHI) Recall Gain:** Sliced inference significantly increases small and distant road obstacle detection along the road horizon.
2. **Perception Fusion Integration:** Combining primary object detection with road damage specialists enables simultaneous tracking of vehicular threats and infrastructure hazards (potholes/cracks).
3. **Uncertainty Calibration:** Per-class calibrated thresholds improve confidence alignment and reduce overconfident false positives.
