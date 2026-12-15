#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/rollback_release.py
Sao luu nong va khoi phuc nguyen tu phien ban on dinh gan nhat (< 60s RTO):
  python3 scripts/rollback_release.py --backup
  python3 scripts/rollback_release.py --list
  python3 scripts/rollback_release.py --latest-good
  python3 scripts/rollback_release.py --restore release_YYYYMMDD_HHMMSS
"""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import time
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_ROOT = os.path.join(ROOT_DIR, "data", "backups")

SNAPSHOT_FILES = [
    ("db", os.path.join("data", "robot_local_store.db")),
    ("kb", os.path.join("data", "kb_seed.csv")),
    ("tuning", os.path.join("config", "runtime_tuning.json")),
    ("audio_params", os.path.join("config", "audio_params.json")),
    ("lexicon", os.path.join("data", "tts_lexicon.json")),
]


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_copy(src: str, dst: str):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".rollback_tmp"
    with open(src, "rb") as sf, open(tmp, "wb") as df:
        shutil.copyfileobj(sf, df)
        df.flush()
        os.fsync(df.fileno())
    os.replace(tmp, dst)


def create_snapshot(root_dir: str = ROOT_DIR, backup_root: str = None) -> dict:
    b_root = backup_root or os.path.join(root_dir, "data", "backups")
    os.makedirs(b_root, exist_ok=True)
    snap_name = f"release_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    snap_dir = os.path.join(b_root, snap_name)
    os.makedirs(snap_dir, exist_ok=True)

    manifest = {
        "name": snap_name,
        "created_at": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": {},
    }

    for key, rel in SNAPSHOT_FILES:
        src = os.path.join(root_dir, rel)
        if not os.path.isfile(src):
            continue
        dst_name = os.path.basename(rel)
        dst = os.path.join(snap_dir, dst_name)
        if key == "db":
            with sqlite3.connect(src, timeout=5.0) as src_conn, sqlite3.connect(dst) as dst_conn:
                src_conn.backup(dst_conn)
        else:
            shutil.copy2(src, dst)
        manifest["files"][key] = {
            "rel_path": rel,
            "file_name": dst_name,
            "sha256": _sha256(dst),
            "size_bytes": os.path.getsize(dst),
        }

    manifest_path = os.path.join(snap_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, ensure_ascii=False, indent=2)
    return {"success": True, "snapshot": snap_name, "path": snap_dir, "file_count": len(manifest["files"])}


def list_snapshots(backup_root: str = BACKUP_ROOT) -> list:
    if not os.path.isdir(backup_root):
        return []
    snaps = []
    for entry in sorted(os.listdir(backup_root), reverse=True):
        sdir = os.path.join(backup_root, entry)
        mpath = os.path.join(sdir, "manifest.json")
        if os.path.isdir(sdir) and os.path.isfile(mpath):
            try:
                with open(mpath, "r", encoding="utf-8") as mf:
                    snaps.append(json.load(mf))
            except Exception:
                continue
    return snaps


def restore_snapshot(snap_name: str = None, root_dir: str = ROOT_DIR, backup_root: str = None) -> dict:
    t0 = time.time()
    b_root = backup_root or os.path.join(root_dir, "data", "backups")
    snaps = list_snapshots(b_root)
    if not snaps:
        return {"success": False, "error": "Khong co ban sao luu hop le nao trong data/backups/"}
    target = snaps[0] if not snap_name else next((s for s in snaps if s.get("name") == snap_name), None)
    if not target:
        return {"success": False, "error": f"Khong tim thay ban sao luu: {snap_name}"}

    snap_dir = os.path.join(b_root, target["name"])
    restored = []
    for key, meta in (target.get("files") or {}).items():
        src = os.path.join(snap_dir, meta["file_name"])
        if not os.path.isfile(src):
            return {"success": False, "error": f"Thieu tep trong ban sao luu: {meta['file_name']}"}
        if _sha256(src) != meta.get("sha256"):
            return {"success": False, "error": f"Sai ma bam SHA-256 cua tep: {meta['file_name']}"}

    for key, meta in (target.get("files") or {}).items():
        src = os.path.join(snap_dir, meta["file_name"])
        dst = os.path.join(root_dir, meta["rel_path"])
        _atomic_copy(src, dst)
        restored.append(meta["rel_path"])

    return {
        "success": True,
        "snapshot": target["name"],
        "restored_files": restored,
        "elapsed_ms": round((time.time() - t0) * 1000, 2),
    }


def main():
    parser = argparse.ArgumentParser(description="Robot Lumi Atomic Backup & Rollback Utility")
    parser.add_argument("--backup", action="store_true", help="Tao ban sao luu nong hien tai")
    parser.add_argument("--list", action="store_true", help="Liet ke cac ban sao luu hien co")
    parser.add_argument("--latest-good", action="store_true", help="Khoi phuc ban sao luu gan nhat")
    parser.add_argument("--restore", type=str, default="", help="Khoi phuc theo ten ban sao luu")
    args = parser.parse_args()

    if args.backup:
        res = create_snapshot()
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("success") else 1
    if args.list:
        snaps = list_snapshots()
        print(json.dumps({"count": len(snaps), "snapshots": snaps}, ensure_ascii=False, indent=2))
        return 0
    if args.latest_good or args.restore:
        res = restore_snapshot(snap_name=args.restore or None)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("success") else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
