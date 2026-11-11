"""
Training and Fine-Tuning Script for YOLO26 Road Damage Detector (RDD2022).

Uses Ultralytics YOLO26 architecture with pretrained weights (yolo26n.pt) as backbone,
training on custom road damage categories (D00, D10, D20, D40).
"""

import os
import sys
import argparse
import logging
import torch

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def train_road_damage(
    data_config: str = "configs/road_damage.yaml",
    base_model: str = "models/yolo26n.pt",
    epochs: int = 50,
    batch_size: int = 16,
    imgsz: int = 640,
    device: str = "",
    output_dir: str = "runs/train_road_damage"
) -> None:
    """Trains or fine-tunes YOLO26 on the RDD2022 dataset."""
    if YOLO is None:
        logger.error("Ultralytics package is not installed. Run: pip install ultralytics")
        return

    if not os.path.exists(data_config):
        logger.error(f"Dataset config '{data_config}' not found. Run scripts/prepare_road_damage_dataset.py first.")
        return

    # Automatic device detection
    if not device:
        device = "0" if torch.cuda.is_available() else "cpu"

    logger.info("=" * 65)
    logger.info("   YOLO26 ROAD DAMAGE DETECTOR - TRAINING PIPELINE")
    logger.info("=" * 65)
    logger.info(f" Base Weights   : {base_model}")
    logger.info(f" Dataset Config : {data_config}")
    logger.info(f" Epochs         : {epochs}")
    logger.info(f" Batch Size     : {batch_size}")
    logger.info(f" Input Image Sz : {imgsz}")
    logger.info(f" Training Device: {device} ({'GPU Acceleration' if device != 'cpu' else 'CPU'})")
    logger.info("=" * 65)

    try:
        model = YOLO(base_model)
        results = model.train(
            data=data_config,
            epochs=epochs,
            batch=batch_size,
            imgsz=imgsz,
            device=device,
            project=output_dir,
            name="yolo26_rdd",
            exist_ok=True,
            verbose=True
        )

        logger.info("\nTraining completed successfully.")
        save_dir = str(results.save_dir) if hasattr(results, "save_dir") else os.path.join(output_dir, "yolo26_rdd")
        best_pt = os.path.join(save_dir, "weights", "best.pt")
        target_model = os.path.join("models", "road_damage_yolo26n.pt")

        if os.path.exists(best_pt):
            import shutil
            os.makedirs(os.path.dirname(target_model), exist_ok=True)
            shutil.copy(best_pt, target_model)
            logger.info(f"Saved optimized checkpoint to: '{target_model}'")

    except Exception as e:
        logger.error(f"Training interrupted or dataset not yet populated: {e}")
        logger.info("Ensure RDD2022 images and labels are placed under datasets/rdd2022/.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLO26 Road Damage Detector")
    parser.add_argument("--data", type=str, default="configs/road_damage.yaml")
    parser.add_argument("--base", type=str, default="models/yolo26n.pt")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", type=str, default="")
    args = parser.parse_args()

    train_road_damage(
        data_config=args.data,
        base_model=args.base,
        epochs=args.epochs,
        batch_size=args.batch,
        imgsz=args.imgsz,
        device=args.device
    )
