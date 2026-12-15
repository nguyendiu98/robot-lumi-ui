#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Verification Suite for LUMI Thesis Core v12.0:
1. A* 8-Connected Octile Path Planner + Line-of-Sight Smoothing + DWA Safety Envelope
2. Hybrid RAG Engine (Okapi BM25 + L2 TF-IDF Cosine + Live Document Ingestion + Citations)
3. Academic 5-Language Pronunciation Lab (WER/CER Levenshtein DP + Alignment + Analytics)
4. Reproducible Scientific Evaluation Suite (5x5 Confusion Matrix, RAG MRR, A* & Latency Export)
5. Isolated Live HTTP REST Endpoints & UI Subtab Contract Verification
"""
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from lumi_os.ai import (
    AStarPathPlanner,
    ConversationEngine,
    HybridRAGEngine,
    PronunciationLabEngine,
    format_evaluation_csv,
    format_evaluation_markdown,
    run_scientific_evaluation,
)


def _http_req(port: int, path: str, method: str = "GET", payload=None, timeout: float = 20.0):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    hdrs = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            body = json.loads(raw.decode("utf-8")) if "json" in ctype else raw.decode("utf-8", errors="replace")
            return resp.status, body, ctype
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = raw.decode("utf-8", errors="replace")
        return err.code, body, err.headers.get("Content-Type", "")


# ==============================================================================
# 1. A* PATH PLANNING, LINE-OF-SIGHT SMOOTHING & DWA SAFETY
# ==============================================================================
def test_astar_path_planner_static_dynamic_and_voice(tmp_path):
    p_hpc = AStarPathPlanner.plan("hpc", "origin", "library")
    assert p_hpc["reachable"] is True
    assert p_hpc["metrics"]["smoothed_waypoints"] <= p_hpc["metrics"]["raw_nodes"]
    assert p_hpc["metrics"]["dwa_safety_ok"] is True
    assert p_hpc["metrics"]["path_optimality_ratio"] >= 1.0

    # Dynamic obstacle directly on diagonal triggers safe reroute
    p_dyn = AStarPathPlanner.plan("hpc", "origin", "library", dynamic_obstacles=[{"x": 1.6, "y": 1.5, "r": 0.60}])
    assert p_dyn["reachable"] is True
    assert p_dyn["metrics"]["dwa_safety_ok"] is True

    # Vietnam Heritage world
    p_vn = AStarPathPlanner.plan("vietnam", "hoi_an", "ho_guom")
    assert p_vn["reachable"] is True
    assert p_vn["world"] == "vietnam"

    # Voice command integration in ConversationEngine
    eng = ConversationEngine(signature_db_path=str(tmp_path / "astar.db"))
    r_v = eng.process_turn("s_astar", "t1", "Tìm đường A* từ sảnh chính tới thư viện", target_lang="vi")
    assert r_v["intent"] == "astar_path_planned"
    assert "A*" in r_v["text"] and r_v.get("sim3d_action", {}).get("type") == "nav_goal"


# ==============================================================================
# 2. HYBRID BM25 + TF-IDF COSINE RAG & LIVE DOCUMENT INGESTION
# ==============================================================================
def test_hybrid_rag_bm25_cosine_ingest_security_and_citations(tmp_path):
    db_file = str(tmp_path / "rag.db")
    rag = HybridRAGEngine(db_path=db_file)

    # Seed KB search returns ranked citations with BM25 + Cosine scores
    res_kb = rag.search("Phòng Đào tạo A2-102 ở đâu?", top_k=3)
    assert res_kb["corpus_size"] >= 40
    assert len(res_kb["results"]) >= 1
    top = res_kb["results"][0]
    assert 0.0 <= top["bm25_score"] <= 1.0
    assert 0.0 <= top["cosine_score"] <= 1.0
    assert top["hybrid_score"] > 0.3

    # Live ingest custom thesis document
    ing = rag.ingest_document(
        "Lịch Bảo vệ Đồ án Kỹ thuật Robot 2026",
        "Hội đồng chấm đồ án tốt nghiệp ngành Robotics diễn ra tại Hội trường B5-301 vào ngày 20 tháng 12 lúc 8 giờ sáng.",
        category="thesis",
        lang="vi",
    )
    assert ing["chunks_created"] >= 1

    # Secret & XSS blocked cleanly
    with pytest.raises(PermissionError):
        rag.ingest_document("Leak", "api_key = sk-supersecret1234567890abcdef1234")
    with pytest.raises(PermissionError):
        rag.ingest_document("XSS", "<script>alert(1)</script> nội dung độc hại")

    # ConversationEngine cites uploaded document immediately
    eng = ConversationEngine(signature_db_path=db_file)
    r_ans = eng.process_turn("s_rag", "t1", "Hội đồng chấm đồ án Robotics diễn ra ở hội trường nào?", target_lang="vi")
    assert r_ans["intent"] == "hybrid_rag_grounded_answer"
    assert "B5-301" in r_ans["text"]
    assert r_ans["action"]["type"] == "HYBRID_RAG_CITATIONS"

    # Delete custom document cleanly
    docs = rag.list_custom_documents()
    assert len(docs) == 1
    removed = rag.delete_custom_document(doc_id=docs[0]["first_id"])
    assert removed >= 1
    assert rag.list_custom_documents() == []


# ==============================================================================
# 3. ACADEMIC 5-LANGUAGE PRONUNCIATION LAB (WER / CER / ALIGNMENT / ANALYTICS)
# ==============================================================================
def test_pronunciation_lab_wer_cer_multilingual_and_analytics(tmp_path):
    lab = PronunciationLabEngine(db_path=str(tmp_path / "pron.db"))

    # English deletion + dental fricative tip
    r_en = lab.evaluate("Think thirty thrilling thoughts", "Tink thirty thoughts", lang="en", duration_ms=2400)
    assert r_en["success"] is True
    assert r_en["counts"]["substitutions"] == 1
    assert r_en["counts"]["deletions"] == 1
    assert r_en["fluency_wpm"] > 0
    assert any("/θ/" in tip for tip in r_en["phonetic_tips"])

    # Japanese character-level CER/WER
    r_ja = lab.evaluate("こんにちは、図書館はどこですか", "こんにちは、図書館はどこですか", lang="ja")
    assert r_ja["overall_score"] == 100.0 and r_ja["wer"] == 0.0 and r_ja["cer"] == 0.0

    # Analytics summary persisted across languages
    an = lab.get_analytics()
    assert an["total_sessions"] == 2
    assert len(an["by_language"]) == 2


# ==============================================================================
# 4. SCIENTIFIC EVALUATION SUITE (5x5 CONFUSION MATRIX, RAG MRR, A*, LATENCY)
# ==============================================================================
def test_scientific_evaluation_metrics_and_exports():
    rep = run_scientific_evaluation()
    assert rep["success"] is True
    assert rep["language_detection"]["accuracy_pct"] >= 92.0
    assert rep["language_detection"]["macro_f1"] >= 0.90
    assert rep["hybrid_rag"]["recall_at_3_pct"] >= 80.0
    assert rep["hybrid_rag"]["mrr"] >= 0.70
    assert rep["astar_navigation"]["reachability_pct"] == 100.0
    assert rep["astar_navigation"]["dwa_safety_pass_pct"] == 100.0
    assert rep["pipeline_latency"]["success_rate_pct"] == 100.0
    assert rep["pipeline_latency"]["p50_ms"] >= 0.0

    md = format_evaluation_markdown(rep)
    assert "## 1. Độ chính xác Nhận diện 5 Ngôn ngữ" in md
    assert "| **VI** |" in md and "| **JA** |" in md
    assert "Mean Reciprocal Rank (MRR)" in md

    csv_txt = format_evaluation_csv(rep)
    assert "category,metric,value,unit" in csv_txt
    assert "language_detection,accuracy" in csv_txt


# ==============================================================================
# 5. ISOLATED LIVE HTTP SERVER INTEGRATION FOR ALL v12 ENDPOINTS
# ==============================================================================
def test_v12_thesis_http_endpoints_isolated(tmp_path):
    import lumi_os.server.app as srv_app
    from lumi_os.runtime import RobotFlightRecorder

    db_file = str(tmp_path / "http_v12.db")
    ce = srv_app.CONVERSATION_ENGINE
    orig = (
        ce.rag_engine,
        ce.pronunciation_lab,
        ce.flight_recorder,
        getattr(ce, "_isolated_signature_db", False),
        srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered,
    )
    ce.rag_engine = HybridRAGEngine(db_path=db_file)
    ce.pronunciation_lab = PronunciationLabEngine(db_path=db_file)
    ce.flight_recorder = RobotFlightRecorder(db_path=db_file)
    ce._isolated_signature_db = True
    srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered = False

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv_app.Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()

    try:
        # 1. GET /api/planner/map & POST /api/planner/astar + E-STOP 409
        st, body, _ = _http_req(port, "/api/planner/map?world=hpc")
        assert st == 200 and len(body["map"]["stations"]) >= 5

        st, plan, _ = _http_req(port, "/api/planner/astar", "POST", {
            "world": "hpc", "start": "origin", "goal": "hall",
            "dynamic_obstacles": [{"x": 1.2, "y": -1.2, "r": 0.45}],
        })
        assert st == 200 and plan["reachable"] is True and len(plan["waypoints"]) >= 2

        srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered = True
        st_blk, blk, _ = _http_req(port, "/api/planner/astar", "POST", {"world": "hpc", "start": "origin", "goal": "hall", "dispatch_3d": True})
        assert st_blk == 409 and blk["error"]["code"] == "E_ESTOP_LOCKED"
        srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered = False

        # 2. RAG ingest -> query -> stats -> delete
        st, ing, _ = _http_req(port, "/api/rag/ingest", "POST", {
            "title": "Quy chế Thực tập Doanh nghiệp 2026",
            "content": "Sinh viên năm cuối thực tập tối thiểu 12 tuần và nộp báo cáo tại Khoa CNTT phòng C1-204.",
        })
        assert st == 200 and ing["success"] is True

        st, qr, _ = _http_req(port, "/api/rag/query", "POST", {"query": "nộp báo cáo thực tập phòng nào?", "top_k": 3})
        assert st == 200 and any("C1-204" in h["content"] for h in qr["results"])

        st, stats, _ = _http_req(port, "/api/rag/stats")
        assert st == 200 and stats["stats"]["custom_documents"] == 1
        assert "embedding_model" in stats["stats"] and "qdrant_mode" in stats["stats"]
        doc_id = stats["documents"][0]["first_id"]

        st, reidx, _ = _http_req(port, "/api/rag/reindex", "POST", {"force": False})
        assert st == 200 and reidx["success"] is True and reidx["sync"]["corpus_size"] >= 40

        st, d_res, _ = _http_req(port, f"/api/rag/documents?id={doc_id}", "DELETE")
        assert st == 200 and d_res["deleted_chunks"] >= 1

        # 3. Pronunciation evaluate -> analytics
        st, pev, _ = _http_req(port, "/api/pronunciation/evaluate", "POST", {
            "target_text": "She sells seashells by the seashore",
            "spoken_text": "She sells seashells by seashore",
            "lang": "en",
        })
        assert st == 200 and "wer_pct" in pev and "cer_pct" in pev and isinstance(pev["alignment"], list)

        st, pan, _ = _http_req(port, "/api/pronunciation/analytics")
        assert st == 200 and pan["analytics"]["total_sessions"] == 1

        # 4. Scientific Evaluation JSON + Markdown + CSV
        st, ev_j, _ = _http_req(port, "/api/evaluation/run?format=json")
        assert st == 200 and ev_j["language_detection"]["accuracy_pct"] >= 92.0

        st, ev_md, ct_md = _http_req(port, "/api/evaluation/run?format=md")
        assert st == 200 and "markdown" in ct_md and "Confusion Matrix 5x5" in ev_md

        st, ev_csv, ct_csv = _http_req(port, "/api/evaluation/run?format=csv")
        assert st == 200 and "csv" in ct_csv and "hybrid_rag,mrr" in ev_csv
    finally:
        httpd.shutdown()
        httpd.server_close()
        (
            ce.rag_engine,
            ce.pronunciation_lab,
            ce.flight_recorder,
            ce._isolated_signature_db,
            srv_app.GLOBAL_ROBOT_ARBITER.estop_triggered,
        ) = orig


# ==============================================================================
# 6. UI CONTRACT CHECK FOR FOCUSED "THUẬT TOÁN & THỰC NGHIỆM" SUBTAB
# ==============================================================================
def test_research_lab_ui_subtab_present_and_hidden_by_default():
    html_path = os.path.join(REPO_ROOT, "web", "dialogue_1on1.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()
    assert 'data-subtab="research"' in html
    assert 'data-subpane="research" hidden' in html
    for elem_id in (
        "resAstarMapWrap",
        "resAstarPlanBtn",
        "resRagQueryInput",
        "resRagIngestBtn",
        "resPronEvalBtn",
        "resEvalRunBtn",
        "resEvalMdBtn",
        "resEvalCsvBtn",
    ):
        assert f'id="{elem_id}"' in html


# ==============================================================================
# 7. QDRANT VECTOR + SEMANTIC RRF RETRIEVAL & LLM CONTEXT INJECTION
# ==============================================================================
def test_hybrid_rag_vector_semantic_qdrant_and_llm_context_injection(tmp_path):
    from lumi_os.ai.engine import EmbodiedReasoningAgent
    from lumi_os.ai.hybrid_rag import HAS_QDRANT

    def _semantic_embed(texts, _task_type):
        out = []
        for t in texts:
            low = t.lower()
            if any(w in low for w in ("nộp tiền", "lệ phí", "tài chính", "học phí", "tuition", "bảo vệ luận án")):
                out.append([0.98, 0.15, 0.02, 0.01])
            elif any(w in low for w in ("y tế", "bác sĩ", "khám bệnh")):
                out.append([0.05, 0.96, 0.10, 0.02])
            else:
                out.append([0.02, 0.05, 0.99, 0.02])
        return out

    db_file = str(tmp_path / "rag_vec.db")
    rag = HybridRAGEngine(db_path=db_file, embed_fn=_semantic_embed, embed_dim=4)
    try:
        ing = rag.ingest_document(
            "Quy định Tài chính Học kỳ Mới",
            "Sinh viên đóng lệ phí và kiểm tra công nợ tại Quầy Tài chính Tòa A1-108 trước ngày 15 hàng tháng.",
            category="finance",
            lang="vi",
        )
        assert ing["chunks_created"] == 1
        assert ing["vectors_indexed"] >= 1

        # Query has ZERO lexical overlap ("nộp tiền học" vs "đóng lệ phí... Quầy Tài chính")
        res = rag.search("chỗ nộp tiền học ở phòng nào?", top_k=3, lang_hint="vi", min_score=0.20)
        assert res["vector_hits"] >= 1
        if HAS_QDRANT:
            assert res["qdrant_active"] is True
            assert res["vector_backend"] == "qdrant_local"
        assert any("A1-108" in h["content"] for h in res["results"])
        assert res["results"][0]["vector_score"] > 0.5

        # LLM RAG context injection pulls uploaded doc & keeps #48 anti-hijack guard intact
        ctx = EmbodiedReasoningAgent._retrieve_campus_rag_context(
            "chỗ nộp tiền học ở phòng nào?", rag_engine=rag, lang="vi"
        )
        assert "A1-108" in ctx

        ctx_sw = EmbodiedReasoningAgent._retrieve_campus_rag_context(
            "thư viện Python pandas dùng làm gì?", rag_engine=rag, lang="vi"
        )
        assert "Tòa nhà Thư viện" not in ctx_sw
    finally:
        rag.close()
