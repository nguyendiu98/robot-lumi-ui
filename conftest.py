"""Pytest root configuration ensuring consistent import paths across pytest 6/7/8/9+."""
import os
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# Ensure repo root is ALWAYS first so top-level packages (`server`, `tb3_avoid`, `legacy_standalone`)
# are never shadowed by nested module filenames like `legacy_standalone/server.py`.
if ROOT_DIR in sys.path:
    sys.path.remove(ROOT_DIR)
sys.path.insert(0, ROOT_DIR)

for _p in (
    os.path.join(ROOT_DIR, "robot", "src", "lumi_core"),
    os.path.join(ROOT_DIR, "tb3_avoid"),
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(1, _p)
