#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/scientific_eval.py
LUMI THESIS CORE v12.0 — Reproducible Scientific Evaluation Engine (Thesis Chapter 4 Metrics):
  1. 5x5 Language Detection Confusion Matrix + Precision / Recall / Macro-F1
  2. Hybrid RAG Retrieval Quality (Recall@1, Recall@3, Mean Reciprocal Rank - MRR)
  3. A* Path Planning Benchmark (Reachability, Optimality Ratio, Smoothing Reduction, DWA Safety)
  4. End-to-End NLU Pipeline Latency Distribution (Min / P50 / Mean / P95 / P99 / Max ms)
  5. Direct Export to Academic Markdown Tables & CSV for Thesis Documentation
"""
from __future__ import annotations

import csv
import io
import os
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from lumi_os.ai.hybrid_rag import HybridRAGEngine
from lumi_os.ai.language import detect_language
from lumi_os.ai.path_planner import AStarPathPlanner

_EVAL_ENGINE_LOCK = threading.Lock()
_EVAL_CONV_ENGINE = None
_EVAL_RAG_ENGINE = None
_EVAL_CACHE = {"ts": 0.0, "report": None}


def _get_eval_rag_engine() -> HybridRAGEngine:
    global _EVAL_RAG_ENGINE
    with _EVAL_ENGINE_LOCK:
        if _EVAL_RAG_ENGINE is None:
            eval_dir = os.path.join(tempfile.gettempdir(), "lumi_eval_cache")
            os.makedirs(eval_dir, exist_ok=True)
            _EVAL_RAG_ENGINE = HybridRAGEngine(db_path=os.path.join(eval_dir, "eval_rag_cache.db"))
        return _EVAL_RAG_ENGINE


def _get_eval_conv_engine():
    global _EVAL_CONV_ENGINE
    with _EVAL_ENGINE_LOCK:
        if _EVAL_CONV_ENGINE is None:
            from lumi_os.ai.engine import ConversationEngine
            eval_dir = os.path.join(tempfile.gettempdir(), "lumi_eval_cache")
            os.makedirs(eval_dir, exist_ok=True)
            _EVAL_CONV_ENGINE = ConversationEngine(signature_db_path=os.path.join(eval_dir, "eval_lat_cache.db"))
        return _EVAL_CONV_ENGINE

VN_TZ = timezone(timedelta(hours=7))
LANGS = ("vi", "en", "zh", "ko", "ja")

# Balanced 25-utterance multilingual evaluation set (5 per language)
LANG_EVAL_DATASET = [
    ("vi", "Phòng Đào tạo A2-102 nằm ở tầng mấy vậy?"),
    ("vi", "Thư viện trung tâm trường mở cửa lúc mấy giờ?"),
    ("vi", "Hãy giúp mình tính phân tử khối của H2SO4 nhé"),
    ("vi", "Hôm nay là thứ mấy và thời tiết Hà Nội ra sao?"),
    ("vi", "Mình muốn đăng ký tín chỉ và xem lịch thi cuối kỳ"),
    ("en", "Where is the Central Library located on campus?"),
    ("en", "Could you please explain how differential drive kinematics work?"),
    ("en", "What time does the student cafeteria open today?"),
    ("en", "Help me calculate the resistor value for a 5V LED circuit"),
    ("en", "Can you teach me a polite greeting for international guests?"),
    ("zh", "请问中心图书馆在几楼，什么时候开放？"),
    ("zh", "我想了解一下河内理工专科学校的计算机专业"),
    ("zh", "教务处办公室怎么走？请带我过去"),
    ("zh", "今天的天气怎么样，下周有考试吗？"),
    ("zh", "热烈欢迎各位专家来访校园参观"),
    ("ko", "실례지만 중앙 도서관은 몇 층에 있나요?"),
    ("ko", "교무처 A2-102호로 가는 길을 안내해 주세요"),
    ("ko", "이번 학기 등록금 납부 마감일이 언제인가요?"),
    ("ko", "하노이 폴리테크닉 대학에 오신 것을 환영합니다"),
    ("ko", "오늘 날씨가 어떻고 학생 식당은 어디에 있나요?"),
    ("ja", "すみません、中央図書館は何階にありますか？"),
    ("ja", "教務課のオフィスへの行き方を教えてください"),
    ("ja", "学生食堂は何時から何時まで営業していますか？"),
    ("ja", "ハノイ工科専門学校へようこそお越しくださいました"),
    ("ja", "ロボットの自律ナビゲーションの仕組みを説明してください"),
]

# Grounded HPC RAG evaluation benchmark (query -> expected substring in relevant KB doc)
RAG_EVAL_DATASET = [
    ("Phòng Đào tạo A2-102 ở đâu?", ("a2-102", "đào tạo")),
    ("Thư viện trung tâm mở cửa giờ nào?", ("thư viện", "sách")),
    ("Mật khẩu Wi-Fi khách của trường là gì?", ("wi-fi", "wifi")),
    ("Phòng Công tác sinh viên A2-208 hỗ trợ gì?", ("a2-208", "công tác sinh viên")),
    ("Nhà ăn Canteen sinh viên nằm ở đâu?", ("canteen", "nhà ăn")),
    ("Ký túc xá sinh viên HPC đăng ký thế nào?", ("ký túc xá", "ktx")),
    ("Phòng Y tế khám chữa bệnh ở tòa nào?", ("y tế", "bệnh xá")),
    ("Hội trường lớn A nằm ở khu vực nào?", ("hội trường",)),
    ("Phòng Lab AI Robotics nghiên cứu gì?", ("lab", "robot")),
    ("Quy định đóng học phí và học bổng sinh viên", ("học phí", "học bổng")),
    ("Thủ tục đăng ký tín chỉ và lịch thi", ("tín chỉ", "lịch thi")),
    ("Chuẩn đầu ra ngoại ngữ TOEIC xét tốt nghiệp", ("chuẩn đầu ra", "tốt nghiệp", "toeic")),
]

# 8 A* Path Planning routes (static + dynamic obstacle avoidance)
ASTAR_EVAL_CASES = [
    ("hpc", "origin", "library", []),
    ("hpc", "origin", "academic", []),
    ("hpc", "academic", "hall", []),
    ("hpc", "canteen", "lab_ai", [{"x": 0.0, "y": -0.5, "r": 0.50}]),
    ("hpc", "origin", "dormitory", [{"x": 0.0, "y": 1.8, "r": 0.55}]),
    ("vietnam", "origin", "khue_van_cac", []),
    ("vietnam", "hoi_an", "ho_guom", [{"x": 0.0, "y": 0.0, "r": 0.45}]),
    ("vietnam", "bia_tien_si", "ngo_mon_hue", [{"x": 1.4, "y": 1.2, "r": 0.45}]),
]

# 15 representative end-to-end NLU prompts for latency distribution
LATENCY_EVAL_PROMPTS = [
    ("vi", "Phòng Đào tạo A2-102 ở đâu?"),
    ("vi", "Hôm nay là ngày mấy thứ mấy?"),
    ("vi", "Tính 25 * 48 + 120"),
    ("vi", "Đổi 100 km sang dặm"),
    ("vi", "Tính phân tử khối của H2SO4"),
    ("vi", "Động học robot vi sai v=0.2 w=0.5"),
    ("vi", "Mã màu điện trở nâu đen đỏ vàng kim"),
    ("vi", "Tìm đường A* từ sảnh chính tới thư viện"),
    ("vi", "Dạy tôi 1 câu tiếng Hàn"),
    ("en", "Where is the Central Library?"),
    ("en", "Fix grammar: I am agree with you"),
    ("zh", "你好，图书馆在哪里？"),
    ("ko", "안녕하세요, 도서관이 어디에 있나요?"),
    ("ja", "こんにちは、図書館はどこですか？"),
    ("vi", "Mình cảm thấy hơi mệt mỏi và áp lực"),
]


def _percentile(sorted_vals: List[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return round(sorted_vals[idx], 2)


def evaluate_language_confusion_matrix() -> Dict[str, Any]:
    matrix: Dict[str, Dict[str, int]] = {t: {p: 0 for p in LANGS} for t in LANGS}
    correct = 0
    for truth, text in LANG_EVAL_DATASET:
        pred = detect_language(text)
        if pred not in LANGS:
            pred = "vi"
        matrix[truth][pred] += 1
        if pred == truth:
            correct += 1

    per_class: Dict[str, Dict[str, float]] = {}
    f1_vals: List[float] = []
    for l in LANGS:
        tp = matrix[l][l]
        fp = sum(matrix[other][l] for other in LANGS if other != l)
        fn = sum(matrix[l][other] for other in LANGS if other != l)
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        f1_vals.append(f1)
        per_class[l] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    total = len(LANG_EVAL_DATASET)
    return {
        "total_samples": total,
        "correct": correct,
        "accuracy_pct": round((correct / max(1, total)) * 100.0, 2),
        "macro_f1": round(sum(f1_vals) / max(1, len(f1_vals)), 4),
        "labels": list(LANGS),
        "matrix": matrix,
        "per_class": per_class,
    }


def evaluate_hybrid_rag(rag_engine: Optional[HybridRAGEngine] = None) -> Dict[str, Any]:
    eng = rag_engine or _get_eval_rag_engine()
    r1_hits = 0
    r3_hits = 0
    rr_sum = 0.0
    latencies: List[float] = []
    details: List[Dict[str, Any]] = []

    for q, expected_terms in RAG_EVAL_DATASET:
        res = eng.search(q, top_k=3, lang_hint="vi", min_score=0.01)
        latencies.append(float(res.get("retrieval_ms", 0.0)))
        hits = res.get("results") or []
        rank_found = 0
        for idx, h in enumerate(hits, start=1):
            blob = (str(h.get("title", "")) + " " + str(h.get("content", ""))).lower()
            if any(term.lower() in blob for term in expected_terms):
                rank_found = idx
                break
        if rank_found == 1:
            r1_hits += 1
        if 1 <= rank_found <= 3:
            r3_hits += 1
            rr_sum += 1.0 / rank_found
        details.append({
            "query": q,
            "rank": rank_found,
            "top1_id": hits[0]["citation_id"] if hits else None,
            "top1_score": hits[0]["hybrid_score"] if hits else 0.0,
        })

    n = len(RAG_EVAL_DATASET)
    return {
        "total_queries": n,
        "corpus_size": eng.get_corpus_stats()["total_chunks"],
        "recall_at_1_pct": round((r1_hits / max(1, n)) * 100.0, 2),
        "recall_at_3_pct": round((r3_hits / max(1, n)) * 100.0, 2),
        "mrr": round(rr_sum / max(1, n), 4),
        "mean_retrieval_ms": round(sum(latencies) / max(1, len(latencies)), 2),
        "details": details,
    }


def evaluate_astar_planner() -> Dict[str, Any]:
    reachable = 0
    safety_ok = 0
    opt_ratios: List[float] = []
    smooth_reds: List[float] = []
    plan_times: List[float] = []
    routes: List[Dict[str, Any]] = []

    for wid, st, gl, obs in ASTAR_EVAL_CASES:
        res = AStarPathPlanner.plan(world_id=wid, start=st, goal=gl, dynamic_obstacles=obs)
        if res.get("reachable"):
            reachable += 1
            met = res["metrics"]
            if met.get("dwa_safety_ok"):
                safety_ok += 1
            opt_ratios.append(float(met["path_optimality_ratio"]))
            smooth_reds.append(float(met["smoothing_reduction_pct"]))
            plan_times.append(float(met["planning_time_ms"]))
            routes.append({
                "world": wid,
                "route": f"{st} -> {gl}",
                "dynamic_obstacles": len(obs),
                "smoothed_m": met["smoothed_length_m"],
                "optimality_ratio": met["path_optimality_ratio"],
                "nodes_expanded": met["nodes_expanded"],
                "planning_ms": met["planning_time_ms"],
                "dwa_safe": met["dwa_safety_ok"],
            })

    n = len(ASTAR_EVAL_CASES)
    return {
        "total_routes": n,
        "reachability_pct": round((reachable / max(1, n)) * 100.0, 2),
        "dwa_safety_pass_pct": round((safety_ok / max(1, n)) * 100.0, 2),
        "mean_optimality_ratio": round(sum(opt_ratios) / max(1, len(opt_ratios)), 3),
        "mean_smoothing_reduction_pct": round(sum(smooth_reds) / max(1, len(smooth_reds)), 1),
        "mean_planning_ms": round(sum(plan_times) / max(1, len(plan_times)), 2),
        "routes": routes,
    }


def evaluate_pipeline_latency() -> Dict[str, Any]:
    eng = _get_eval_conv_engine()
    times: List[float] = []
    ok_cnt = 0
    for idx, (lang, text) in enumerate(LATENCY_EVAL_PROMPTS):
        t0 = time.perf_counter()
        out = eng.process_turn(f"bench_eval_lat_{idx}", f"bench_t_{idx}", text, target_lang=lang, support_lang=lang)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        times.append(dt_ms)
        if out and (out.get("text") or "").strip():
            ok_cnt += 1

    st = sorted(times)
    total_s = sum(st) / 1000.0
    return {
        "total_turns": len(st),
        "success_rate_pct": round((ok_cnt / max(1, len(st))) * 100.0, 2),
        "min_ms": round(st[0], 2) if st else 0.0,
        "p50_ms": _percentile(st, 50),
        "mean_ms": round(sum(st) / max(1, len(st)), 2),
        "p95_ms": _percentile(st, 95),
        "p99_ms": _percentile(st, 99),
        "max_ms": round(st[-1], 2) if st else 0.0,
        "throughput_tps": round(len(st) / max(0.001, total_s), 1),
    }


def run_scientific_evaluation(force_refresh: bool = False) -> Dict[str, Any]:
    now = time.monotonic()
    with _EVAL_ENGINE_LOCK:
        if not force_refresh and _EVAL_CACHE["report"] is not None and (now - _EVAL_CACHE["ts"]) < 60.0:
            return dict(_EVAL_CACHE["report"])

    t0 = time.perf_counter()
    lang_eval = evaluate_language_confusion_matrix()
    rag_eval = evaluate_hybrid_rag()
    astar_eval = evaluate_astar_planner()
    lat_eval = evaluate_pipeline_latency()
    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    report = {
        "success": True,
        "evaluated_at": datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S+07:00"),
        "total_benchmark_ms": total_ms,
        "language_detection": lang_eval,
        "hybrid_rag": rag_eval,
        "astar_navigation": astar_eval,
        "pipeline_latency": lat_eval,
    }
    with _EVAL_ENGINE_LOCK:
        _EVAL_CACHE["ts"] = time.monotonic()
        _EVAL_CACHE["report"] = report
    return dict(report)


def format_evaluation_markdown(report: Dict[str, Any]) -> str:
    ld = report["language_detection"]
    rg = report["hybrid_rag"]
    ap = report["astar_navigation"]
    lt = report["pipeline_latency"]

    lines = [
        "# Báo cáo Thực nghiệm & Đánh giá Khoa học — Robot LUMI Autonomous OS",
        f"- Thời điểm đo kiểm: `{report['evaluated_at']}`",
        f"- Tổng thời gian chạy thực nghiệm: `{report['total_benchmark_ms']} ms`",
        "",
        "## 1. Độ chính xác Nhận diện 5 Ngôn ngữ (Confusion Matrix 5x5)",
        f"- Độ chính xác tổng thể (Accuracy): **{ld['accuracy_pct']}%** ({ld['correct']}/{ld['total_samples']})",
        f"- Macro-F1: **{ld['macro_f1']}**",
        "",
        "| Thực tế \\ Dự đoán | VI | EN | ZH | KO | JA | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for l in LANGS:
        row = ld["matrix"][l]
        pc = ld["per_class"][l]
        lines.append(
            f"| **{l.upper()}** | {row['vi']} | {row['en']} | {row['zh']} | {row['ko']} | {row['ja']} | "
            f"{pc['precision']:.2f} | {pc['recall']:.2f} | {pc['f1']:.2f} |"
        )

    lines.extend([
        "",
        "## 2. Hiệu năng Truy xuất Tri thức Lai (Hybrid BM25 + TF-IDF Cosine RAG)",
        "| Chỉ số đánh giá | Giá trị đo thực tế |",
        "|---|---:|",
        f"| Quy mô kho tri thức (chunks) | {rg['corpus_size']} |",
        f"| Số truy vấn kiểm định | {rg['total_queries']} |",
        f"| Recall@1 (Top-1 chính xác) | **{rg['recall_at_1_pct']}%** |",
        f"| Recall@3 (Top-3 chính xác) | **{rg['recall_at_3_pct']}%** |",
        f"| Mean Reciprocal Rank (MRR) | **{rg['mrr']}** |",
        f"| Độ trễ truy xuất trung bình | {rg['mean_retrieval_ms']} ms |",
        "",
        "## 3. Hiệu năng Thuật toán Lập kế hoạch Đường đi A* & An toàn DWA",
        "| Chỉ số Robot Điều hướng | Giá trị đo thực tế |",
        "|---|---:|",
        f"| Số kịch bản tuyến đường (tĩnh + vật cản động) | {ap['total_routes']} |",
        f"| Tỷ lệ tìm thấy đường khả thi | **{ap['reachability_pct']}%** |",
        f"| Tỷ lệ đạt khoảng phanh an toàn DWA | **{ap['dwa_safety_pass_pct']}%** |",
        f"| Tỷ số tối ưu quãng đường (Smoothed / Euclidean) | {ap['mean_optimality_ratio']}x |",
        f"| Mức rút gọn nút sau Line-of-Sight Smoothing | {ap['mean_smoothing_reduction_pct']}% |",
        f"| Thời gian hoạch định trung bình | {ap['mean_planning_ms']} ms |",
        "",
        "## 4. Phân bố Độ trễ Xử lý Hội thoại Đầu-Cuối (End-to-End NLU Pipeline)",
        "| Min (ms) | P50 (ms) | Mean (ms) | P95 (ms) | P99 (ms) | Max (ms) | Throughput (turns/s) |",
        "|---:|---:|---:|---:|---:|---:|---:|",
        f"| {lt['min_ms']} | {lt['p50_ms']} | {lt['mean_ms']} | {lt['p95_ms']} | {lt['p99_ms']} | {lt['max_ms']} | {lt['throughput_tps']} |",
    ])
    return "\n".join(lines)


def format_evaluation_csv(report: Dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["category", "metric", "value", "unit"])
    ld = report["language_detection"]
    rg = report["hybrid_rag"]
    ap = report["astar_navigation"]
    lt = report["pipeline_latency"]
    rows = [
        ("language_detection", "accuracy", ld["accuracy_pct"], "pct"),
        ("language_detection", "macro_f1", ld["macro_f1"], "score"),
        ("hybrid_rag", "recall_at_1", rg["recall_at_1_pct"], "pct"),
        ("hybrid_rag", "recall_at_3", rg["recall_at_3_pct"], "pct"),
        ("hybrid_rag", "mrr", rg["mrr"], "score"),
        ("hybrid_rag", "mean_retrieval_ms", rg["mean_retrieval_ms"], "ms"),
        ("astar_navigation", "reachability", ap["reachability_pct"], "pct"),
        ("astar_navigation", "dwa_safety_pass", ap["dwa_safety_pass_pct"], "pct"),
        ("astar_navigation", "mean_optimality_ratio", ap["mean_optimality_ratio"], "ratio"),
        ("astar_navigation", "mean_smoothing_reduction", ap["mean_smoothing_reduction_pct"], "pct"),
        ("astar_navigation", "mean_planning_ms", ap["mean_planning_ms"], "ms"),
        ("pipeline_latency", "p50_ms", lt["p50_ms"], "ms"),
        ("pipeline_latency", "p95_ms", lt["p95_ms"], "ms"),
        ("pipeline_latency", "p99_ms", lt["p99_ms"], "ms"),
        ("pipeline_latency", "throughput_tps", lt["throughput_tps"], "turns/s"),
    ]
    w.writerows(rows)
    return buf.getvalue()
