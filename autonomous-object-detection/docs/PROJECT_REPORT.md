# Academic Project Report

**Project Title**: Deep Learning-Based Real-Time Object Detection for Autonomous Navigation Systems  
**Architecture**: Ultralytics YOLO26  
**Level**: Intermediate / Final-Year Engineering Project  

---

## 1. Abstract

Autonomous navigation relies fundamentally on rapid, dependable environmental perception. In this work, an AI-based monocular perception system is presented that unifies deep learning obstacle detection, classical computer vision road lane extraction, semantic drivable area segmentation, monocular depth estimation, and explainable safety risk evaluation. Utilizing the state-of-the-art Ultralytics YOLO26 architecture alongside specialized task checkpoints (`yolo26n.pt`, `yolo26n-sem.pt`, `yolo26n-depth.pt`), the system detects vehicles, pedestrians, cyclists, traffic signals, and lane boundaries in real time. Empirical evaluations demonstrate robust real-time performance (28.57 ms median latency), safe hysteresis transitions, and clear collision explainability on resource-constrained computing hardware.

---

## 2. Methodology & System Architecture

The perception pipeline is modularized into seven interacting subsystems:
1. **Model Management**: Hardware abstraction layer automatically selecting NVIDIA RTX 5060 CUDA acceleration (FP16) or AMD Ryzen 7 AI CPU execution (FP32).
2. **Object Detection**: YOLO26 Nano predicting bounding boxes, classes, and confidence scores across 80 COCO categories.
3. **Lane Boundary Detection**: OpenCV pipeline utilizing Gaussian blur, Canny edge detection, Hough transforms, polynomial curve fitting, and temporal moving averages.
4. **Drivable Surface Segmentation**: Cityscapes semantic segmentation separating road surface from sidewalks.
5. **Monocular Depth**: Dense relative inverse depth mapping with robust inner-core median sampling.
6. **Adaptive Navigation Corridor**: Dynamic path projection adapting to detected lane curvature with geometric fallbacks.
7. **Risk Assessment Engine**: Rule-based decision tree with safety hysteresis classifying the vehicle into SAFE, CAUTION, or STOP states.

---

## 3. Results & Academic Conclusion

The prototype demonstrates that multi-task autonomous perception can be achieved effectively from monocular RGB video on accessible student laptops without requiring expensive LiDAR sensors. The modular design enables smooth future integration into full autonomous stacks (ROS2, path planning, and vehicle actuation).
