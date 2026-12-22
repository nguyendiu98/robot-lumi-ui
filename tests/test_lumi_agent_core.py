import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class TestLumiAgentCore(unittest.TestCase):
    def test_voice_profile_json_valid(self):
        vp = ROOT / "config" / "ngoc_huyen_voice_profile.json"
        data = json.loads(vp.read_text(encoding="utf-8"))
        self.assertIn("emotion_states", data)

    def test_tool_registry_groups_and_schemas(self):
        from lumi_os.ai.agent_tools import REGISTRY

        caps = REGISTRY.list_capabilities()
        self.assertTrue(
            {"files_and_code", "system_core", "pc_control", "internet_and_knowledge"}.issubset(caps.keys())
        )
        total = sum(len(v) for v in caps.values())
        self.assertGreaterEqual(total, 14)
        decls = REGISTRY.get_gemini_declarations()
        self.assertEqual(len(decls), total)

    def test_dangerous_tool_requires_confirmation_and_cancel(self):
        from lumi_os.ai.agent_tools import REGISTRY, try_handle_pending_confirmation

        session = "unittest_confirm_session"
        REGISTRY.clear_pending(session)
        res = REGISTRY.execute("delete_files", {"paths": ["nonexistent_dummy_12345.txt"]}, session_key=session)
        self.assertEqual(res.get("status"), "confirmation_required")
        self.assertIsNotNone(REGISTRY.get_pending(session))

        cancelled = try_handle_pending_confirmation("hủy", session_key=session)
        self.assertIsNotNone(cancelled)
        self.assertIsNone(REGISTRY.get_pending(session))

    def test_run_safe_command_blocks_shell_injection_and_disallowed_exe(self):
        from lumi_os.ai.agent_tools import REGISTRY

        r1 = REGISTRY.execute("run_safe_command", {"command": "python --version && whoami"}, confirmed=True)
        self.assertFalse(r1["ok"])

        r2 = REGISTRY.execute("run_safe_command", {"command": "powershell -Command Get-Process"}, confirmed=True)
        self.assertFalse(r2["ok"])

        py_cmd = f"{Path(sys.executable).name} --version"
        r3 = REGISTRY.execute("run_safe_command", {"command": py_cmd}, confirmed=True)
        self.assertTrue(r3["ok"])
        self.assertIn("Python", (r3.get("stdout") or r3.get("stderr") or ""))

    def test_code_editor_blocks_env_and_traversal(self):
        from lumi_os.ai import code_editor

        self.assertFalse(code_editor.read_file_snippet(".env")["ok"])
        self.assertFalse(code_editor.read_file_snippet("../../etc/passwd")["ok"])

    def test_code_editor_question_guard_no_false_trigger(self):
        from lumi_os.ai import code_editor

        self.assertIsNone(code_editor.try_handle_code_command("cso thể sửa code bản thân ko"))
        self.assertIsNone(code_editor.try_handle_code_command("bạn có thể xóa file không?"))

    def test_app_launcher_checks_webbrowser_boolean(self):
        from lumi_os.ai.tools import AppLauncherTool

        AppLauncherTool._last_web_open = {"url": "", "time": 0.0}
        with patch.object(AppLauncherTool, "is_test_environment", return_value=False):
            with patch("webbrowser.open", return_value=False):
                self.assertEqual(AppLauncherTool.launch("mở youtube")["status"], "UNCONFIRMED")

        AppLauncherTool._last_web_open = {"url": "", "time": 0.0}
        with patch.object(AppLauncherTool, "is_test_environment", return_value=False):
            with patch("webbrowser.open", return_value=True):
                self.assertEqual(AppLauncherTool.launch("mở youtube")["status"], "SUCCESS")


    def test_deep_read_file_pagination_and_outline(self):
        from lumi_os.ai.agent_tools import REGISTRY

        outline = REGISTRY.execute("get_file_outline", {"path": "lumi_os/ai/agent_tools.py"})
        self.assertTrue(outline["ok"])
        self.assertGreaterEqual(outline["symbol_count"], 5)

        page1 = REGISTRY.execute("read_file", {"path": "lumi_os/ai/agent_tools.py", "start_line": 1, "end_line": 200})
        self.assertTrue(page1["ok"])
        self.assertGreater(len(page1["text"]), 1800)
        self.assertTrue(page1["has_more"])
        self.assertEqual(page1["next_start_line"], page1["end_line"] + 1)

    def test_deep_search_code_with_context_and_filter(self):
        from lumi_os.ai.agent_tools import REGISTRY

        res = REGISTRY.execute("search_code", {"query": "SAFE_EXEC_ALLOWLIST", "path_filter": "lumi_os/ai", "context_lines": 2})
        self.assertTrue(res["ok"])
        self.assertGreaterEqual(res["count"], 1)
        self.assertIn("agent_tools.py", res["hits"][0]["file"])

    def test_fetch_webpage_blocks_ssrf_localhost(self):
        from lumi_os.ai.agent_tools import REGISTRY

        res = REGISTRY.execute("fetch_webpage", {"url": "http://127.0.0.1:8085/api/healthz"})
        self.assertFalse(res["ok"])
        self.assertIn("SSRF", res["error"])

    def test_adaptive_deep_task_detection(self):
        from lumi_os.ai.agent_tools import _is_deep_task

        self.assertFalse(_is_deep_task([{"role": "user", "parts": [{"text": "chào bạn"}]}]))
        self.assertTrue(_is_deep_task([{"role": "user", "parts": [{"text": "hãy đọc sâu và phân tích luồng lỗi trong engine.py"}]}]))

    def test_deep_docs_plugin_loads_and_reads_docx_xlsx_and_blocks_secrets(self):
        import zipfile
        from lumi_os.ai.agent_tools import REGISTRY

        REGISTRY.load_external_plugins()
        caps = REGISTRY.list_capabilities()
        self.assertIn("documents_and_files", caps)

        tmp_docx = ROOT / "data" / "_test_sample_lumi.docx"
        tmp_xlsx = ROOT / "data" / "_test_sample_lumi.xlsx"
        try:
            with zipfile.ZipFile(tmp_docx, "w") as zf:
                zf.writestr(
                    "word/document.xml",
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                    '<w:body><w:p><w:r><w:t>Bao cao Lumi AI Huong C</w:t></w:r></w:p></w:body></w:document>'
                )
            with zipfile.ZipFile(tmp_xlsx, "w") as zf:
                zf.writestr(
                    "xl/sharedStrings.xml",
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<si><t>Muc tieu</t></si><si><t>Hoan thanh</t></si></sst>'
                )
                zf.writestr(
                    "xl/worksheets/sheet1.xml",
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row></sheetData></worksheet>'
                )

            r_docx = REGISTRY.execute("read_document", {"path": "data/_test_sample_lumi.docx"})
            self.assertTrue(r_docx["ok"])
            self.assertIn("Bao cao Lumi AI Huong C", r_docx["content"])

            r_xlsx = REGISTRY.execute("read_document", {"path": "data/_test_sample_lumi.xlsx"})
            self.assertTrue(r_xlsx["ok"])
            self.assertIn("Muc tieu | Hoan thanh", r_xlsx["content"])

            r_secret = REGISTRY.execute("read_document", {"path": ".env"})
            self.assertFalse(r_secret["ok"])
        finally:
            for f in (tmp_docx, tmp_xlsx):
                if f.exists():
                    f.unlink()

    def test_anti_fake_promise_and_live_timer_status(self):
        from lumi_os.ai.agent_tools import FAKE_PROMISE_RE, _set_live_status, get_live_agent_status

        self.assertIsNotNone(FAKE_PROMISE_RE.search("Mình đang quét toàn bộ file trong dự án, bạn chờ mình một xíu nhé."))
        _set_live_status(True, step=1, tool="check_syntax", detail="all", reset=True)
        st1 = get_live_agent_status()
        self.assertTrue(st1["active"])
        self.assertGreater(st1["started_at"], 0)

        _set_live_status(False, step=2, tool="")
        st2 = get_live_agent_status()
        self.assertFalse(st2["active"])
        self.assertGreater(st2["finished_at"], 0)
        self.assertGreater(st2["duration_sec"], 0)

    def test_staging_sandbox_blocks_cross_errors_and_cleans_up(self):
        import hashlib
        import tempfile
        from lumi_os.ai.code_editor import StagingPatchTransaction

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj_py"
            bak = Path(tmp) / "bak_py"
            (proj / "pkg").mkdir(parents=True)
            (proj / "pkg" / "__init__.py").write_text("", encoding="utf-8")
            mod_file = proj / "pkg" / "mod.py"
            mod_file.write_text("VALUE = 1\n", encoding="utf-8")
            orig_sha = hashlib.sha256(mod_file.read_bytes()).hexdigest()

            with StagingPatchTransaction(project_root=proj, backup_dir=bak, run_pytest=False) as tx:
                stage_root = tx.staging_root
                self.assertTrue(stage_root.exists())
                st = tx.stage_operation({
                    "action": "edit",
                    "file": "pkg/mod.py",
                    "edits": [{"search": "VALUE = 1", "replace": "import no_such_missing_module_xyz_999\nVALUE = 2"}],
                })
                self.assertTrue(st["ok"])
                v = tx.verify()
                self.assertFalse(v["ok"])
                self.assertEqual(v.get("stage"), "isolated_import")
                c = tx.commit()
                self.assertFalse(c["ok"])

            self.assertEqual(hashlib.sha256(mod_file.read_bytes()).hexdigest(), orig_sha)
            self.assertFalse(stage_root.exists())

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj_html"
            bak = Path(tmp) / "bak_html"
            (proj / "web").mkdir(parents=True)
            html_file = proj / "web" / "index.html"
            html_file.write_text("<html><body><script>const x = 1;</script></body></html>\n", encoding="utf-8")
            orig_sha = hashlib.sha256(html_file.read_bytes()).hexdigest()

            with StagingPatchTransaction(project_root=proj, backup_dir=bak, run_pytest=False) as tx:
                stage_root = tx.staging_root
                st = tx.stage_operation({
                    "action": "edit",
                    "file": "web/index.html",
                    "edits": [{"search": "const x = 1;", "replace": "function brokenSyntax( {"}],
                })
                self.assertTrue(st["ok"])
                v = tx.verify()
                self.assertFalse(v["ok"])
                self.assertEqual(v.get("stage"), "node_check")
                c = tx.commit()
                self.assertFalse(c["ok"])

            self.assertEqual(hashlib.sha256(html_file.read_bytes()).hexdigest(), orig_sha)
            self.assertFalse(stage_root.exists())

    def test_atomic_rollback_on_mid_batch_io_error(self):
        import hashlib
        import tempfile
        from lumi_os.ai import code_editor

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj_io"
            bak = Path(tmp) / "bak_io"
            proj.mkdir(parents=True)
            file_a = proj / "a.py"
            file_b = proj / "b.py"
            file_a.write_text("A_VAL = 100\n", encoding="utf-8")
            file_b.write_text("B_VAL = 200\n", encoding="utf-8")
            sha_a = hashlib.sha256(file_a.read_bytes()).hexdigest()
            sha_b = hashlib.sha256(file_b.read_bytes()).hexdigest()

            with code_editor.StagingPatchTransaction(project_root=proj, backup_dir=bak, run_pytest=False) as tx:
                stage_root = tx.staging_root
                r1 = tx.stage_operation({"action": "edit", "file": "a.py", "edits": [{"search": "A_VAL = 100", "replace": "A_VAL = 101"}]})
                r2 = tx.stage_operation({"action": "edit", "file": "b.py", "edits": [{"search": "B_VAL = 200", "replace": "B_VAL = 202"}]})
                self.assertTrue(r1["ok"] and r2["ok"])
                self.assertTrue(tx.verify()["ok"])

                orig_write = code_editor._write_bytes_atomic
                b_resolved = file_b.resolve()

                def flaky_write(target: Path, data: bytes) -> None:
                    if target.resolve() == b_resolved:
                        raise PermissionError("Simulated mid-batch I/O failure on file 2")
                    orig_write(target, data)

                with patch.object(code_editor, "_write_bytes_atomic", side_effect=flaky_write):
                    c = tx.commit()

                self.assertFalse(c["ok"])
                self.assertTrue(c.get("rolled_back"))

            self.assertEqual(hashlib.sha256(file_a.read_bytes()).hexdigest(), sha_a)
            self.assertEqual(hashlib.sha256(file_b.read_bytes()).hexdigest(), sha_b)
            self.assertEqual(file_a.read_text(encoding="utf-8"), "A_VAL = 100\n")
            self.assertFalse(stage_root.exists())

    def test_circuit_breaker_stops_after_max_repairs_and_repeated_error(self):
        from lumi_os.ai import agent_tools

        class _FakeResp:
            def __init__(self, payload: dict):
                self._raw = json.dumps(payload).encode("utf-8")

            def read(self):
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        # 3a. Ngat sau toi da 2 vong tu sua khi test fail lien tiep qua Gemini loop
        gem_responses = [
            {"candidates": [{"content": {"parts": [{"functionCall": {"name": "run_readonly_test", "args": {"command": "pytest tests/t.py"}}}]}}]},
            {"candidates": [{"content": {"parts": [{"functionCall": {"name": "edit_file", "args": {"path": "lumi_os/ai/dummy.py", "search": "x = 1", "replace": "x = 2"}}}]}}]},
            {"candidates": [{"content": {"parts": [{"functionCall": {"name": "run_readonly_test", "args": {"command": "pytest tests/t.py"}}}]}}]},
            {"candidates": [{"content": {"parts": [{"functionCall": {"name": "edit_file", "args": {"path": "lumi_os/ai/dummy.py", "search": "x = 2", "replace": "x = 3"}}}]}}]},
            {"candidates": [{"content": {"parts": [{"functionCall": {"name": "run_readonly_test", "args": {"command": "pytest tests/t.py"}}}]}}]},
            {"candidates": [{"content": {"parts": [{"text": "Should not reach round 6"}]}}]},
        ]
        gem_test_errors = [
            {"ok": False, "error": "AssertionError: step 1 mismatch"},
            {"ok": False, "error": "ValueError: step 2 invalid"},
            {"ok": False, "error": "RuntimeError: failed after 2 repair loops"},
        ]
        gem_exec_calls = []

        def fake_exec_gem(name, args, session_key="default", confirmed=False):
            gem_exec_calls.append(name)
            if name == "run_readonly_test":
                return gem_test_errors.pop(0)
            if name == "edit_file":
                return {"ok": True, "diff_preview": f"-{args.get('search')}\n+{args.get('replace')}"}
            return {"ok": True}

        stream_events = []
        with patch("urllib.request.urlopen", side_effect=lambda *a, **kw: _FakeResp(gem_responses.pop(0))), \
             patch.object(agent_tools.REGISTRY, "execute", side_effect=fake_exec_gem):
            txt, tools_used, err = agent_tools.run_gemini_agent_with_tools(
                api_key="AIzaDummyTestKey",
                model_name="gemini-3-flash-preview",
                system_prompt="fix bug",
                contents=[{"role": "user", "parts": [{"text": "sửa lỗi dummy.py"}]}],
                on_stream_chunk=lambda delta, full: stream_events.append((delta, full)),
            )

        self.assertEqual(err, "max_repair_rounds_exceeded")
        self.assertEqual(len(gem_exec_calls), 5)
        self.assertEqual(len(gem_responses), 1)
        self.assertIn("Nguyên nhân gốc:", txt)
        self.assertIn("RuntimeError: failed after 2 repair loops", txt)
        self.assertIn("```diff", txt)
        self.assertIn("+x = 3", txt)
        self.assertGreaterEqual(len(stream_events), 1)

        # 3b. Ngat ngay khi lap cung chu ky loi qua OpenAI loop
        oai_responses = [
            {"choices": [{"message": {"content": "", "tool_calls": [{"id": "c1", "function": {"name": "edit_file", "arguments": json.dumps({"path": "a.py", "search": "old", "replace": "new"})}}]}}]},
            {"choices": [{"message": {"content": "", "tool_calls": [{"id": "c2", "function": {"name": "run_readonly_test", "arguments": json.dumps({"command": "pytest"})}}]}}]},
            {"choices": [{"message": {"content": "", "tool_calls": [{"id": "c3", "function": {"name": "edit_file", "arguments": json.dumps({"path": "a.py", "search": "new", "replace": "newer"})}}]}}]},
            {"choices": [{"message": {"content": "", "tool_calls": [{"id": "c4", "function": {"name": "run_readonly_test", "arguments": json.dumps({"command": "pytest"})}}]}}]},
        ]
        oai_test_errors = [
            {"ok": False, "stage": "pytest", "error": "AssertionError at line 10: division by zero"},
            {"ok": False, "stage": "pytest", "error": "AssertionError at line 42: division by zero"},
        ]

        def fake_exec_oai(name, args, session_key="default", confirmed=False):
            if name == "run_readonly_test":
                return oai_test_errors.pop(0)
            return {"ok": True, "diff_preview": f"-{args.get('search')}\n+{args.get('replace')}"}

        with patch("urllib.request.urlopen", side_effect=lambda *a, **kw: _FakeResp(oai_responses.pop(0))), \
             patch.object(agent_tools.REGISTRY, "execute", side_effect=fake_exec_oai):
            txt2, _used2, err2 = agent_tools.run_openai_agent_with_tools(
                api_key="sk-dummy",
                model_name="gpt-4o-mini",
                base_url="http://127.0.0.1:20128/v1/chat/completions",
                system_prompt="fix bug",
                messages=[{"role": "user", "content": "sửa lỗi a.py"}],
            )

        self.assertEqual(err2, "repeated_error_signature")
        self.assertEqual(len(oai_responses), 0)
        self.assertIn("division by zero", txt2)
        self.assertIn("+newer", txt2)

    def test_tool_registry_fifo_pending_queue_and_ttl(self):
        import tempfile
        import time
        from lumi_os.ai import agent_tools, tool_registry
        from lumi_os.ai.tool_registry import SAFE_READONLY_TEST_GROUP, ToolRegistry, is_safe_readonly_test_command

        with tempfile.TemporaryDirectory() as tmp:
            audit_tmp = Path(tmp) / "audit.jsonl"
            with patch.object(tool_registry, "AUDIT_LOG_PATH", audit_tmp):
                reg = ToolRegistry(pending_ttl_sec=60.0)
                reg._plugins_loaded = True
                exec_log = []

                reg.register(
                    "danger_one", "system_core", "Op 1", {"type": "OBJECT", "properties": {}},
                    lambda args: exec_log.append(("one", args.get("v"))) or {"ok": True, "files": ["one.txt"]},
                    risk_level="dangerous",
                )
                reg.register(
                    "danger_two", "system_core", "Op 2", {"type": "OBJECT", "properties": {}},
                    lambda args: exec_log.append(("two", args.get("v"))) or {"ok": True, "files": ["two.txt"]},
                    risk_level="dangerous",
                )
                reg.register(
                    "run_safe_command", SAFE_READONLY_TEST_GROUP, "Safe cmd", {"type": "OBJECT", "properties": {}},
                    lambda args: {"ok": True, "cmd": args.get("command")},
                    risk_level="dangerous",
                )

                sess = "fifo_sess"
                with patch.object(agent_tools, "REGISTRY", reg):
                    r1 = reg.execute("danger_one", {"v": 1}, session_key=sess)
                    r2 = reg.execute("danger_two", {"v": 2}, session_key=sess)
                    self.assertEqual(r1["status"], "confirmation_required")
                    self.assertEqual(r2["status"], "confirmation_required")
                    self.assertEqual(reg.pending_count(sess), 2)
                    self.assertEqual([x["tool"] for x in reg.list_pending(sess)], ["danger_one", "danger_two"])

                    c1 = agent_tools.try_handle_pending_confirmation("ok làm đi nhé", session_key=sess)
                    self.assertIsNotNone(c1)
                    self.assertTrue(c1["ok"])
                    self.assertEqual(exec_log, [("one", 1)])
                    self.assertEqual(reg.pending_count(sess), 1)
                    self.assertIn("danger_two", c1["text"])

                    c2 = agent_tools.try_handle_pending_confirmation("cứ thực hiện đi ạ", session_key=sess)
                    self.assertIsNotNone(c2)
                    self.assertTrue(c2["ok"])
                    self.assertEqual(exec_log, [("one", 1), ("two", 2)])
                    self.assertEqual(reg.pending_count(sess), 0)

                    # Lenh kiem thu chi doc thuoc nhom an toan khong bi chan xac nhan
                    ok_ro, _msg_ro, _argv_ro = is_safe_readonly_test_command("python -m pytest tests/test_smoke.py -q")
                    self.assertTrue(ok_ro)
                    r_test = reg.execute("run_safe_command", {"command": "python -m pytest tests/test_smoke.py -q"}, session_key=sess)
                    self.assertTrue(r_test["ok"])

                reg_ttl = ToolRegistry(pending_ttl_sec=0.05)
                reg_ttl._plugins_loaded = True
                reg_ttl.register(
                    "danger_ttl", "system_core", "TTL op", {"type": "OBJECT", "properties": {}},
                    lambda args: {"ok": True},
                    risk_level="dangerous",
                )
                r_ttl = reg_ttl.execute("danger_ttl", {}, session_key="ttl_sess")
                self.assertEqual(r_ttl["status"], "confirmation_required")
                self.assertTrue(reg_ttl.has_pending("ttl_sess"))
                time.sleep(0.08)
                self.assertFalse(reg_ttl.has_pending("ttl_sess"))
                self.assertEqual(reg_ttl.pending_count("ttl_sess"), 0)

    def test_code_priority_routing_no_hijack_and_clean_llm_output(self):
        import tempfile
        from lumi_os.ai import agent_tools, engine

        with tempfile.TemporaryDirectory() as tmp:
            eng = engine.ConversationEngine(signature_db_path=str(Path(tmp) / "sig.db"))
            wf_calls = []

            def fake_wf(user_text, system_prompt="", history_messages=None, session_key="default", on_stream_chunk=None, timeout=35.0):
                wf_calls.append(user_text)
                return {
                    "ok": True,
                    "text": f"Đã xử lý qua Code Agent: {user_text}",
                    "tools_used": ["search_code", "read_file"],
                    "provider": "gemini",
                    "model": "gemini-3-flash-preview",
                    "circuit_breaker": {"tripped": False},
                }

            with patch.object(agent_tools, "run_code_agent_workflow", side_effect=fake_wf), \
                 patch.object(engine.MultiTierIntentClassifier, "classify", wraps=engine.MultiTierIntentClassifier.classify) as spy_mt, \
                 patch.object(engine.DevAndLifeSkillsEngine, "execute", wraps=engine.DevAndLifeSkillsEngine.execute) as spy_dev, \
                 patch.object(engine.LiveWebSearchTool, "search", wraps=engine.LiveWebSearchTool.search) as spy_web:
                r1 = eng.process_turn(
                    session_id="route_prio_sess",
                    turn_id="t1",
                    user_text="tự kiểm tra và sửa lỗi code bản thân đi",
                )
                r2 = eng.process_turn(
                    session_id="route_prio_sess",
                    turn_id="t2",
                    user_text="sửa lỗi HTTP 500 trong app.py",
                )

            self.assertEqual(len(wf_calls), 2)
            self.assertEqual(spy_mt.call_count, 0)
            self.assertEqual(spy_dev.call_count, 0)
            self.assertEqual(spy_web.call_count, 0)
            self.assertEqual(r1.get("intent"), "code_agent_multistep")
            self.assertEqual(r2.get("intent"), "code_agent_multistep")

        raw_llm = (
            "# Tóm tắt\n"
            "**Kết quả** kiểm tra hàm `__init__` và `__name__` trong __nhấn mạnh__:\n"
            "```python\n"
            "class Demo:\n"
            "    def __init__(self, x=1):\n"
            "        self.x = x\n"
            "```\n"
        )
        cleaned, _exp, _ges = engine.EmbodiedReasoningAgent._clean_llm_output(
            raw_llm, "kiểm tra __init__", "DEEP_ANALYTICAL"
        )
        self.assertIn("__init__", cleaned)
        self.assertIn("__name__", cleaned)
        self.assertIn("```python\nclass Demo:\n    def __init__(self, x=1):\n        self.x = x\n```", cleaned)
        self.assertNotIn("**", cleaned)
        self.assertNotIn("# Tóm tắt", cleaned)

    def test_api_code_security_body_limit_and_requires_restart(self):
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer
        from lumi_os.server import app as srv_app

        def _req(url: str, method: str = "GET", body: dict = None, raw_bytes: bytes = None):
            data = raw_bytes if raw_bytes is not None else (json.dumps(body).encode("utf-8") if body is not None else None)
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json", "X-Lumi-Local-UI": "1"},
                method=method,
            )
            try:
                with urllib.request.urlopen(req, timeout=8) as resp:
                    return resp.status, resp.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as he:
                return he.code, he.read().decode("utf-8", errors="replace")

        srv = ThreadingHTTPServer(("127.0.0.1", 0), srv_app.Handler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        base = f"http://127.0.0.1:{port}"
        try:
            with patch.object(srv_app.Handler, "_is_localhost_or_admin", return_value=False):
                for ep, meth in (
                    ("/api/code/edit", "POST"),
                    ("/api/code/search", "POST"),
                    ("/api/code/history", "POST"),
                    ("/api/code/history", "GET"),
                    ("/api/code/rollback", "POST"),
                ):
                    code, _body = _req(f"{base}{ep}", method=meth, body={"query": "x"} if meth == "POST" else None)
                    self.assertEqual(code, 403)

            c_big, _b_big = _req(f"{base}/api/code/search", method="POST", raw_bytes=b"{" + b" " * 70000 + b"}")
            self.assertEqual(c_big, 413)

            c_s, b_s = _req(f"{base}/api/code/search", method="POST", body={"query": "StagingPatchTransaction", "limit": 3})
            self.assertEqual(c_s, 200)
            self.assertTrue(json.loads(b_s).get("ok"))

            with patch("lumi_os.ai.agent_tools.run_code_agent_workflow", return_value={
                "ok": True, "text": "Updated engine.py", "files": ["lumi_os/ai/engine.py"], "tools_used": ["edit_file"],
            }):
                c_py, b_py = _req(f"{base}/api/code/edit", method="POST", body={"file": "lumi_os/ai/engine.py", "instruction": "optimize"})
                self.assertEqual(c_py, 200)
                self.assertIs(json.loads(b_py).get("requires_restart"), True)

            with patch("lumi_os.ai.agent_tools.run_code_agent_workflow", return_value={
                "ok": True, "text": "Updated html", "files": ["web/lumi_studio.html"], "tools_used": ["edit_file"],
            }):
                c_html, b_html = _req(f"{base}/api/code/edit", method="POST", body={"file": "web/lumi_studio.html", "instruction": "tweak"})
                self.assertEqual(c_html, 200)
                self.assertFalse(bool(json.loads(b_html).get("requires_restart")))
        finally:
            srv.shutdown()
            srv.server_close()

if __name__ == "__main__":
    unittest.main()
