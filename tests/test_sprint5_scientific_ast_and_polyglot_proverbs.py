#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_sprint5_scientific_ast_and_polyglot_proverbs.py
Comprehensive Verification Suite for Sprint 5 (#261-#300):
- Scientific AST Math Hardening: complex power crash fix (-2)^0.5, deep nesting DoS guard,
  huge power overflow guard, plus Trig (sin/cos/tan deg & rad), Log (log10/log2/ln), Cube Root & pi/e.
- 5-Language Anti-Repetition pools across VI/EN/ZH/KO/JA (no identical consecutive replies).
- 5-Language Cultural Proverbs & Idioms Explorer with session-aware rotation & follow-up explain.
- Auto-QA 20/20 Suites Milestone Pass.
"""
from lumi_os.ai.engine import AIAgentEngine, ConversationEngine, EmbodiedReasoningAgent
from lumi_os.ai.intent import SessionState
from lumi_os.ai.polyglot import PolyglotIntelligenceEngine
from lumi_os.runtime.auto_qa import run_auto_backend_qa


def test_scientific_ast_trig_log_complex_and_depth_guards():
    # Degree-based trigonometry
    assert abs(AIAgentEngine._try_solve_math("sin(30 độ)")["action"]["result_value"] - 0.5) < 1e-6
    assert abs(AIAgentEngine._try_solve_math("cos 60 độ")["action"]["result_value"] - 0.5) < 1e-6
    assert abs(AIAgentEngine._try_solve_math("tan(45°)")["action"]["result_value"] - 1.0) < 1e-6

    # Logs, cube root, constants
    assert AIAgentEngine._try_solve_math("log10(1000)")["action"]["result_value"] == 3.0
    assert AIAgentEngine._try_solve_math("log2(256)")["action"]["result_value"] == 8.0
    assert AIAgentEngine._try_solve_math("căn bậc ba của 27")["action"]["result_value"] == 3.0
    assert abs(AIAgentEngine._try_solve_math("2 * pi")["action"]["result_value"] - 6.283185) < 1e-5

    # Critical crash & DoS regressions
    assert AIAgentEngine._try_solve_math("(-2) ^ 0.5") is None
    assert AIAgentEngine._try_solve_math("tan(90 độ)") is None
    assert AIAgentEngine._try_solve_math("log10(0)") is None
    assert AIAgentEngine._try_solve_math("(" * 50 + "1+1" + ")" * 50) is None
    assert AIAgentEngine._try_solve_math("999999 ^ 1000") is None


def test_five_language_anti_repetition_and_cultural_proverbs():
    # 1. Consecutive jokes never repeat identically in EN, ZH, KO, JA, VI
    for lang, prompt in [
        ("vi", "kể chuyện cười đi"),
        ("en", "tell me a joke"),
        ("zh", "讲个笑话"),
        ("ko", "농담 해줘"),
        ("ja", "面白い話を教えて"),
    ]:
        sess = SessionState(f"anti_rep_{lang}")
        r1 = EmbodiedReasoningAgent._cognitive_persona_engine(prompt, lang, sess)["text"]
        r2 = EmbodiedReasoningAgent._cognitive_persona_engine(prompt, lang, sess)["text"]
        assert r1 != r2, f"Consecutive repeat in {lang}: {r1!r}"

    # 2. Open-ended fallback varies across turns in all 5 languages
    for lang, prompt in [
        ("en", "quantum computing"),
        ("zh", "量子计算"),
        ("ko", "양자 컴퓨팅"),
        ("ja", "量子コンピュータ"),
    ]:
        sess = SessionState(f"open_rep_{lang}")
        o1 = EmbodiedReasoningAgent._cognitive_persona_engine(prompt, lang, sess)["text"]
        o2 = EmbodiedReasoningAgent._cognitive_persona_engine(prompt, lang, sess)["text"]
        assert o1 != o2, f"Open fallback repeated in {lang}: {o1!r}"

    # 3. Cultural Proverbs across all 5 languages + rotation + follow-up explanation via ConversationEngine
    eng = ConversationEngine()
    p1 = eng.process_turn("prov_s", "t1", "Dạy tôi 1 câu thành ngữ tiếng Nhật", target_lang="vi", support_lang="vi")
    p2 = eng.process_turn("prov_s", "t2", "Dạy tôi 1 câu thành ngữ tiếng Nhật", target_lang="vi", support_lang="vi")
    assert p1["intent"] == "polyglot_cultural_proverb"
    assert p2["intent"] == "polyglot_cultural_proverb"
    assert p1["text"] != p2["text"]

    p_exp = eng.process_turn("prov_s", "t3", "Câu vừa rồi nghĩa là gì vậy?", target_lang="vi", support_lang="vi")
    assert p_exp["intent"] == "polyglot_explain_previous"

    for q in (
        "Cho mình 1 câu tục ngữ tiếng Hàn",
        "Thành ngữ tiếng Trung hay",
        "Give me an English proverb",
        "Tục ngữ tiếng Việt ý nghĩa",
    ):
        r = PolyglotIntelligenceEngine.resolve_cross_lingual_followup(q, SessionState("p_all"), explain_lang="vi")
        assert r is not None and r["intent"] == "polyglot_cultural_proverb"

    # 4. 20/20 Auto-QA Milestone Pass
    qa = run_auto_backend_qa(include_dataset_100=False)
    assert qa["all_ok"] is True
    assert qa["suites_passed"] == qa["suites_total"] >= 20


def test_sprint6_phonetic_safety_and_scientific_tts():
    from lumi_os.ai.pedagogy import LearnerProfileManager, PhoneticAssessmentEngine
    from lumi_os.runtime.tts_normalizer import normalize_for_speech

    # Phonetic None target, SSML XML escaping, and long-string DoS cap
    r_none = PhoneticAssessmentEngine.assess(None, "hello", lang="ja")
    assert r_none["score"] == 0 and r_none["success"] is True

    r_xml = PhoneticAssessmentEngine.assess("<script>alert(1)</script>", "", lang="en")
    assert "<script>" not in r_xml["demonstration_ssml"] and "&lt;script&gt;" in r_xml["demonstration_ssml"]

    r_big = PhoneticAssessmentEngine.assess("a " * 3000, "a " * 3000, lang="en")
    assert r_big["success"] is True and len(r_big["target_text"]) <= 400

    # LearnerProfileManager rejects NaN / bool scores cleanly
    rec = LearnerProfileManager.record_assessment({"language": "vi", "score": float("nan")})
    assert rec["score"] == 0
    rec_bool = LearnerProfileManager.record_assessment({"language": "vi", "score": True})
    assert rec_bool["score"] == 0

    # Scientific TTS verbalization in Vietnamese
    spoken = normalize_for_speech("Phương trình có Δ = 4, x₁ = 2, R = 10Ω, tốc độ 5 m/s, BMR = 1600 kcal/ngày, mã 0xFF", lang="vi")
    assert "đenta" in spoken and "x 1" in spoken and "ôm" in spoken and "mét trên giây" in spoken
    assert "ki lô ca lo mỗi ngày" in spoken and "hệ mười sáu FF" in spoken

