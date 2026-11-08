"""
Unit Tests for YOLO26 Model Manager.
"""

import os
import pytest
from src.models_manager import ModelManager
import src.config as config


def test_model_manager_init():
    """Verify ModelManager initializes device properly."""
    manager = ModelManager(device="cpu")
    assert manager.device == "cpu"
    assert manager.half is False
    assert "cpu" in manager.hardware_desc.lower()


def test_resolve_model_path():
    """Verify model path resolution locates model in models/ dir or workspace."""
    manager = ModelManager(device="cpu")
    resolved = manager._resolve_model_path("yolo26n.pt")
    assert "yolo26n.pt" in resolved
    assert os.path.exists(resolved)


def test_model_caching_and_release():
    """Verify model instance is cached and release removes it."""
    manager = ModelManager(device="cpu")
    m1 = manager.get_model("yolo26n.pt")
    assert m1 is not None

    # Check cache hit
    assert "yolo26n.pt" in manager._models
    m2 = manager.get_model("yolo26n.pt")
    assert m1 is m2

    # Release model
    manager.release_model("yolo26n.pt")
    assert "yolo26n.pt" not in manager._models

    # Release all
    manager.get_model("yolo26n.pt")
    assert len(manager._models) >= 1
    manager.release_all()
    assert len(manager._models) == 0
