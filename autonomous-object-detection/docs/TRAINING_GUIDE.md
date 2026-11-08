# YOLO26 Custom Fine-Tuning Guide for Road Damage Detection

## 1. Prerequisites
- Python 3.10+ / 3.14
- PyTorch 2.x
- Ultralytics 8.4+
- CUDA-enabled NVIDIA GPU (e.g. RTX 5060, 8GB VRAM) or CPU

---

## 2. Training Execution

To train YOLO26 on the prepared RDD2022 dataset:

```powershell
.venv\Scripts\python.exe scripts/train_road_damage.py \
    --data configs/road_damage.yaml \
    --base models/yolo26n.pt \
    --epochs 50 \
    --batch 16 \
    --imgsz 640
```

---

## 3. Training Parameters & Hyperparameters

- **Base Weights:** `yolo26n.pt` (transfer learning from COCO backbone)
- **Optimizer:** AdamW / SGD with cosine learning rate schedule
- **Initial Learning Rate:** $1\times 10^{-3}$
- **Weight Decay:** $5\times 10^{-4}$
- **Data Augmentations:** Mosaic ($p=1.0$), horizontal flip ($p=0.5$), HSV jittering ($\text{h}=0.015, \text{s}=0.7, \text{v}=0.4$).

---

## 4. Evaluation Metrics
At the conclusion of training, the model logs:
- **Precision (P)**
- **Recall (R)**
- **Mean Average Precision @ IoU 0.50 (mAP50)**
- **Mean Average Precision @ IoU 0.50:0.95 (mAP50-95)**

The best checkpoint is automatically saved to `runs/train_road_damage/yolo26_rdd/weights/best.pt` and copied to `models/road_damage_yolo26n.pt` for direct inference in the perception pipeline.
