"""
Unit Tests for Desktop Control Center GUI Launcher.
Verifies CLI command synthesis, state toggles, and metadata formatting.
"""

import sys
import tkinter as tk
import pytest
from pathlib import Path
from scripts.gui_launcher import AutonomousPerceptionGUI, BASE_DIR, PYTHON_EXE


@pytest.fixture(scope="module")
def gui_instance():
    """Initializes a hidden Tk instance for headless testing (module-scoped)."""
    root = tk.Tk()
    root.withdraw()  # Do not display window during automated testing
    app = AutonomousPerceptionGUI(root)
    yield app
    try:
        root.destroy()
    except Exception:
        pass


def test_gui_initialization_defaults(gui_instance):
    """Verify GUI initializes with valid default state."""
    assert gui_instance.chk_lanes.get() is True
    assert gui_instance.chk_road.get() is True
    assert gui_instance.chk_damage.get() is True
    assert gui_instance.chk_bev.get() is True
    assert gui_instance.chk_true_size.get() is True
    assert gui_instance.chk_headless.get() is False
    assert "sample3.mp4" in gui_instance.selected_file.get()


def test_build_command_default(gui_instance):
    """Verify synthesized command line contains standard flags."""
    cmd = gui_instance.build_command()
    assert str(PYTHON_EXE) in cmd[0]
    assert "--source" in cmd
    assert "--enable-lanes" in cmd
    assert "--enable-road" in cmd
    assert "--enable-damage" in cmd
    assert "--no-bev" not in cmd
    assert "--fit-window" not in cmd


def test_build_command_custom_toggles(gui_instance):
    """Verify toggles dynamically alter the generated CLI command."""
    gui_instance.chk_lanes.set(False)
    gui_instance.chk_bev.set(False)
    gui_instance.chk_true_size.set(False)
    gui_instance.chk_headless.set(True)

    cmd = gui_instance.build_command()
    assert "--enable-lanes" not in cmd
    assert "--no-bev" in cmd
    assert "--fit-window" in cmd
    assert "--headless" in cmd


def test_update_meta_presets(gui_instance):
    """Verify metadata formatting for existing presets and webcam."""
    gui_instance._set_preset("data/images/pothole_hazard.jpg")
    assert "pothole_hazard.jpg" in gui_instance.selected_file.get()
    assert "Photo:" in gui_instance.lbl_file_meta.cget("text")

    gui_instance._set_preset("0")
    assert gui_instance.selected_file.get() == "0"
    assert "Webcam" in gui_instance.lbl_file_meta.cget("text")
