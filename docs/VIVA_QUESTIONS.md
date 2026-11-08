# Comprehensive Viva Voce Questions & Answers

### Q1: Why did you choose YOLO26 over two-stage detectors like Faster R-CNN?
**Answer**: Two-stage detectors generate region proposals first using a Region Proposal Network (RPN) before classification, which incurs high computational latency (typically 100–200 ms on CPU). YOLO26 frames detection as a single regression problem, simultaneously predicting bounding boxes and class probabilities in a single forward pass (~28 ms median latency), making it ideal for real-time autonomous vehicle reaction times.

### Q2: How does your system estimate distance without a LiDAR sensor?
**Answer**: We use a two-pronged relative proximity approach:
1. **Geometric Screen Occupancy**: Calculating the bounding-box area ratio relative to total frame area ($A_{\text{ratio}} = A_{\text{bbox}} / A_{\text{frame}}$).
2. **YOLO26 Monocular Depth**: Generating a dense depth map (`yolo26n-depth.pt`) and extracting the median depth across the inner $66\%$ of the bounding box.
We emphasize academic honesty: this represents *relative proximity*, not certified 3D metric distance in millimeters.

### Q3: What is the difference between object detection and semantic segmentation?
**Answer**: Object detection identifies discrete instances and bounds them with 2D boxes (e.g. locating individual cars and pedestrians). Semantic segmentation classifies every pixel in the image into semantic categories (e.g. distinguishing the drivable road asphalt from non-drivable sidewalk and buildings). Both are necessary: detection finds dynamic hazards, while segmentation delineates the traversable space.

### Q4: How do you handle lane detection when the road curves or markings are missing?
**Answer**: We fit 1st or 2nd degree polynomials across vertical coordinate slices rather than relying only on straight Hough lines. We also apply moving-average temporal smoothing across previous frames. When markings are completely obscured or missing, the system detects `valid=False` and cleanly falls back to a central geometric navigation corridor ($30\% - 70\%$ frame width).

### Q5: How does your risk assessment prevent flickering between SAFE and STOP?
**Answer**: We implement a state machine with **safety hysteresis**:
- Escalation to STOP or CAUTION occurs immediately within 1 frame for safety.
- De-escalation back to SAFE requires 3 consecutive clear frames where no hazards are detected, eliminating state chatter caused by sensor noise.

### Q6: Can the default COCO-trained YOLO26 detect potholes or construction cones?
**Answer**: No. We maintain strict academic honesty: COCO 80 contains stop signs, traffic lights, and vehicles, but does not contain annotations for potholes or construction cones. To detect those, future work will fine-tune YOLO26 on specialized road datasets like BDD100K or RDD2020.
