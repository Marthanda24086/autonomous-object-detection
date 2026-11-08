# Monocular Depth Estimation

## 1. Principles of Monocular Depth

Monocular depth estimation predicts the relative distance of visual features from a single 2D camera view using pictorial depth cues (linear perspective, relative size, texture gradients, and atmospheric haze).

The system integrates `yolo26n-depth.pt`, which computes a dense single-channel depth tensor matching the image geometry.

---

## 2. Object-Level Depth Extraction

Rather than sampling a single noisy pixel (such as the bounding box center), the system implements a robust statistical extraction:
1. **Inner Core Sampling**: Samples only the inner $66\%$ core region of the target bounding box:
   $$x \in [x_1 + 0.17 \cdot w, \; x_2 - 0.17 \cdot w], \quad y \in [y_1 + 0.17 \cdot h, \; y_2 - 0.17 \cdot h]$$
   This discards edge bleeding and background road pixels.
2. **Median Filtering**: Computes $\text{median}(D_{\text{core}})$, offering robustness against outliers.
3. **Temporal Trend Analysis**: Tracks the rolling depth history over $T=6$ frames for each persistent track ID:
   - $\Delta D < -0.15 \implies$ **Approaching**
   - $\Delta D > +0.15 \implies$ **Receding**
   - Otherwise $\implies$ **Stable**

---

## 3. Technical Honesty & Limitations

> **Academic Rigor Statement**:  
> Monocular depth estimation outputs relative inverse depth or uncalibrated distance metrics. Without camera intrinsics ($f_x, f_y, c_x, c_y$) and extrinsic pitch/roll angle calibration relative to the ground plane, predicted values must be treated as **relative proximity metrics**, NOT certified millimeter measurements.
