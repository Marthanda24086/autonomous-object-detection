# Video Input & Frame Processing Architecture

## Overview
The perception pipeline provides a 3-tier resolution architecture designed to process arbitrary video inputs (including 4K UHD, Full HD 1080p, 720p, vertical 9:16 mobile footage, and webcam streams) with zero geometric distortion, robust codec fallbacks, and low memory bandwidth.

---

## 1. 3-Tier Resolution Architecture

The system segregates frame dimensions across three distinct operating tiers:

```mermaid
flowchart TD
    Raw[Native Input Frame: 4K / 1080p / 9:16] --> Tier1[Tier 1: Video Capture & Storage\nNative Resolution]
    Tier1 --> Tier2[Tier 2: Model Inference\nFixed 640x640 with Letterbox Padding]
    Tier2 --> Model[YOLO26 Inference Engine]
    Model --> Transform[Affine Coordinate Inverse Mapping]
    Transform --> Overlay[High-Precision Coordinate Mapping on Native Frame]
    Overlay --> Tier3[Tier 3: Display Presentation\nProportional Window Fitting: <=1600x900]
```

### Tier 1: Native Acquisition & Preservation
- Captures frames directly from OpenCV `VideoCapture` or image decoders.
- Preserves native aspect ratio, framerate, and coordinate space.
- Never applies non-uniform resizing (`stretch`).

### Tier 2: Inference Normalization (Letterboxing)
- Implemented in `src/video_pipeline.py::letterbox_frame()`.
- Calculates uniform scaling factor: `scale = min(target_w / orig_w, target_h / orig_h)`.
- Resizes proportionally and applies symmetrical gray border padding (`fill_color=(114, 114, 114)`).
- Outputs `FrameTransformationMeta` storing scale factor and pad offsets `(pad_x, pad_y)`.
- Post-inference, bounding boxes are projected back to native resolution via:
  $$x_{\text{native}} = \frac{x_{\text{padded}} - \text{pad}_x}{\text{scale}}$$
  $$y_{\text{native}} = \frac{y_{\text{padded}} - \text{pad}_y}{\text{scale}}$$
- Tested and verified with 100% roundtrip coordinate recovery in `tests/test_video_pipeline.py`.

### Tier 3: Adaptive Presentation Fitting
- Implemented in `src/video_pipeline.py::fit_frame_to_display()`.
- Prevents 4K or ultra-wide video windows from spilling outside monitor bounds.
- Constrains display dimensions to configurable bounds (default: $1600 \times 900$, or $1280 \times 720$ with `--fit-window`) without altering recorded or internal native buffer dimensions.

---

## 2. Interactive Video Playback Controls

When running with GUI display enabled (`--headless` not set), the interactive event loop provides single-key playback management:

| Key | Action | Technical Behavior |
| :--- | :--- | :--- |
| `[SPACE]` | **Pause / Resume** | Freezes video pipeline; enters non-blocking `cv2.waitKey(30)` loop. |
| `[.]` | **Step Single Frame** | Advances pipeline by exactly 1 frame while maintaining paused state. |
| `[r]` / `[R]` | **Rewind / Replay** | Sets `cv2.CAP_PROP_POS_FRAMES` to 0; resets tracking state and timestamps. |
| `[f]` / `[F]` | **Toggle Fullscreen** | Switches window property `cv2.WND_PROP_FULLSCREEN` dynamically. |
| `[s]` / `[S]` | **Screenshot** | Writes uncompressed PNG capture of current annotated frame to `results/screenshots/`. |
| `[q]` / `[ESC]` | **Exit Pipeline** | Safely flushes video writers, closes camera handles, and exits. |

---

## 3. Robust Video Encoding Cascade

Direct OpenCV writes using `'mp4v'` frequently fail or produce unplayable files on Windows machines missing legacy DirectShow filters. The `create_robust_video_writer()` function implements an automatic codec cascade:

1. **`avc1` (H.264)**: Primary target; universally playable in Windows Media Player, QuickTime, Chrome, and Edge.
2. **`mp4v` (MPEG-4 Part 2)**: Standard OpenCV fallback for basic MP4 containers.
3. **`XVID`**: Highly compatible AVI/MP4 container fallback.

If all codecs fail, the system reports a descriptive warning and disables recording gracefully without crashing the real-time perception pipeline.
