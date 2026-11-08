# Road Lane Boundary Detection & Departure Analysis

## 1. Algorithm Overview

Lane detection identifies the vehicle's travel lane markings independently of deep learning bounding box detectors using a classical computer vision pipeline:

```
RGB Frame
   │
   ▼
Grayscale Conversion
   │
   ▼
Gaussian Blur (5x5 Kernel, σ = 0)
   │
   ▼
Canny Edge Detection (Thresholds: 50, 150)
   │
   ▼
Trapezoidal Region-of-Interest (ROI) Masking
   │
   ▼
Probabilistic Hough Line Transform (cv2.HoughLinesP)
   │
   ▼
Slope Partitioning (Left < 0, Right > 0)
   │
   ▼
Polynomial Curve Fitting (np.polyfit)
   │
   ▼
Temporal Moving-Average Smoothing (N=5 Frames)
   │
   ▼
Lane Center & Departure Offset Calculation
```

---

## 2. Mathematical Formulation

### Slope Partitioning
Lines extracted from `cv2.HoughLinesP` with coordinates $(x_1, y_1)$ and $(x_2, y_2)$ have slope:
$$m = \frac{y_2 - y_1}{x_2 - x_1}$$

In image coordinates (where $y$ increases downward):
- Left lane markings: $m < -0.40$ and $x < 0.52 \cdot W$
- Right lane markings: $m > +0.40$ and $x > 0.48 \cdot W$

### Polynomial Curve Fitting
For each lane candidate, a polynomial is fitted mapping vertical coordinate $y$ to horizontal position $x$:
$$x(y) = c_1 \cdot y + c_0 \quad (\text{or } c_2 \cdot y^2 + c_1 \cdot y + c_0)$$

### Lane Departure Estimation
Let $x_{\text{left}}(H)$ and $x_{\text{right}}(H)$ be the lane boundary positions at the bottom of the image ($y = H$):
$$x_{\text{center}} = \frac{x_{\text{left}}(H) + x_{\text{right}}(H)}{2}$$
$$\text{Offset } \Delta x = x_{\text{center}} - \frac{W}{2}$$

- If $|\Delta x| \le 45\text{ px} \implies$ **CENTERED**
- If $\Delta x > 45\text{ px} \implies$ **DEPARTING LEFT**
- If $\Delta x < -45\text{ px} \implies$ **DEPARTING RIGHT**

---

## 3. Failure Handling

When poor illumination, rain, or broken markings prevent lane boundary extraction:
- The detector attempts to reuse the last valid temporally smoothed polynomial with degraded confidence.
- If no lane history exists, `valid=False` is returned, and the system seamlessly falls back to the static geometric navigation corridor.
