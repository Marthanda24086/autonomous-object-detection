# Road and Drivable-Area Semantic Segmentation

## 1. Objectives

Autonomous navigation requires identifying the free road surface on which the vehicle can safely drive. While bounding-box detectors locate discrete obstacle instances, semantic road segmentation maps the continuous traversable road plane.

---

## 2. Model: YOLO26 Semantic Segmentation (`yolo26n-sem.pt`)

The system integrates `yolo26n-sem.pt`, trained on Cityscapes. It outputs dense class predictions across 19 categories:

```
0: road          1: sidewalk      2: building       3: wall
4: fence         5: pole          6: traffic light  7: traffic sign
8: vegetation    9: terrain      10: sky           11: person
12: rider       13: car          14: truck         15: bus
16: train       17: motorcycle   18: bicycle
```

### Extraction Logic
- **Drivable Road Surface**: Extracted as a binary mask where $\text{class\_id} == 0$.
- **Sidewalks**: Extracted where $\text{class\_id} == 1$.
- **Drivable Surface Ratio**:
  $$\text{Road Ratio} = \frac{\sum \text{pixels}_{\text{road}}}{\text{Total Frame Pixels}}$$

---

## 3. Spatial Alignment & Performance Optimization

1. **Resolution Alignment**: The model outputs pixel tensors resized via nearest-neighbor interpolation to match original frame dimensions without distortion.
2. **Selective Frame Scheduling**: Segmentation is scheduled every $N=4$ frames (`SEGMENTATION_INTERVAL = 4`). The cached mask is blended across intervening frames, maintaining 30+ FPS without sacrificing responsiveness.
3. **Visualization Overlay**: Blended as a translucent green tint (BGR: `(0, 180, 0)`) with 22% opacity to highlight traversable road without obstructing markings.
