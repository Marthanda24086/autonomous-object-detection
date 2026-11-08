"""
Unit Tests for YOLO26 Object Detection and Parsing.
"""

import unittest
from unittest.mock import MagicMock
import numpy as np
import torch

import src.config as config
from src.detector import YOLO26Detector


class TestDetectionParsing(unittest.TestCase):
    """Tests for detection output parsing, class mapping, and cyclist tagging."""

    def setUp(self):
        # Create mock model manager
        self.mock_manager = MagicMock()
        self.mock_manager.device = "cpu"
        self.mock_manager.hardware_desc = "Mock CPU"

        self.mock_model = MagicMock()
        self.mock_model.names = {0: "person", 1: "bicycle", 2: "car", 9: "traffic light", 11: "stop sign"}
        self.mock_manager.get_model.return_value = self.mock_model

        self.detector = YOLO26Detector(
            model_name="yolo26n.pt",
            model_manager=self.mock_manager,
            conf_threshold=0.30
        )

    def test_parse_detections_structure(self):
        """Verify structured parsing of bounding box coordinates and metadata."""
        mock_result = MagicMock()
        mock_box = MagicMock()
        mock_box.xyxy = [torch.tensor([100.0, 150.0, 300.0, 450.0])]
        mock_box.conf = [torch.tensor(0.88)]
        mock_box.cls = [torch.tensor(2)]
        mock_box.id = [torch.tensor(5)]

        mock_result.boxes = [mock_box]
        mock_result.names = self.mock_model.names

        frame_shape = (720, 1280, 3)
        detections = self.detector._parse_detections(mock_result, frame_shape)

        self.assertEqual(len(detections), 1)
        det = detections[0]
        self.assertEqual(det["class_name"], "car")
        self.assertEqual(det["track_id"], 5)
        self.assertEqual(det["bbox"], [100.0, 150.0, 300.0, 450.0])
        self.assertAlmostEqual(det["confidence"], 0.88, places=2)
        self.assertEqual(det["horizontal_position"], "left")

    def test_empty_frame_handling(self):
        """Verify detector handles empty or None frames gracefully."""
        self.assertEqual(self.detector.detect(None), [])
        empty_frame = np.array([], dtype=np.uint8)
        self.assertEqual(self.detector.detect(empty_frame), [])

    def test_cyclist_derivation(self):
        """Verify that a person overlapping a bicycle is correctly derived as cyclist."""
        detections = [
            {
                "class_name": "person",
                "bbox": [100.0, 100.0, 180.0, 300.0],
                "bbox_area": 16000.0
            },
            {
                "class_name": "bicycle",
                "bbox": [90.0, 150.0, 190.0, 310.0],
                "bbox_area": 16000.0
            }
        ]
        self.detector._tag_cyclists(detections)
        self.assertEqual(detections[0]["class_name"], "cyclist")


if __name__ == "__main__":
    unittest.main()
