# Universal Video Pipeline & Frame Geometry Architecture
**Project:** Advanced Deep Learning-Based Autonomous Road Perception and Hazard Detection System [YOLO26]  
**Component:** `src/video_pipeline.py` & `src/main.py`  

---

## 1. Architectural Overview: 3-Tier Resolution Decoupling

In real-world autonomous driving perception, forcing a single frame resolution across archival storage, neural network inference, and visual rendering creates performance bottlenecks and geometric distortion.

This system implements a decoupled **3-Tier Resolution Pipeline**:

```
[ Tier 1: Original Resolution ]  <-- Native Source (1080p, 4K, 9:16 Portrait)
             |
             +---> [ Archival Storage / Uncompressed Frame Buffer ]
             |
             v
[ Tier 2: Inference Resolution ]  <-- Isotropic Letterboxing (e.g. 640x640, 1280x1280)
             |                         Preserves exact geometric aspect ratios
             |                         Uniform neutral padding (114, 114, 114)
             |
             v
[ Model Forward Passes ]           <-- YOLO26 Detector, Depth, Segmentation
             |
             v
[ Coordinate Restoration ]         <-- Inverts scale and padding back to Original Space
             |                         Boxes: [x1, y1, x2, y2]
             |                         Polygons: [lane curves, drivable areas]
             |
             v
[ Tier 3: Display Resolution ]    <-- Dynamic Canvas Rendering (True Native or Fitted)
```

---

## 2. Mathematical Coordinate Restoration

### 2.1 Letterboxing Forward Transform
For an input frame of dimensions $(W_{\text{orig}}, H_{\text{orig}})$ and a target model inference size $(W_{\text{target}}, H_{\text{target}})$:

1. **Uniform Scale Factor:**
   $$s = \min\left(\frac{W_{\text{target}}}{W_{\text{orig}}}, \frac{H_{\text{target}}}{H_{\text{orig}}}\right)$$

2. **Unpadded Scaled Dimensions:**
   $$W_{\text{scaled}} = \text{round}(W_{\text{orig}} \cdot s), \quad H_{\text{scaled}} = \text{round}(H_{\text{orig}} \cdot s)$$

3. **Bilateral Padding Offsets:**
   $$\Delta W = W_{\text{target}} - W_{\text{scaled}}, \quad \Delta H = H_{\text{target}} - H_{\text{scaled}}$$
   $$\text{pad}_x = \left\lfloor\frac{\Delta W}{2}\right\rfloor, \quad \text{pad}_y = \left\lfloor\frac{\Delta H}{2}\right\rfloor$$

### 2.2 Mathematical Inverse Transform
When the YOLO26 model outputs bounding box coordinates $(x_{1,\text{infer}}, y_{1,\text{infer}}, x_{2,\text{infer}}, y_{2,\text{infer}})$ in inference space, they are projected back onto the native frame space:

$$x_{1,\text{orig}} = \text{clamp}\left(\frac{x_{1,\text{infer}} - \text{pad}_x}{s}, 0, W_{\text{orig}}\right)$$
$$y_{1,\text{orig}} = \text{clamp}\left(\frac{y_{1,\text{infer}} - \text{pad}_y}{s}, 0, H_{\text{orig}}\right)$$
$$x_{2,\text{orig}} = \text{clamp}\left(\frac{x_{2,\text{infer}} - \text{pad}_x}{s}, 0, W_{\text{orig}}\right)$$
$$y_{2,\text{orig}} = \text{clamp}\left(\frac{y_{2,\text{infer}} - \text{pad}_y}{s}, 0, H_{\text{orig}}\right)$$

This guarantees sub-pixel accuracy with zero geometric deformation regardless of whether the video is landscape 16:9, ultrawide 21:9, standard 4:3, or mobile 9:16.

---

## 3. Supported Input Modalities & Resolutions

The pipeline inspects and handles:
- **Standard Video Resolutions:** 640x480, 1280x720 (HD), 1920x1080 (Full HD), 2560x1440 (2K QHD), 3840x2160 (4K UHD).
- **Aspect Ratios:** 16:9 (standard automotive dashcam), 4:3 (industrial cameras), 9:16 (vertical mobile footage), 21:9 (panoramic windshield sensors).
- **Video Containers:** `.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`.
- **Static Image Formats:** `.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp`.
- **Live Streams:** Video capture devices (`0`, `1`, USB webcams) and network streams (`rtsp://`, `http://`).
- **Batch Directories:** Passing a folder path (e.g. `--source data/images`) automatically processes and logs every image and video within the directory.

---

## 4. Multi-Tier Video Writer Fallback Cascade

Windows environments frequently encounter codec errors when third-party software attempts to record annotated video streams. `src/video_pipeline.py` implements a 3-tier fourcc cascade:

1. **`avc1` (H.264):** Hardware-accelerated, high-efficiency encoding compatible with all modern browsers and presentation software.
2. **`mp4v` (MPEG-4):** Standard OpenCV fallback for broad operating system compatibility.
3. **`XVID`:** Universal uncompressed/lossless fallback ensuring file creation never crashes.

```python
writer, path = create_robust_video_writer(
    output_path="results/demo_output/annotated.mp4",
    fps=30.0,
    frame_size=(1920, 1080)
)
```

---

## 5. Interactive Playback Telemetry & Control

When running through `src/main.py` or `.bat` launchers, OpenCV key events are processed in real time:

| Keybinding | Action | Internal Implementation |
| :--- | :--- | :--- |
| **`[SPACE]`** | Pause / Resume | Toggles `is_paused` flag; holds current frame buffer. |
| **`[ . ]`** | Step Forward | Increments frame counter by 1 during pause state. |
| **`[ r ]`** | Rewind to Frame 0 | Sets `cap.set(cv2.CAP_PROP_POS_FRAMES, 0)`. |
| **`[ f ]`** | Toggle Fullscreen | Toggles `cv2.WND_PROP_FULLSCREEN` on native window. |
| **`[ s ]`** | Instant Screenshot | Flushes active annotated canvas to disk in `results/screenshots/`. |
| **`[ q ]` / `ESC`** | Graceful Termination | Closes writer, releases camera handle, prints latency table. |
