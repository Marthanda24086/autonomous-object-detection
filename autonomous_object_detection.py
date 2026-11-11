#!/usr/bin/env python3
"""
Autonomous Road Perception and Hazard Detection System [YOLO26]
Root entry-point wrapper for academic demonstration and CLI evaluation.
Redirects to src.main.main() while preserving all arguments and configurations.
"""

import sys
import os

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.main import main

if __name__ == "__main__":
    sys.exit(main())
