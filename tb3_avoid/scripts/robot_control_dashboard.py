#!/usr/bin/env python3
"""Thin launcher shim delegating to canonical tb3_avoid.robot_control_dashboard."""
import os
import sys

_PKG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PKG_DIR not in sys.path:
    sys.path.insert(0, _PKG_DIR)

from tb3_avoid.robot_control_dashboard import *  # noqa: F401,F403
from tb3_avoid.robot_control_dashboard import main

if __name__ == "__main__":
    main()
