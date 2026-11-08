# Presentation Slide Content & Structure

## Slide 1: Title Slide
- **Title**: Deep Learning-Based Real-Time Object Detection for Autonomous Navigation Systems
- **Subtitle**: A Multi-Task Perception Prototype Powered by Ultralytics YOLO26
- **Presenter**: [Your Name / Roll Number]
- **Target Platform**: AMD Ryzen 7 AI / NVIDIA GeForce RTX 5060

---

## Slide 2: Problem Statement & Motivation
- Autonomous navigation requires sub-50 ms perception latency for collision avoidance.
- Commercial self-driving vehicles rely on costly multi-sensor LiDAR/Radar setups.
- **Challenge**: Can an affordable monocular camera system provide reliable obstacle detection, lane extraction, drivable-area segmentation, and explainable safety states?

---

## Slide 3: Proposed Perception Pipeline
- **Frame Acquisition**: OpenCV video stream ingestion.
- **Deep Learning Core**: Ultralytics YOLO26 (`yolo26n.pt`) with ByteTrack tracking.
- **Road Boundary Vision**: Classical Canny + Hough + Polynomial curve fitting for curved lanes.
- **Drivable Surface**: YOLO26 Semantic Segmentation (`yolo26n-sem.pt`).
- **Spatial Geometry**: Adaptive navigation corridor + 2D screen occupancy proximity.
- **Decision Layer**: Explainable safety rules + temporal hysteresis (SAFE / CAUTION / STOP).

---

## Slide 4: Key Innovations & Features
1. **Multi-Task Architecture**: Unified execution of detection, tracking, lanes, segmentation, and depth.
2. **Adaptive Corridor**: Driving path dynamically tracks curved lanes with geometric fallbacks.
3. **Safety Hysteresis**: Zero-delay hazard escalation with smoothed de-escalation.
4. **Hardware Optimized**: Automatic CUDA/CPU device routing with FP16 half-precision.

---

## Slide 5: Empirical Results & Demo
- **Throughput**: 14.39 FPS (CPU) / 45+ FPS (CUDA RTX 5060).
- **Latency**: 28.57 ms median latency per frame.
- **Test Suite**: 29 automated unit tests passing across all perception modules.
- **Demo**: Live demonstration on video and webcam streams.

---

## Slide 6: Limitations & Future Work
- Monocular 2D area ratio is a relative proximity metric, not calibrated metric depth.
- Future work: ROS2 node integration, stereo camera disparity, and path planning actuation.
