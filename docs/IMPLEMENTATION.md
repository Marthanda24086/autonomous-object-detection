# Implementation Details Documentation

## 1. Introduction and Core Software Stack

The system is implemented in Python 3.14 using standard scientific and computer vision libraries:
- **PyTorch (v2.14.1):** Tensor compute foundation and GPU execution runtime.
- **Ultralytics (v8.4.174):** Deep learning framework hosting YOLO26 architectures.
- **OpenCV (v5.0.0):** Image matrix transformations, contour extraction, polynomial curve fitting, and GUI overlays.
- **NumPy (v2.5.3):** Fast vectorized array operations and geometric matrix manipulations.

The source code is organized into modular subsystems under `src/`, with shared constants in `src/config.py`.

---

## 2. Key Subsystem Implementations

### 2.1 Universal Input Handling (`src/input_handler.py`)
To ensure compatibility across live sensors and recorded footage, the `InputHandler` inspects the input string and classifies it into an enumerated `SourceKind`:
```python
class SourceKind(Enum):
    WEBCAM = "webcam"
    IMAGE_FILE = "image_file"
    IMAGE_DIR = "image_dir"
    VIDEO_FILE = "video_file"
    STREAM = "stream"
```
For directories, images are sorted lexicographically. For video and network streams, OpenCV `VideoCapture` is initialized with buffer size configuration (`cv2.CAP_PROP_BUFFERSIZE = 1`) to eliminate streaming latency.

### 2.2 Model Manager and Hardware Routing (`src/models_manager.py`)
The `ModelManager` class provides thread-safe singleton caching of YOLO26 checkpoints. Device selection is performed automatically:
```python
def detect_device() -> Tuple[str, bool, str]:
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        return "cuda:0", True, f"NVIDIA GPU Acceleration: {gpu_name} (CUDA Enabled, FP16)"
    return "cpu", False, "CPU Execution (Fallback, FP32)"
```
Models are loaded lazily upon first request and retained in an internal dictionary to prevent redundant disk I/O.

### 2.3 Aspect-Ratio-Preserving Letterboxing (`src/video_pipeline.py`)
Directly stretching non-square camera frames into the $640 \times 640$ neural network input distorts vehicle aspect ratios and damages boundary detection. The system implements bilateral letterboxing:
1. Calculates uniform scaling factor $r = \min\left(\frac{W_{\text{net}}}{W_{\text{orig}}}, \frac{H_{\text{net}}}{H_{\text{orig}}}\right)$.
2. Resizes the image to $(r W_{\text{orig}}, r H_{\text{orig}})$.
3. Computes symmetric padding offsets:
   $$dw = \frac{W_{\text{net}} - r W_{\text{orig}}}{2}, \quad dh = \frac{H_{\text{net}} - r H_{\text{orig}}}{2}$$
4. Pads boundary margins with neutral gray pixels $(114, 114, 114)$.
5. Applies inverse coordinate restoration to detection boxes:
   $$x_{\text{orig}} = \frac{x_{\text{net}} - dw}{r}, \quad y_{\text{orig}} = \frac{y_{\text{net}} - dh}{r}$$

### 2.4 Road Surface and Boundary Fitting (`src/perception/road_detection.py`)
From the Cityscapes semantic segmentation mask, the binary road mask is isolated. The lower trapezoidal ROI is extracted, and the outer edges of the drivable road mask are isolated column-by-column:
- For each vertical scanline $y \in [y_{\text{horizon}}, H]$, the leftmost pixel $x_L(y)$ and rightmost pixel $x_R(y)$ are recorded.
- Second-order polynomials are fitted using least squares (`np.polyfit`):
  $$x_L(y) = A_L y^2 + B_L y + C_L$$
  $$x_R(y) = A_R y^2 + B_R y + C_R$$
- Road curvature is computed from the quadratic coefficient $A = \frac{A_L + A_R}{2}$:
  - If $A > 0.0003 \implies \text{CURVE\_RIGHT}$
  - If $A < -0.0003 \implies \text{CURVE\_LEFT}$
  - Otherwise $\implies \text{STRAIGHT}$

### 2.5 Road Damage and Cavity Detection (`src/perception/road_damage_detection.py`)
To guarantee road damage detection without requiring a pre-trained custom model, a computer vision heuristic pipeline operates as an autonomous fallback:
1. **Morphological Black Hat Transform:** Isolates dark local depressions on the asphalt surface:
   $$\text{BlackHat}(I) = \text{Closing}(I, K) - I$$
   using an elliptical structuring element $K$ of size $15 \times 15$.
