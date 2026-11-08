# Ultralytics YOLO26 Architecture Integration

## 1. Why YOLO26?

Ultralytics YOLO26 represents a major architectural advancement over previous iterations (such as YOLOv8):
1. **Enhanced Backbone & Feature Pyramids**: Features streamlined C3k2 and dual-head prediction layers with depthwise convolutions (DWConv) optimized for latency.
2. **NMS-Free & Standard Inference Pathways**: Supports dual inference paradigms, enabling low-latency deployment on edge processors.
3. **Multi-Task Task Checkpoints**: YOLO26 introduces native checkpoints aligned for diverse autonomous perception tasks:
   - `yolo26n.pt` / `yolo26s.pt`: Object detection
   - `yolo26n-seg.pt`: Instance segmentation
   - `yolo26n-sem.pt`: Semantic segmentation (Cityscapes 19-class road surface map)
   - `yolo26n-depth.pt`: Monocular dense depth estimation

---

## 2. Checkpoint Specifications & Role Division

| Checkpoint | Task | Classes | Primary Perception Role | Parameter Size |
| :--- | :--- | :--- | :--- | :--- |
| `yolo26n.pt` | Object Detection | 80 (COCO) | Road obstacles, vehicles, pedestrians | ~5.5 MB (~3.2M params) |
| `yolo26s.pt` | High-Accuracy Det | 80 (COCO) | High-accuracy detection baseline | ~20.4 MB (~9.4M params) |
| `yolo26n-sem.pt` | Semantic Segmentation | 19 (Cityscapes) | Drivable road surface & sidewalk segmentation | ~3.4 MB |
| `yolo26n-depth.pt` | Depth Estimation | 1 (Dense Map) | Relative monocular depth map | ~12.9 MB |

---

## 3. Difference Between Detection & Segmentation in Autonomous Driving

- **Object Detection (`yolo26n.pt`)**:
  Predicts discrete 2D bounding boxes $[x_1, y_1, x_2, y_2]$ and class probabilities for distinct instances (e.g., individual cars, pedestrians). It does not outline the amorphous road surface.
- **Semantic Segmentation (`yolo26n-sem.pt`)**:
  Assigns a class label to *every individual pixel* in the image. In autonomous perception, this identifies the unstructured drivable road surface, sidewalks, and lane shoulders where vehicles are legally and physically permitted to navigate.
- **Both are complementary**: Detection finds dynamic hazards, while semantic segmentation delineates the drivable space.

---

## 4. Hardware Acceleration & Fallback Behavior

In `src/models_manager.py`:
- Checks `torch.cuda.is_available()`.
- On CUDA devices (e.g. NVIDIA RTX 5060), models are cast to FP16 (`half=True`) for high-throughput tensor operations.
- On CPU devices (e.g. AMD Ryzen 7 AI), models run with standard FP32 precision.
- Selective scheduling ensures heavy models (depth and semantic segmentation) do not stall the real-time processing loop.
