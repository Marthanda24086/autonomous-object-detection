"""
Central Model Manager for YOLO26 Architecture Models.

Manages dynamic, on-demand loading, caching, device assignment, and memory release
for YOLO26 detection, semantic segmentation, and monocular depth models.
"""

import os
import logging
from typing import Dict, Optional, Any
import torch

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

import src.config as config

logger = logging.getLogger(__name__)


class ModelManager:
    """
    Singleton-style manager for loading and serving YOLO26 task models.
    Prevents redundant model instances and manages GPU/CPU memory footprint.
    """

    def __init__(self, device: Optional[str] = None, half: Optional[bool] = None):
        """
        Initialize the ModelManager.

        Args:
            device: 'cuda:0', 'cpu', or None for automatic hardware detection.
            half: Whether to use FP16 half precision (only on CUDA).
        """
        if device is None or device == "":
            self.device, default_half, self.hardware_desc = config.detect_device()
        else:
            if device.startswith("cuda") and not torch.cuda.is_available():
                logger.warning(
                    f"CUDA device '{device}' requested, but active PyTorch build ({torch.__version__}) "
                    "does not have compiled CUDA kernels (Python 3.14 on Windows lacks official CUDA binary wheels). "
                    "Falling back cleanly to multi-threaded CPU execution."
                )
                self.device = "cpu"
                default_half = False
                self.hardware_desc = "CPU Execution (RTX 5060 Present, PyTorch CPU Build Fallback)"
            else:
                self.device = device
                default_half = (device.startswith("cuda") and torch.cuda.is_available())
                self.hardware_desc = f"Custom Device: {device}"

        self.half = default_half if half is None else half
        self._models: Dict[str, Any] = {}
        logger.info(f"Initialized YOLO26 ModelManager on {self.device} ({self.hardware_desc}, half={self.half})")

    def _resolve_model_path(self, model_name: str) -> str:
        """
        Locates the model checkpoint file within the models directory or fallback paths.
        """
        # 1. Direct path check
        if os.path.exists(model_name):
            return os.path.abspath(model_name)

        # 2. Check models/ directory
        in_models_dir = os.path.join(config.MODELS_DIR, os.path.basename(model_name))
        if os.path.exists(in_models_dir):
            return in_models_dir

        # 3. Check workspace root
        in_workspace = os.path.join(config.BASE_DIR, os.path.basename(model_name))
        if os.path.exists(in_workspace):
            return in_workspace

        # Fallback to model name directly (Ultralytics auto-download handler)
        return model_name

    def get_model(self, model_identifier: str) -> Optional[Any]:
        """
        Retrieves an active YOLO26 model instance, loading it on-demand if not cached.

        Args:
            model_identifier: Model checkpoint name (e.g. 'yolo26n.pt', 'yolo26n-sem.pt').

        Returns:
            YOLO model instance or None if loading fails.
        """
        if YOLO is None:
            logger.error("Ultralytics package is not installed. Run: pip install ultralytics")
            return None

        if model_identifier in self._models:
            return self._models[model_identifier]

        model_path = self._resolve_model_path(model_identifier)
        logger.info(f"Loading YOLO26 checkpoint from: '{model_path}' onto {self.device}...")

        try:
            model = YOLO(model_path)
            # Transfer model to device
            if self.device.startswith("cuda") and torch.cuda.is_available():
                model.to(self.device)
                if self.half:
                    try:
                        model.model.half()
                    except Exception as e:
                        logger.warning(f"Could not convert model to FP16: {e}")

            self._models[model_identifier] = model
            logger.info(f"Successfully loaded and cached YOLO26 model: '{model_identifier}'")
            return model

        except Exception as e:
            logger.error(f"Failed to load YOLO26 model '{model_identifier}'. Error: {e}")
            return None

    def release_model(self, model_identifier: str) -> None:
        """
        Releases a cached model from memory.
        """
        if model_identifier in self._models:
            del self._models[model_identifier]
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            logger.info(f"Released model '{model_identifier}' from memory.")

    def release_all(self) -> None:
        """
        Releases all active models and frees GPU memory.
        """
        self._models.clear()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        logger.info("Released all cached YOLO26 models.")
