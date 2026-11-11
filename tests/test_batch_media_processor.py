import pytest
from pathlib import Path
from scripts.batch_media_processor import generate_batch_html_report

def test_generate_batch_html_report(tmp_path):
    results = [
        {
            "filename": "test1.jpg",
            "type": "IMAGE",
            "width": 1280,
            "height": 720,
            "status": "SAFE",
            "rationale": "Clear corridor",
            "latency_ms": 15.2,
            "annotated_rel": "annotated_test1.jpg",
            "class_counts": {"car": 2}
        },
        {
            "filename": "hazard.jpg",
            "type": "IMAGE",
            "width": 1920,
            "height": 1080,
            "status": "STOP",
            "rationale": "Pothole cavity in lane",
            "latency_ms": 22.4,
            "annotated_rel": "annotated_hazard.jpg",
            "class_counts": {"pothole": 1}
        }
    ]
    html_file = generate_batch_html_report(results, tmp_path)
    assert html_file.exists()
    content = html_file.read_text(encoding="utf-8")
    assert "test1.jpg" in content
    assert "hazard.jpg" in content
    assert "SAFE" in content
    assert "STOP" in content

def test_generate_batch_html_report_empty(tmp_path):
    html_file = generate_batch_html_report([], tmp_path)
    assert html_file.exists()
    content = html_file.read_text(encoding="utf-8")
    assert "Autonomous Road Perception System" in content
    assert "0" in content