2. **Adaptive Bilateral Filtering:** Removes asphalt aggregate texture noise while preserving sharp pothole rim edges.
3. **Thresholding & Contour Profiling:** Bounding boxes are filtered by area ($400 < \text{Area} < 50{,}000\text{ px}^2$), aspect ratio ($0.4 < \frac{w}{h} < 2.5$), and solidity ($> 0.35$).
4. **Temporal Confirmation:** Candidates are cached across frames. Defects must appear in $\ge 2$ consecutive frames within an IoU threshold of $0.3$ to be reported, eliminating single-frame road surface noise.

### 2.6 Multi-Object Tracking & Velocity Estimation (`src/perception/tracker.py`)
The tracker assigns persistent IDs to detected obstacles across frames:
- Computes pairwise Euclidean distance matrix between existing track centroids and incoming bounding box centers.
- Matches tracks greedily below a threshold distance ($D_{\text{match}} = 80\text{ px}$).
- Calculates smoothed velocity:
  $$v_x = \frac{x_t - x_{t-k}}{k}, \quad v_y = \frac{y_t - y_{t-k}}{k}$$
- Computes normalized bounding-box area rate of change:
  $$\Delta S = \frac{\text{Area}_t - \text{Area}_{t-k}}{\text{Area}_{t-k}}$$
  If $\Delta S > 0.08 \implies \text{approaching}$; if $\Delta S < -0.08 \implies \text{receding}$.

### 2.7 Navigation Corridor Construction (`src/perception/navigation_corridor.py`)
The dynamic drivable corridor is defined as a convex polygon in image space:
- When road boundaries or lane lines are available, the corridor boundaries are clamped to the inner offsets of the detected lanes.
- When lane markings are occluded, a geometric trapezoidal fallback is constructed:
  $$\text{Bottom Width} = [0.20 \cdot W, 0.80 \cdot W], \quad \text{Top Width} = [0.42 \cdot W, 0.58 \cdot W]$$
  spanning vertically from $y = 0.52 \cdot H$ to $y = 0.98 \cdot H$.
- Obstacle intersection is determined by testing whether the bottom-center anchor point $(x_c, y_{\max})$ or the bounding box polygon intersects the corridor.

### 2.8 Explainable Multi-Hazard Collision Risk Engine (`src/perception/risk_assessment.py`)
The risk assessment engine executes a deterministic decision rule hierarchy:
1. **Priority 1 (Emergency Stop Triggers):**
   - Active traffic signal classified as RED $\implies$ `STOP` ("RED Traffic Light detected active: Immediate stop required").
   - Vulnerable road user (`person`, `bicycle`, `motorcycle`) in navigation corridor with proximity `NEAR` or `MEDIUM` $\implies$ `STOP` ("Vulnerable road user [person] inside active driving path").
   - Vehicle in navigation corridor with proximity `NEAR` $\implies$ `STOP` ("Critical obstacle [car] directly in navigation corridor at NEAR proximity").
   - Pothole or critical road damage in navigation corridor with proximity `NEAR` $\implies$ `STOP` ("Critical POTHOLE directly in navigation corridor at NEAR proximity").
2. **Priority 2 (Caution Triggers):**
   - Active traffic signal classified as YELLOW $\implies$ `CAUTION`.
   - Vehicle in navigation corridor at `MEDIUM` proximity $\implies$ `CAUTION`.
   - Vehicle approaching from adjacent lane / side intersection $\implies$ `CAUTION`.
   - Road damage in corridor at `MEDIUM` proximity $\implies$ `CAUTION`.
3. **Priority 3 (Safe State):**
   - No corridor intrusion; obstacles confined to `FAR` proximity or outer periphery $\implies$ `SAFE`.
4. **Temporal Hysteresis:** Once triggered, a `STOP` state is latched for a minimum of 3 frames, preventing rapid alternating flicker between `STOP` and `CAUTION` due to single-frame detection dropouts.

---

## 3. Visualization HUD Dashboard (`src/visualization.py`)
The HUD overlay renders all telemetry elements directly onto the output canvas:
- **Top Safety Banner:** Full-width color-coded banner (Red for STOP, Yellow for CAUTION, Green for SAFE) displaying the active state and human-readable explanation.
- **Corridor Overlay:** Semi-transparent green/red polygon highlighting the drivable corridor.
- **Bounding Boxes:** Class name, tracking ID, proximity label, and confidence score.
- **Telemetry Sidebar:** Frame rate (FPS), latency breakdown (inference ms, perception ms), road curvature, and obstacle count.
