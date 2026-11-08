# Model Weights Directory

This directory stores deep learning model weights used for inference.

## Default Model

The system uses `yolov8n.pt` (YOLOv8 Nano) by default. When run for the first time, Ultralytics will automatically download the lightweight pre-trained COCO model weights into this directory or the root execution path.

## Supported Models

You can pass alternative model weights via the command line:

- `yolov8n.pt` (Fastest, ~3.2M params, ideal for CPU / student laptops)
- `yolov8s.pt` (Small, higher accuracy)
- `yolov8m.pt` (Medium, higher latency)
- Custom fine-tuned `.pt` or `.onnx` models

## Model Placement

Place any custom `.pt` model files here and reference them using:

```bash
python src/main.py --model models/yolov8n.pt
```
