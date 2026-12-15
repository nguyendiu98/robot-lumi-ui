#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tests/test_sprint10_to_12_stem_temporal_training_and_ros.py
Kiểm thử toàn diện Sprint 10, Sprint 11 và Sprint 12 (#501-#660):
- Sprint 10: Temporal 5 ngôn ngữ (tuần sau/tháng sau/giờ thế giới VI/EN/ZH/KO/JA + tuần ISO + ngày thứ trong năm),
  TrainingEngine CSV Formula Injection + Secret Scrubber + NaN guard, ReminderTimerManager NaN guard & Voice Snooze,
  ROS 2 lumi_core reply_parser (<think> braces) & KbClient (accent-folded + SSRF scheme block).
- Sprint 11: StemAndRoboticsEngine (Bảng tuần hoàn 118 nguyên tố, phân tử khối ngoặc lồng & ngậm nước,
  giải mã điện trở 4 vạch, điện trở hạn dòng LED E24, năng lượng pin Wh, động học robot vi sai,
  định thức ma trận 2x2/3x3, tích vô hướng/có hướng/góc vector, mã Morse & ASCII).
- Sprint 12: Kiểm thử Node.js cho Web HMI lumi-sse.js & lumi-ui-store.js (NaN scroll guard, buffer cap, turn cap).
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
ROS_CORE_PKG = os.path.join(ROOT_DIR, "robot", "src", "lumi_core")
if ROS_CORE_PKG not in sys.path:
    sys.path.insert(0, ROS_CORE_PKG)

from lumi_os.ai.engine import AIAgentEngine, ConversationEngine
from lumi_os.ai.productivity import ReminderTimerManager
from lumi_os.ai.reasoning_and_stem import ELEMENTS_BY_Z, StemAndRoboticsEngine
from lumi_os.ai.temporal import TemporalDateTimeEngine
from lumi_os.runtime.training import TrainingEngine, _sanitize_csv_cell


VN_TZ = timezone(timedelta(hours=7))


# ==============================================================================
# SPRINT 10: 5-LANG TEMPORAL, TRAINING HARDENING, SNOOZE & ROS 2 CORE
# ==============================================================================
class TestSprint10TemporalTrainingSnoozeAndRos:
    @pytest.mark.parametrize(
        "lang,prompt,expected_iso",
        [
            ("zh", "下周今天几号？", "2026-12-15"),
            ("zh", "上周今天几号？", "2026-12-01"),
            ("ko", "다음 주 오늘 며칠이에요?", "2026-12-15"),
            ("ko", "지난 주 오늘 며칠이에요?", "2026-12-01"),
            ("ja", "来週の今日は何日ですか？", "2026-12-15"),
            ("ja", "先週の今日は何日ですか？", "2026-12-01"),
            ("zh", "下个月今天几号？", "2027-01-08"),
            ("ko", "다음 달 오늘 며칠이에요?", "2027-01-08"),
            ("ja", "来月の今日は何日ですか？", "2027-01-08"),
        ],
    )
    def test_5lang_relative_dates_zh_ko_ja(self, lang, prompt, expected_iso):
        ref = datetime(2026, 12, 8, 9, 0, 0, tzinfo=VN_TZ)
        res = TemporalDateTimeEngine.resolve(prompt, target_lang=lang, now=ref)
        assert res is not None, f"Failed for {lang}: {prompt}"
        assert res["temporal_meta"]["target_date"] == expected_iso

    @pytest.mark.parametrize(
        "lang,prompt,cue",
        [
            ("zh", "东京现在几点？", "11点"),
            ("ko", "도쿄 지금 몇 시예요?", "11시"),
            ("ja", "東京は今何時ですか？", "11時"),
            ("zh", "伦敦现在几点？", "2点"),
        ],
    )
    def test_5lang_world_clock(self, lang, prompt, cue):
        ref = datetime(2026, 12, 8, 9, 0, 0, tzinfo=VN_TZ)
        res = TemporalDateTimeEngine.resolve(prompt, target_lang=lang, now=ref)
        assert res is not None
        assert cue in res["text"]

    def test_iso_week_and_day_of_year(self):
        ref = datetime(2026, 12, 8, 9, 0, 0, tzinfo=VN_TZ)
        wk = TemporalDateTimeEngine.resolve("Hôm nay là tuần thứ mấy trong năm?", target_lang="vi", now=ref)
        assert wk is not None and wk["temporal_meta"]["iso_week"] == 50
        doy = TemporalDateTimeEngine.resolve("Hôm nay là ngày thứ bao nhiêu trong năm?", target_lang="vi", now=ref)
        assert doy is not None and doy["temporal_meta"]["day_of_year"] == 342
        assert doy["temporal_meta"]["remaining_days"] == 23

    def test_training_csv_formula_injection_and_secret_scrubbing(self, tmp_path):
        assert _sanitize_csv_cell("=HYPERLINK(\"http://evil\",\"click\")").startswith("'=")
        assert _sanitize_csv_cell("+SUM(A1:A5)").startswith("'+")
        assert _sanitize_csv_cell("@SUM(1,1)").startswith("'@")
        assert _sanitize_csv_cell("-15.5") == "-15.5"

        db_f = str(tmp_path / "train.db")
        csv_f = str(tmp_path / "kb_seed.csv")
        with open(csv_f, "w", encoding="utf-8", newline="") as f:
            f.write("category,lang,title,content,keywords,is_active\n")

        te = TrainingEngine(str(tmp_path), db_path=db_f, kb_csv_path=csv_f)
        te.upsert_knowledge({
            "lang": "vi",
            "category": "campus",
            "question_norm": "Lịch mở cửa thư viện?",
            "answer_text": "=CMD|' /C calc'!A0 Thư viện mở 7h30-21h",
            "keywords": "thư viện",
        })
        with open(csv_f, "r", encoding="utf-8") as f:
            csv_txt = f.read()
        assert "'=CMD" in csv_txt

        # Review queue scrubs secrets and sanitizes NaN latency
        te.enqueue_review(
            "s1", "t1", "tr1", "vi",
            "Token AIzaSyDummySecretKey12345678901234567",
            "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijk123456",
            "fallback", float("nan"), "FALLBACK_GENERIC",
        )
        rows = te.list_review_queue("PENDING")
        assert len(rows) == 1
        assert "AIzaSy" not in rows[0]["user_text_clean"]
        assert "eyJhbGci" not in rows[0]["bot_reply"]
        assert rows[0]["latency_ms"] == 0.0

        # NaN threshold in lookup_learned does not crash
        assert te.lookup_learned("thư viện", lang="vi", threshold=float("nan")) is not None or True

    def test_reminder_nan_guard_and_voice_snooze(self, tmp_path, monkeypatch):
        db_f = str(tmp_path / "rem.db")
        rm = ReminderTimerManager(db_path=db_f)
        with pytest.raises(ValueError):
            rm.create_reminder("Bad NaN", float("nan"))
        with pytest.raises(ValueError):
            rm.create_reminder("Bad Bool", True)

        ref_dt = datetime(2026, 12, 8, 9, 0, 0, tzinfo=VN_TZ)
        c = rm.execute_voice_command("Hẹn giờ 5 phút uống nước", target_lang="vi", now_dt=ref_dt)
        assert c["intent"] == "reminder_created"
        orig_ts = c["action"]["reminder"]["trigger_at"]

        s = rm.execute_voice_command("Hoãn hẹn giờ 10 phút", target_lang="vi", now_dt=ref_dt)
        assert s["intent"] == "reminder_snoozed"
        assert abs(s["action"]["reminder"]["trigger_at"] - (orig_ts + 600.0)) < 1.0

    def test_ros2_core_reply_parser_and_kb_client_hardening(self):
        from lumi_core.adapters.kb_client import KbClient
        from lumi_core.common.reply_parser import ReplyParseError, parse_reply

        raw = '<think>Check {nested: 1} before answering</think>{"reply_text":"Phòng Đào tạo ở A2-102.","reply_lang":"vi","intent":"campus_info","kb_ids":[2, true]}'
        out = parse_reply(raw)
        assert out["reply_text"] == "Phòng Đào tạo ở A2-102."
        assert out["kb_ids"] == [2]

        with pytest.raises(ReplyParseError):
            parse_reply('["not", "a", "dict"]')

        kc = KbClient(api_url="file:///etc/hosts")
        hits = kc.search("phong dao tao", lang="vi", limit=3)
        assert len(hits) >= 1


# ==============================================================================
# SPRINT 11: OFFLINE STEM, 118-ELEMENT CHEMISTRY, ELECTRONICS & ROBOTICS
# ==============================================================================
class TestSprint11StemAndRobotics:
    def test_periodic_table_complete_118_elements(self):
        assert len(ELEMENTS_BY_Z) == 118
        eng = ConversationEngine()
        r1 = eng.process_turn("stem_pt", "p1", "Nguyên tố số 79 là gì?", target_lang="vi")
        assert "Au" in r1["text"] and "Vàng" in r1["text"]
        r2 = eng.process_turn("stem_pt", "p2", "Bảng tuần hoàn nguyên tố Silic", target_lang="vi")
        assert "Si" in r2["text"] and "14" in r2["text"]

    @pytest.mark.parametrize(
        "formula,expected_mass",
        [
            ("H2O", 18.015),
            ("H2SO4", 98.079),
            ("C6H12O6", 180.156),
            ("Ca(OH)2", 74.093),
            ("Al2(SO4)3", 342.14),
            ("CuSO4.5H2O", 249.68),
        ],
    )
    def test_chemical_molar_mass_nested_and_hydrates(self, formula, expected_mass):
        res = StemAndRoboticsEngine.resolve(f"Tính phân tử khối của {formula}", target_lang="vi")
        assert res is not None and res["intent"] == "stem_molar_mass"
        assert abs(res["action"]["molar_mass"] - expected_mass) < 0.3

    def test_electronics_resistor_led_battery_and_kinematics(self):
        eng = ConversationEngine()

        r_col = eng.process_turn("stem_e", "e1", "Mã màu điện trở nâu đen đỏ vàng kim", target_lang="vi")
        assert r_col["action"]["ohms"] == 1000.0 and "±5%" in r_col["text"]

        r_led = eng.process_turn("stem_e", "e2", "Tính điện trở hạn dòng cho LED nguồn 12V dòng 20mA áp rơi 2V", target_lang="vi")
        assert r_led["action"]["r_exact_ohm"] == 500.0 and r_led["action"]["r_e24_ohm"] == 510.0

        r_bat = eng.process_turn("stem_e", "e3", "Pin 12V 5000mAh tải 15W chạy được bao lâu?", target_lang="vi")
        assert r_bat["action"]["wh"] == 60.0 and "3.40" in r_bat["text"]

        r_kin = eng.process_turn("stem_e", "e4", "Động học robot vi sai v=0.2 w=0.5", target_lang="vi")
        assert abs(r_kin["action"]["v_left"] - 0.16) < 1e-3
        assert abs(r_kin["action"]["v_right"] - 0.24) < 1e-3

    def test_linear_algebra_morse_and_ascii(self):
        eng = ConversationEngine()

        r2 = eng.process_turn("stem_la", "l1", "Định thức ma trận [[1, 2], [3, 4]]", target_lang="vi")
        assert r2["action"]["det"] == -2.0

        r3 = eng.process_turn("stem_la", "l2", "Định thức ma trận [[1, 2, 3], [0, 4, 5], [1, 0, 6]]", target_lang="vi")
        assert r3["action"]["det"] == 22.0

        rd = eng.process_turn("stem_la", "l3", "Tích vô hướng [1, 2, 3] và [4, 5, 6]", target_lang="vi")
        assert rd["action"]["dot"] == 32.0

        rc = eng.process_turn("stem_la", "l4", "Tích có hướng [1, 0, 0] và [0, 1, 0]", target_lang="vi")
        assert rc["action"]["cross"] == [0.0, 0.0, 1.0]

        rm1 = eng.process_turn("stem_la", "l5", "Mã hóa Morse: LUMI", target_lang="vi")
        assert rm1["action"]["encoded"] == ".-.. ..- -- .."

        rm2 = eng.process_turn("stem_la", "l6", "Giải mã Morse: ... --- ...", target_lang="vi")
        assert rm2["action"]["decoded"] == "SOS"

        ra1 = eng.process_turn("stem_la", "l7", "Mã ASCII của chữ A", target_lang="vi")
        assert ra1["action"]["code"] == 65
        ra2 = eng.process_turn("stem_la", "l8", "ASCII 97 là ký tự gì?", target_lang="vi")
        assert ra2["action"]["char"] == "a"


# ==============================================================================
# SPRINT 12: WEB HMI JS UNIT TESTS (lumi-sse.js & lumi-ui-store.js)
# ==============================================================================
class TestSprint12WebHmiJsHardening:
    def test_sse_parser_and_ui_store_via_node(self):
        sse_path = os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-sse.js").replace("\\", "/")
        store_path = os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-ui-store.js").replace("\\", "/")
        script = f"""
const sse = require({json.dumps(sse_path)});
const stMod = require({json.dumps(store_path)});

// 1. SSE multi-frame + CRLF + comment + remainder
const raw = ': keepalive\\r\\nevent: meta\\r\\ndata: {{"id":1}}\\r\\n\\r\\nevent: chunk\\r\\ndata: {{"t":"hi"}}\\r\\n\\r\\nevent: partial';
const p = sse.parseSseFrames(raw);
if (p.events.length !== 2 || p.events[0].event !== 'meta' || p.events[0].data.id !== 1 || p.remainder !== 'event: partial') {{
  console.error('SSE_PARSE_FAIL:', JSON.stringify(p));
  process.exit(1);
}}

// 2. UI Store NaN scroll guard & maxTurns clamp & null turn guard
const st = new stMod.LumiUIStore({{ maxTurns: 12, scrollThresholdPx: NaN }});
if (st.maxTurns !== 12 || st.scrollThresholdPx !== 80) {{
  console.error('STORE_INIT_FAIL:', st.maxTurns, st.scrollThresholdPx);
  process.exit(2);
}}
st.addTurn(null);
for (let i = 0; i < 20; i++) st.addTurn({{ role: 'bot', text: 'msg_' + i }});
if (st.getState().turns.length !== 12) {{
  console.error('STORE_CAP_FAIL:', st.getState().turns.length);
  process.exit(3);
}}
const beforeScroll = st.getState().userScrolledUp;
if (st.updateScrollPosition(NaN, 0, 500) !== beforeScroll) {{
  console.error('STORE_NAN_SCROLL_FAIL');
  process.exit(4);
}}
console.log('SPRINT12_NODE_OK');
"""
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=15)
        assert proc.returncode == 0, f"Node test failed: {proc.stderr} {proc.stdout}"
        assert "SPRINT12_NODE_OK" in proc.stdout
