#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/auto_backend_qa.py
Permanent Headless Auto-QA CLI for Robot LUMI OS v10.0.

Usage:
    python scripts/auto_backend_qa.py
    python scripts/auto_backend_qa.py --json
    python scripts/auto_backend_qa.py --fast
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from lumi_os.runtime.auto_qa import run_auto_backend_qa


def main() -> int:
    parser = argparse.ArgumentParser(description="Robot LUMI OS v10.0 Headless Backend Auto-QA Runner")
    parser.add_argument("--json", action="store_true", help="Output raw JSON scorecard")
    parser.add_argument("--fast", action="store_true", help="Skip Dataset-100 batch for ultra-fast smoke check")
    args = parser.parse_args()

    report = run_auto_backend_qa(include_dataset_100=not args.fast)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["all_ok"] else 1

    print("=" * 74)
    print(f"ROBOT LUMI OS v10.0 - HEADLESS AUTO-QA REPORT ({report['checked_at']})")
    print("=" * 74)
    for s in report["suites"]:
        badge = "PASS" if s["ok"] else "FAIL"
        print(f"  [{badge}] {s['suite']:<40} {s['passed']:>2}/{s['total']:<2}  ({s['duration_ms']:>6.1f} ms)")
        for fail in s.get("failures") or []:
            print(f"         -> FAILED {fail['case']}: {fail['detail']}")
    print("-" * 74)
    overall = "ALL SUITES PASSED" if report["all_ok"] else "ISSUES DETECTED"
    print(
        f"SUMMARY: {overall} | Suites: {report['suites_passed']}/{report['suites_total']} | "
        f"Checks: {report['checks_passed']}/{report['checks_total']} | Time: {report['duration_ms']:.1f} ms"
    )
    print("=" * 74)
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
