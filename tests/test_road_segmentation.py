"""
Unit Tests for Road and Drivable Area Semantic Segmentation.
"""

import unittest
from unittest.mock import MagicMock
import numpy as np
import torch

from src.perception.road_segmentation import RoadSegmenter


class TestRoadSegmentation(unittest.TestCase):
    """Tests for semantic segmentation parsing, resizing, and road ratios."""

    def setUp(self):
        self.mock_manager = MagicMock()
        self.mock_manager.device = "cpu"

        self.mock_model = MagicMock()
        self.mock_model.names = {0: "road", 1: "sidewalk", 2: "building"}
        self.mock_manager.get_model.return_value = self.mock_model

        self.segmenter = RoadSegmenter(
            model_name="yolo26n-sem.pt",
            model_manager=self.mock_manager
        )

    def test_segmentation_mask_resizing_and_extraction(self):
        """Verify semantic mask tensor is converted and resized properly."""
        h, w = 480, 640
        frame = np.zeros((h, w, 3), dtype=np.uint8)

        # Mock result with 240x320 semantic mask
        mock_result = MagicMock()
        mask_tensor = torch.zeros((240, 320), dtype=torch.int32)
        # Set bottom half to class 0 (road)
        mask_tensor[120:, :] = 0
        # Set left edge to class 1 (sidewalk)
        mask_tensor[120:, :50] = 1

        mock_sem_mask = MagicMock()
        mock_sem_mask.data = mask_tensor
        mock_result.semantic_mask = mock_sem_mask

        self.mock_model.predict.return_value = [mock_result]

        res = self.segmenter.segment(frame)
        self.assertTrue(res["available"])
        self.assertEqual(res["road_mask"].shape, (h, w))
        self.assertEqual(res["sidewalk_mask"].shape, (h, w))
        self.assertGreater(res["road_ratio"], 0.20)

    def test_invalid_or_empty_frame(self):
        """Verify graceful handling when frame is empty."""
        res = self.segmenter.segment(None)
        self.assertFalse(res["available"])
        self.assertEqual(res["road_ratio"], 0.0)


if __name__ == "__main__":
    unittest.main()
