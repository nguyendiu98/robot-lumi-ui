#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Canonical repository path resolution for Robot LUMI OS v10.0."""
import os
import sys

# lumi_os/paths.py sits directly inside <REPO_ROOT>/lumi_os/
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(REPO_ROOT, "data")
CONFIG_DIR = os.path.join(REPO_ROOT, "config")
WEB_DIR = os.path.join(REPO_ROOT, "web")
LOGS_DIR = os.path.join(REPO_ROOT, "logs")
ROBOT_DIR = os.path.join(REPO_ROOT, "robot")
AUDIO_FIXED_DIR = os.path.join(ROBOT_DIR, "audio_fixed")
TB3_DIR = os.path.join(REPO_ROOT, "simulation")
DB_PATH = os.path.join(DATA_DIR, "robot_local_store.db")


def ensure_repo_sys_path() -> str:
    """Ensure REPO_ROOT and ROS 2 package roots are importable."""
    candidates = [
        REPO_ROOT,
        TB3_DIR,
        os.path.join(TB3_DIR, "tb3_avoid"),
        os.path.join(TB3_DIR, "scripts"),
        os.path.join(ROBOT_DIR, "src", "lumi_core"),
        os.path.join(REPO_ROOT, "scripts"),
    ]
    for path in reversed(candidates):
        if os.path.isdir(path) and path not in sys.path:
            sys.path.insert(0, path)
    return REPO_ROOT
