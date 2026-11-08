# Automated Testing Guide

## 1. Test Architecture

The automated test suite is located in `tests/` and designed to run completely offline without requiring physical camera hardware or active GPU access.

```
tests/
├── conftest.py                   # Pytest environment setup and sys.path injection
├── test_detection.py             # YOLO26 detection, parsing, cyclist tagging
├── test_lane_detection.py        # OpenCV straight/curved lanes, departure alerts
├── test_road_segmentation.py     # Semantic mask resizing, class mapping
├── test_depth_and_proximity.py   # Monocular depth ROI stats, FAR/MEDIUM/NEAR
├── test_tracking_and_motion.py   # ByteTrack persistence, 2D centroid displacement
├── test_navigation_and_risk.py   # Adaptive corridor, hysteresis, risk rules
└── test_risk_assessment.py       # Legacy API compatibility tests
```

---

## 2. Running Tests

### Running with Pytest
```powershell
pytest tests/ -v
```

### Running with Python Unittest
```powershell
python -m unittest discover tests/ -v
```

---

## 3. Test Coverage Breakdown

- **Object Detection**: Validates bounding box coordinate extraction, class ID lookup, confidence thresholds, and cyclist derivation.
- **Lane Detection**: Validates edge detection, polynomial curve fitting on perspective lines, lane departure calculations, and failure handling on black/noisy frames.
- **Semantic Segmentation**: Validates resizing of dense mask tensors, road vs. sidewalk class filtering, and road ratio computations.
- **Monocular Depth**: Validates inner core sampling, median depth computation, and depth trend identification (`approaching`, `receding`, `stable`).
- **Proximity Estimation**: Tests geometric area ratios and depth promotions.
- **Navigation & Risk**: Tests lane corridor polygons, geometric fallbacks, collision rules, traffic light overrides, and temporal safety hysteresis.
