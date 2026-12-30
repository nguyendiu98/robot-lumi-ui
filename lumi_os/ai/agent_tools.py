# -*- coding: utf-8 -*-
"""
Lumi Universal AI Core & Deep Multi-Step Execution Engine:
- Chu trinh 5 pha khep kin: Phat hien (AST/search) -> Co lap (Staging) -> Tao ban va (StagingPatchTransaction) -> Test Gate -> Commit/Rollback.
- Ho tro goi cong cu da buoc cho ca Gemini va OpenAI-compatible/proxy.
- Circuit Breaker: toi da 2 vong tu sua sau test fail, toi da 18 luot goi cong cu, ngat ngay khi lap cung chu ky loi kem nguyen nhan goc + diff that bai.
- Dong bo callback stream 2 tham so (delta, preview) cho SSE/status va hang doi xac nhan theo phien.
"""

import difflib
import fnmatch
import html
import ipaddress
import json
import os
import platform
import re
import shlex
import shutil
import socket
import subprocess
import sys
import time as _time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from lumi_os.ai.code_editor import (
    PROJECT_ROOT,
    StagingPatchTransaction,
    _get_code_index,
    _rel_str,
    check_project_health,
    get_file_outline,
    read_file_snippet,
    resolve_project_file,
    rollback_last_edit,
    search_codebase_deep,
)
from lumi_os.ai.tool_registry import (
    SAFE_READONLY_TEST_GROUP,
    ToolRegistry,
    is_safe_readonly_test_command,
)

PROTECTED_DELETE_NAMES = {
    "start.bat", "stop.bat", "requirements.txt", "gemini.md",
    "app.py", "engine.py", "speech.py", "voice_lock.json", "code_editor.py", "agent_tools.py", "tool_registry.py",
    "security.py", ".env",
}

ALLOWED_APPS = {
    "notepad": "notepad.exe",
    "calc": "calc.exe",
    "calculator": "calc.exe",
    "explorer": "explorer.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
    "mspaint": "mspaint.exe",
    "taskmgr": "taskmgr.exe",
    "chrome": "chrome",
    "edge": "msedge",
    "vscode": "code",
}

SAFE_EXEC_ALLOWLIST = {
    "python", "python3", "py", "pytest", "git", "node", "npm", "pip",
    "where", "whoami", "hostname", "systeminfo", "tasklist",
}

BLOCKED_CMD_PATTERNS = re.compile(
    r"(rm\s+-rf|del\s+/[fsq]|rmdir\s+/s|format\s+[a-z]:|shutdown|restart-computer|reg\s+delete|remove-item.*-recurse.*-force)",
    flags=re.IGNORECASE,
)

DEEP_TASK_RE = re.compile(
    r"(phân tích|kiểm tra|audit|debug|lỗi|sửa code|tối ưu|refactor|nâng cấp|kiến trúc|đọc sâu|chi tiết|"
    r"so sánh|tìm hiểu|luồng|trace|nguyên nhân|toàn bộ|tất cả file|viết test|thiết kế|kế hoạch|"
    r"engine\.py|app\.py|code_editor|agent_tools|tool_registry|\.py\b|\.js\b|\.html\b|\.json\b|\.ya?ml\b)",
    flags=re.IGNORECASE,
)

MAX_REPAIR_ROUNDS = 2
MAX_TOOL_CALLS = 18

REGISTRY = ToolRegistry()

_LIVE_AGENT_STATUS: Dict[str, Any] = {
    "active": False,
    "step": 0,
    "tool": "",
    "label": "",
    "steps": [],
    "started_at": 0.0,
    "finished_at": 0.0,
    "duration_sec": 0.0,
    "updated_at": 0.0,
}

FAKE_PROMISE_RE = re.compile(
    r"(mình đang quét|đang kiểm tra|đang tối ưu|đang sửa|bạn chờ|chờ mình|để mình kiểm tra|để mình quét|mình sẽ kiểm tra|mình sẽ sửa|mình sẽ tối ưu|quăng code vào|gửi code vào|đưa code vào|chỉ định file cần sửa)",
    flags=re.IGNORECASE,
)

_TOOL_LABELS_VI: Dict[str, str] = {
    "list_files": "Đang liệt kê file dự án",
    "get_file_outline": "Đang phân tích cấu trúc AST file",
    "read_file": "Đang đọc sâu mã nguồn",
    "search_code": "Đang tìm kiếm trong mã nguồn",
    "edit_file": "Đang vá code qua Staging & Test Gate",
    "apply_patch_batch": "Đang vá lô code qua Staging & Test Gate",
    "write_file": "Đang tạo/ghi file qua Staging & Test Gate",
    "delete_files": "Đang xóa file qua Staging (có sao lưu)",
    "check_syntax": "Đang kiểm tra cú pháp & khóa giọng",
    "rollback_last_change": "Đang hoàn tác giao dịch gần nhất",
    "run_readonly_test": "Đang chạy kiểm thử chỉ đọc an toàn",
    "list_capabilities": "Đang kiểm tra danh sách công cụ",
    "get_system_info": "Đang đọc thông số máy tính",
    "open_app_or_url": "Đang mở ứng dụng / trình duyệt",
    "run_safe_command": "Đang chạy lệnh hệ thống",
    "web_search": "Đang tìm kiếm trên Internet",
    "fetch_webpage": "Đang đọc nội dung trang web",
    "search_local_docs": "Đang tra cứu tài liệu nội bộ",
    "list_user_files": "Đang duyệt thư mục người dùng",
    "read_document": "Đang đọc sâu tài liệu",
}

_MUTATING_CODE_TOOLS = {"edit_file", "apply_patch_batch", "write_file", "delete_files"}
_VERIFICATION_TOOLS = {"run_readonly_test", "check_syntax", "run_safe_command"}


def _emit_stream_chunk(
    on_stream_chunk: Optional[Callable[[str, str], None]],
    delta: str,
    preview: str,
) -> None:
    """Phát chunk stream theo đúng chuẩn 2 tham số (delta, preview) cho SSE/status."""
    if not callable(on_stream_chunk):
        return
    try:
        on_stream_chunk(str(delta or ""), str(preview or ""))
    except Exception:
        pass


def _set_live_status(active: bool, step: int = 0, tool: str = "", detail: str = "", reset: bool = False) -> None:
    now = _time.time()
    if reset:
        _LIVE_AGENT_STATUS["steps"] = []
        _LIVE_AGENT_STATUS["started_at"] = now
        _LIVE_AGENT_STATUS["finished_at"] = 0.0
        _LIVE_AGENT_STATUS["duration_sec"] = 0.0
    if active and not _LIVE_AGENT_STATUS.get("started_at"):
        _LIVE_AGENT_STATUS["started_at"] = now
    if not active and _LIVE_AGENT_STATUS.get("active"):
        _LIVE_AGENT_STATUS["finished_at"] = now
        st0 = float(_LIVE_AGENT_STATUS.get("started_at") or now)
        _LIVE_AGENT_STATUS["duration_sec"] = round(max(0.1, now - st0), 1)
    base = _TOOL_LABELS_VI.get(tool, f"Đang chạy {tool}" if tool else "Đang suy luận sâu")
    label = f"Bước {step}: {base}" + (f" ({detail})" if detail else "") + "..." if active else ""
    _LIVE_AGENT_STATUS["active"] = bool(active)
    _LIVE_AGENT_STATUS["step"] = int(step)
    _LIVE_AGENT_STATUS["tool"] = str(tool)
    _LIVE_AGENT_STATUS["label"] = label
    _LIVE_AGENT_STATUS["updated_at"] = now
    if active and label:
        steps = _LIVE_AGENT_STATUS["steps"]
        if not steps or steps[-1] != label:
            steps.append(label)
            if len(steps) > 12:
                del steps[:-12]


def get_live_agent_status() -> Dict[str, Any]:
    now = _time.time()
    if _LIVE_AGENT_STATUS["active"] and (now - float(_LIVE_AGENT_STATUS["updated_at"] or 0)) > 45.0:
        _LIVE_AGENT_STATUS["active"] = False
        _LIVE_AGENT_STATUS["finished_at"] = now
    elapsed = (
        round(max(0.0, now - float(_LIVE_AGENT_STATUS["started_at"])), 1)
        if _LIVE_AGENT_STATUS["active"] and _LIVE_AGENT_STATUS["started_at"]
        else float(_LIVE_AGENT_STATUS["duration_sec"] or 0.0)
    )
    return {
        "active": bool(_LIVE_AGENT_STATUS["active"]),
        "step": int(_LIVE_AGENT_STATUS["step"]),
        "tool": str(_LIVE_AGENT_STATUS["tool"]),
        "label": str(_LIVE_AGENT_STATUS["label"]),
        "steps": list(_LIVE_AGENT_STATUS["steps"]),
        "started_at": float(_LIVE_AGENT_STATUS["started_at"]),
        "finished_at": float(_LIVE_AGENT_STATUS["finished_at"]),
        "duration_sec": elapsed,
        "updated_at": float(_LIVE_AGENT_STATUS["updated_at"]),
    }


def _is_safe_public_url(url: str) -> Tuple[bool, str]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, "Chi ho tro URL http:// hoac https://."
    host = (parsed.hostname or "").strip().lower()
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1") or host.endswith(".local"):
        return False, "Chan truy cap dia chi noi bo / localhost (SSRF protection)."
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False, "Chan truy cap IP noi bo."
    except ValueError:
        try:
            for info in socket.getaddrinfo(host, None):
                ip = ipaddress.ip_address(info[4][0])
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    return False, "Ten mien tro toi IP noi bo bi chan."
        except Exception:
            pass
    return True, ""


def _is_deep_task(contents: List[Dict[str, Any]]) -> bool:
    for msg in reversed(contents[-4:]):
        if msg.get("role") == "user":
            txt = " ".join(str(p.get("text") or "") for p in (msg.get("parts") or []) if isinstance(p, dict))
            if len(txt) >= 110 or DEEP_TASK_RE.search(txt):
                return True
            break
    return False


def _build_args_diff_fallback(tool_name: str, args: Dict[str, Any]) -> str:
    """Tạo diff tham chiếu từ tham số sửa khi bản vá chưa qua bước stage_batch."""
    path = str(args.get("path") or args.get("file") or "unknown")
    if tool_name == "edit_file":
        s_lines = str(args.get("search") or "").splitlines()
        r_lines = str(args.get("replace") or "").splitlines()
        if s_lines or r_lines:
            return "\n".join(difflib.unified_diff(s_lines, r_lines, fromfile=f"a/{path}", tofile=f"b/{path}", lineterm=""))
    if tool_name == "apply_patch_batch":
        chunks: List[str] = []
        for op in (args.get("operations") or [])[:4]:
            fp = str(op.get("file") or op.get("path") or "unknown")
            for ed in (op.get("edits") or [])[:3]:
                s_l = str(ed.get("search") or "").splitlines()
                r_l = str(ed.get("replace") or "").splitlines()
                chunks.append("\n".join(difflib.unified_diff(s_l, r_l, fromfile=f"a/{fp}", tofile=f"b/{fp}", lineterm="")))
        return "\n\n".join(c for c in chunks if c)
    return ""


def compute_error_signature(tool_name: str, error_text: str, stage: str = "") -> str:
    """Chuẩn hóa chữ ký lỗi theo bản chất lỗi gốc để phát hiện lặp lỗi xuyên qua tool/stage/Staging path."""
    raw = str(error_text or "").strip().lower()
    raw = re.sub(r"^pytest mục tiêu thất bại\s*\([^)]*\)\s*:\s*", "", raw)
    raw = re.sub(r"^verify gate thất bại\s*\([^)]*\)\s*:\s*", "", raw)
    raw = re.sub(r"lumi_stage_[a-z0-9_]+", "lumi_stage_tmp", raw)
    raw = re.sub(r"[a-z]:\\[^\s'\"]+", "<path>", raw)
    raw = re.sub(r"\bline\s+\d+\b|\bdòng\s+\d+\b|:\d+\b", ":<n>", raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    core = raw[:200] or f"{tool_name}:{stage or 'exec'}"
    return core


class AgentCircuitBreaker:
    """Ngắt mạch vòng lặp Agent: tối đa 2 vòng tự sửa sau test fail, tối đa 18 lượt tool, ngắt khi lặp lỗi."""

    def __init__(self, max_repair_rounds: int = MAX_REPAIR_ROUNDS, max_tool_calls: int = MAX_TOOL_CALLS) -> None:
        self.max_repair_rounds = max(1, int(max_repair_rounds))
        self.max_tool_calls = max(1, int(max_tool_calls))
        self.tool_calls = 0
        self.repair_rounds = 0
        self.had_failure = False
        self.seen_error_signatures: List[str] = []
        self.last_error_signature = ""
        self.last_root_cause = ""
        self.last_failed_diff = ""
        self.tripped = False
        self.trip_reason = ""

    def can_call_more_tools(self) -> bool:
        if self.tripped:
            return False
        if self.tool_calls >= self.max_tool_calls:
            self.tripped = True
            self.trip_reason = "max_tool_calls_exceeded"
            return False
        return True

    def record_outcome(self, tool_name: str, args: Dict[str, Any], result: Dict[str, Any]) -> bool:
        """Ghi nhận kết quả 1 lượt gọi công cụ; trả True nếu Circuit Breaker ngắt mạch."""
        self.tool_calls += 1

        if result.get("status") == "confirmation_required":
            if self.tool_calls >= self.max_tool_calls and not self.tripped:
                self.tripped = True
                self.trip_reason = "max_tool_calls_exceeded"
            return self.tripped

        diff_txt = str(result.get("diff_preview") or "").strip()
        if diff_txt and (not result.get("ok") or tool_name in _MUTATING_CODE_TOOLS):
            self.last_failed_diff = diff_txt

        is_failure = (not bool(result.get("ok"))) and (
            tool_name in _MUTATING_CODE_TOOLS or tool_name in _VERIFICATION_TOOLS
        )

        if is_failure:
            root_cause = str(
                result.get("error")
                or result.get("stderr")
                or result.get("stdout")
                or result.get("text")
                or "Lỗi kiểm thử không xác định"
            ).strip()
            if not diff_txt and tool_name in _MUTATING_CODE_TOOLS:
                fb = _build_args_diff_fallback(tool_name, args)
                if fb:
                    self.last_failed_diff = fb

            stage = str(result.get("stage") or result.get("status") or "")
            sig = compute_error_signature(tool_name, root_cause, stage=stage)
            self.last_error_signature = sig
            self.last_root_cause = root_cause[-900:]

            if sig in self.seen_error_signatures:
                self.tripped = True
                self.trip_reason = "repeated_error_signature"
                return True
            self.seen_error_signatures.append(sig)

            if self.had_failure:
                if tool_name in _MUTATING_CODE_TOOLS:
                    self.repair_rounds += 1
                if self.repair_rounds >= self.max_repair_rounds:
                    self.tripped = True
                    self.trip_reason = "max_repair_rounds_exceeded"
                    return True
            else:
                self.had_failure = True
        else:
            if self.had_failure and tool_name in _MUTATING_CODE_TOOLS:
                self.repair_rounds += 1
                if self.repair_rounds > self.max_repair_rounds:
                    self.tripped = True
                    self.trip_reason = "max_repair_rounds_exceeded"
                    return True

        if self.tool_calls >= self.max_tool_calls:
            self.tripped = True
            self.trip_reason = "max_tool_calls_exceeded"
            return True

        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tripped": self.tripped,
            "trip_reason": self.trip_reason,
            "tool_calls": self.tool_calls,
            "max_tool_calls": self.max_tool_calls,
            "repair_rounds": self.repair_rounds,
            "max_repair_rounds": self.max_repair_rounds,
            "last_error_signature": self.last_error_signature,
        }

    def format_trip_message(self) -> str:
        reason_vi = {
            "repeated_error_signature": "Phát hiện lỗi lặp lại cùng chữ ký nên ngắt mạch ngay để tránh vòng lặp vô hạn.",
            "max_repair_rounds_exceeded": f"Đã vượt giới hạn tối đa {self.max_repair_rounds} vòng tự sửa sau khi kiểm thử thất bại.",
            "max_tool_calls_exceeded": f"Đã đạt giới hạn cứng {self.max_tool_calls} lượt gọi công cụ trong một tác vụ.",
        }.get(self.trip_reason, "Đã kích hoạt ngắt mạch an toàn cho vòng lặp Agent.")

        parts = [f"Đã dừng xử lý ({reason_vi})"]
        if self.last_root_cause:
            parts.append(f"Nguyên nhân gốc:\n{self.last_root_cause}")
        if self.last_failed_diff:
            parts.append(f"Diff thất bại gần nhất:\n```diff\n{self.last_failed_diff[:2400]}\n```")
        return "\n\n".join(parts)


def _execute_staged_patch_pipeline(
    ops: List[Dict[str, Any]],
    summary: str,
    confirmed: bool = False,
    test_targets: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Chu trình 5 pha khép kín: Phát hiện -> Cô lập Staging -> Tạo bản vá -> Test Gate -> Commit/Rollback."""
    if not ops:
        return {"ok": False, "stage": "patch", "error": "Không có thao tác file nào để thực thi."}

    with StagingPatchTransaction(
        summary=summary,
        confirmed=confirmed,
        run_pytest=True,
        test_targets=test_targets,
    ) as tx:
        st_res = tx.stage_batch(ops)
        diff_preview = tx.get_diff_preview()
        if not st_res.get("ok"):
            out = {
                "ok": False,
                "tx_id": tx.tx_id,
                "stage": "patch",
                "error": st_res.get("error") or "Không thể tạo bản vá trong Staging.",
                "diff_preview": diff_preview,
                "rolled_back": True,
            }
            if st_res.get("requires_confirmation"):
                out["requires_confirmation"] = True
            return out

        v_res = tx.verify()
        if not v_res.get("ok"):
            tx.rollback()
            return {
                "ok": False,
                "tx_id": tx.tx_id,
                "status": "test_gate_failed",
                "stage": v_res.get("stage", "verify"),
                "error": v_res.get("error") or "Kiểm thử trong Staging thất bại.",
                "diff_preview": diff_preview,
                "verify_report": v_res,
                "rolled_back": True,
            }

        c_res = tx.commit()
        if not c_res.get("ok"):
            tx.rollback()
            c_res.setdefault("diff_preview", diff_preview)
            c_res.setdefault("verify_report", v_res)
            return c_res

        c_res["phase"] = "committed"
        c_res["diff_preview"] = diff_preview
        c_res["verify_report"] = v_res
        return c_res


def _compact_old_tool_responses(convo: List[Dict[str, Any]], keep_recent_turns: int = 8) -> List[Dict[str, Any]]:
    if len(convo) <= keep_recent_turns + 2:
        return convo
    cutoff = len(convo) - keep_recent_turns
    compacted: List[Dict[str, Any]] = []
    for idx, msg in enumerate(convo):
        if idx < cutoff and msg.get("role") == "user":
            parts = msg.get("parts") or []
            if parts and all(isinstance(p, dict) and "functionResponse" in p for p in parts):
                new_parts = []
                for p in parts:
                    fr = p["functionResponse"]
                    res = (fr.get("response") or {}).get("result")
                    if isinstance(res, dict) and len(json.dumps(res, ensure_ascii=False)) > 900:
                        slim = {
                            "ok": res.get("ok"),
                            "file": res.get("file"),
                            "total_lines": res.get("total_lines"),
                            "start_line": res.get("start_line"),
                            "end_line": res.get("end_line"),
                            "count": res.get("count"),
                            "summary": str(res.get("text") or res.get("content") or res.get("error") or "")[:450] + "... [da nen buoc cu]",
                        }
                        new_parts.append({"functionResponse": {"name": fr.get("name"), "response": {"result": slim}}})
                    else:
                        new_parts.append(p)
                compacted.append({"role": "user", "parts": new_parts})
                continue
        compacted.append(msg)
    return compacted


def _compact_old_openai_tool_messages(messages: List[Dict[str, Any]], keep_recent: int = 8) -> List[Dict[str, Any]]:
    if len(messages) <= keep_recent + 2:
        return messages
    cutoff = len(messages) - keep_recent
    out: List[Dict[str, Any]] = []
    for idx, m in enumerate(messages):
        if idx < cutoff and m.get("role") == "tool":
            content = str(m.get("content") or "")
            if len(content) > 900:
                try:
                    parsed = json.loads(content)
                    if isinstance(parsed, dict):
                        slim = {
                            "ok": parsed.get("ok"),
                            "file": parsed.get("file"),
                            "count": parsed.get("count"),
                            "summary": str(parsed.get("text") or parsed.get("content") or parsed.get("error") or "")[:450] + "... [da nen buoc cu]",
                        }
                        m = {**m, "content": json.dumps(slim, ensure_ascii=False)}
                except Exception:
                    m = {**m, "content": content[:450] + "... [da nen buoc cu]"}
        out.append(m)
    return out


def _register_builtin_tools(reg: ToolRegistry) -> None:
    def _h_list_files(args: Dict[str, Any]) -> Dict[str, Any]:
        pattern = str(args.get("pattern") or "").strip().lower()
        subdir = str(args.get("subdir") or "").strip().replace("\\", "/").lower()
        idx = _get_code_index(ttl=5.0)
        matched: List[str] = []
        for rel in sorted(idx.keys()):
            rel_low = rel.lower()
            if subdir and not rel_low.startswith(subdir):
                continue
            if pattern and not (fnmatch.fnmatch(Path(rel).name.lower(), pattern) or fnmatch.fnmatch(rel_low, pattern)):
                continue
            matched.append(rel)
        return {"ok": True, "count": len(matched), "files": matched[:120]}

    def _h_get_file_outline(args: Dict[str, Any]) -> Dict[str, Any]:
        return get_file_outline(str(args.get("path") or ""))

    def _h_read_file(args: Dict[str, Any]) -> Dict[str, Any]:
        s = int(args.get("start_line") or 1)
        e = int(args.get("end_line") or (s + 199))
        return read_file_snippet(str(args.get("path") or ""), s, e, max_chars=12000)

    def _h_search_code(args: Dict[str, Any]) -> Dict[str, Any]:
        return search_codebase_deep(
            query=str(args.get("query") or ""),
            path_filter=str(args.get("path_filter") or ""),
            context_lines=int(args.get("context_lines") if args.get("context_lines") is not None else 2),
            max_results=25,
        )

    def _h_edit_file(args: Dict[str, Any]) -> Dict[str, Any]:
        path = str(args.get("path") or "")
        edits = args.get("edits")
        if not isinstance(edits, list) or not edits:
            edits = [{
                "search": str(args.get("search") or ""),
                "replace": str(args.get("replace") if args.get("replace") is not None else ""),
            }]
        targets = args.get("test_targets")
        t_list = [str(x) for x in targets] if isinstance(targets, list) else None
        return _execute_staged_patch_pipeline(
            [{"action": "edit", "file": path, "edits": edits}],
            summary=str(args.get("summary") or f"Sua {path}"),
            confirmed=reg.is_current_confirmed(),
            test_targets=t_list,
        )

    def _h_apply_patch_batch(args: Dict[str, Any]) -> Dict[str, Any]:
        ops_raw = args.get("operations") or []
        if not isinstance(ops_raw, list) or not ops_raw:
            return {"ok": False, "stage": "patch", "error": "Thieu danh sach operations de va batch."}
        ops: List[Dict[str, Any]] = []
        for item in ops_raw:
            if not isinstance(item, dict):
                continue
            op_copy = dict(item)
            if "path" in op_copy and "file" not in op_copy:
                op_copy["file"] = op_copy.pop("path")
            ops.append(op_copy)
        targets = args.get("test_targets")
        t_list = [str(x) for x in targets] if isinstance(targets, list) else None
        return _execute_staged_patch_pipeline(
            ops,
            summary=str(args.get("summary") or "Cap nhat batch qua Staging"),
            confirmed=reg.is_current_confirmed(),
            test_targets=t_list,
        )

    def _h_write_file(args: Dict[str, Any]) -> Dict[str, Any]:
        path = str(args.get("path") or "")
        targets = args.get("test_targets")
        t_list = [str(x) for x in targets] if isinstance(targets, list) else None
        return _execute_staged_patch_pipeline(
            [{"action": "create", "file": path, "content": str(args.get("content") or "")}],
            summary=str(args.get("summary") or f"Ghi {path}"),
            confirmed=reg.is_current_confirmed(),
            test_targets=t_list,
        )

    def _h_delete_files(args: Dict[str, Any]) -> Dict[str, Any]:
        paths = args.get("paths") or []
        if isinstance(paths, str):
            paths = [paths]
        ops, skipped = [], []
        for p_str in paths:
            target = resolve_project_file(str(p_str))
            if not target or not target.is_file():
                skipped.append(f"{p_str} (khong ton tai)")
                continue
            if target.name.lower() in PROTECTED_DELETE_NAMES:
                skipped.append(f"{_rel_str(target)} (file he thong duoc bao ve)")
                continue
            ops.append({"action": "delete_file", "file": _rel_str(target)})
        if not ops:
            return {"ok": False, "deleted": [], "skipped": skipped, "error": "Khong co file hop le nao de xoa."}
        res = _execute_staged_patch_pipeline(
            ops,
            summary=str(args.get("summary") or "Xoa file"),
            confirmed=reg.is_current_confirmed(),
        )
        res["skipped"] = skipped
        return res

    def _h_check_syntax(_args: Dict[str, Any]) -> Dict[str, Any]:
        return check_project_health()

    def _h_rollback(_args: Dict[str, Any]) -> Dict[str, Any]:
        return rollback_last_edit()

    def _h_run_readonly_test(args: Dict[str, Any]) -> Dict[str, Any]:
        cmd = str(args.get("command") or "").strip()
        ok_cmd, err_cmd, argv = is_safe_readonly_test_command(cmd)
        if not ok_cmd:
            return {"ok": False, "stage": "readonly_test", "error": err_cmd}
        exe_stem = Path(argv[0]).stem.lower()
        if exe_stem == "pytest":
            run_argv = [sys.executable, "-m", "pytest", *argv[1:]]
        elif exe_stem in ("python", "python3", "py"):
            run_argv = [sys.executable, *argv[1:]]
        else:
            run_argv = argv
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.setdefault("LUMI_OFFLINE_ONLY", "1")
        env.setdefault("LUMI_TEST_MODE", "1")
        try:
            proc = subprocess.run(
                run_argv,
                shell=False,
                cwd=str(PROJECT_ROOT),
                env=env,
                capture_output=True,
                text=True,
                timeout=35,
            )
            return {
                "ok": proc.returncode == 0,
                "stage": "readonly_test",
                "command": cmd,
                "returncode": proc.returncode,
                "stdout": (proc.stdout or "")[-2500:],
                "stderr": (proc.stderr or "")[-1200:],
                "error": "" if proc.returncode == 0 else ((proc.stderr or proc.stdout or "Test that bai")[-600:]),
            }
        except Exception as exc:
            return {"ok": False, "stage": "readonly_test", "command": cmd, "error": str(exc)}

    def _h_list_capabilities(_args: Dict[str, Any]) -> Dict[str, Any]:
        caps = reg.list_capabilities()
        total = sum(len(v) for v in caps.values())
        return {"ok": True, "total_tools": total, "groups": caps}

    reg.register("list_files", "files_and_code", "Liệt kê file thực tế trong dự án theo pattern (*.txt, *.py...) hoặc thư mục con.", {
        "type": "OBJECT",
        "properties": {
            "pattern": {"type": "STRING", "description": "Mẫu lọc glob, ví dụ '*.txt' hoặc '*.py'."},
            "subdir": {"type": "STRING", "description": "Thư mục con, ví dụ 'lumi_os/ai' hoặc 'data'."},
        },
    }, _h_list_files, risk_level="safe")

    reg.register("get_file_outline", "files_and_code", "Xem bản đồ cấu trúc file lớn (class, hàm, method, tiêu đề kèm số dòng) trước khi đọc chi tiết.", {
        "type": "OBJECT",
        "properties": {"path": {"type": "STRING", "description": "Đường dẫn file cần lập bản đồ cấu trúc."}},
        "required": ["path"],
    }, _h_get_file_outline, risk_level="safe")

    reg.register("read_file", "files_and_code", "Đọc sâu nội dung file theo khoảng dòng (tối đa 250 dòng / 12.000 ký tự mỗi lượt, trả về has_more và next_start_line để đọc tiếp).", {
        "type": "OBJECT",
        "properties": {
            "path": {"type": "STRING"},
            "start_line": {"type": "INTEGER"},
            "end_line": {"type": "INTEGER"},
        },
        "required": ["path"],
    }, _h_read_file, risk_level="safe")

    reg.register("search_code", "files_and_code", "Tìm kiếm sâu từ khóa/tên hàm/biến trên toàn mã nguồn kèm dòng ngữ cảnh xung quanh (grep -C), hỗ trợ lọc theo đường dẫn.", {
        "type": "OBJECT",
        "properties": {
            "query": {"type": "STRING"},
            "path_filter": {"type": "STRING", "description": "Tùy chọn lọc đường dẫn, ví dụ 'lumi_os/ai' hoặc '.js'."},
            "context_lines": {"type": "INTEGER", "description": "Số dòng ngữ cảnh trên/dưới (0-5, mặc định 2)."},
        },
        "required": ["query"],
    }, _h_search_code, risk_level="safe")

    reg.register("edit_file", "files_and_code", "Vá chính xác đoạn code qua StagingPatchTransaction (cô lập Staging + Verify Gate + snapshot Manifest UUID/SHA-256).", {
        "type": "OBJECT",
        "properties": {
            "path": {"type": "STRING"},
            "search": {"type": "STRING", "description": "Đoạn code gốc nguyên văn cần thay (duy nhất 1 vị trí)."},
            "replace": {"type": "STRING", "description": "Đoạn code thay thế giữ đúng thụt lề."},
            "summary": {"type": "STRING"},
        },
        "required": ["path", "search", "replace"],
    }, _h_edit_file, risk_level="safe")

    reg.register("apply_patch_batch", "files_and_code", "Vá đồng bộ nhiều file/đoạn code trong 1 giao dịch StagingPatchTransaction có Verify Gate trước khi commit.", {
        "type": "OBJECT",
        "properties": {
            "operations": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "action": {"type": "STRING"},
                        "file": {"type": "STRING"},
                        "edits": {"type": "ARRAY", "items": {"type": "OBJECT"}},
                        "content": {"type": "STRING"},
                    },
                },
            },
            "summary": {"type": "STRING"},
        },
        "required": ["operations"],
    }, _h_apply_patch_batch, risk_level="safe")

    reg.register("write_file", "files_and_code", "Tạo file mới hoặc ghi đè toàn bộ nội dung file qua Staging (yêu cầu xác nhận người dùng).", {
        "type": "OBJECT",
        "properties": {
            "path": {"type": "STRING"},
            "content": {"type": "STRING"},
            "summary": {"type": "STRING"},
        },
        "required": ["path", "content"],
    }, _h_write_file, risk_level="dangerous")

    reg.register("delete_files", "files_and_code", "Xóa một hoặc nhiều file không cần thiết qua Staging sau khi đã sao lưu (yêu cầu xác nhận người dùng).", {
        "type": "OBJECT",
        "properties": {
            "paths": {"type": "ARRAY", "items": {"type": "STRING"}},
            "summary": {"type": "STRING"},
        },
        "required": ["paths"],
    }, _h_delete_files, risk_level="dangerous")

    reg.register("check_syntax", "files_and_code", "Kiểm tra lỗi cú pháp toàn bộ file Python, JSON, YAML, JS, HTML và khóa giọng tiếng Việt trong dự án.", {
        "type": "OBJECT", "properties": {},
    }, _h_check_syntax, risk_level="safe")

    reg.register("rollback_last_change", "files_and_code", "Hoàn tác lần sửa/xóa file gần nhất từ Transaction Manifest.", {
        "type": "OBJECT", "properties": {},
    }, _h_rollback, risk_level="safe")

    reg.register(
        "run_readonly_test",
        SAFE_READONLY_TEST_GROUP,
        "Chạy lệnh kiểm thử chỉ đọc an toàn (pytest, python -m pytest/unittest/py_compile, node --check) để tự kiểm chứng mà không cần xác nhận.",
        {
            "type": "OBJECT",
            "properties": {
                "command": {
                    "type": "STRING",
                    "description": "Ví dụ: 'pytest tests/test_lumi_agent_core.py -q' hoặc 'python -m py_compile lumi_os/ai/engine.py'.",
                },
            },
            "required": ["command"],
        },
        _h_run_readonly_test,
        risk_level="safe_readonly_test",
    )

    reg.register("list_capabilities", "system_core", "Tự kiểm tra danh sách toàn bộ công cụ và plugin hiện có của Lumi theo từng nhóm.", {
        "type": "OBJECT", "properties": {},
    }, _h_list_capabilities, risk_level="safe")

    def _h_system_info(_args: Dict[str, Any]) -> Dict[str, Any]:
        usage = shutil.disk_usage(str(PROJECT_ROOT))
        return {
            "ok": True,
            "os": f"{platform.system()} {platform.release()}",
            "python": platform.python_version(),
            "cpu_count": os.cpu_count(),
            "disk_free_gb": round(usage.free / (1024 ** 3), 2),
            "disk_total_gb": round(usage.total / (1024 ** 3), 2),
            "project_root": str(PROJECT_ROOT),
        }

    def _h_open_app_or_url(args: Dict[str, Any]) -> Dict[str, Any]:
        target = str(args.get("target") or "").strip()
        if not target:
            return {"ok": False, "error": "Thieu ten ung dung hoac URL."}
        if target.startswith(("http://", "https://")):
            if os.name == "nt":
                os.startfile(target)  # type: ignore[attr-defined]
                return {"ok": True, "opened": target}
            return {"ok": False, "error": "Chi ho tro mo trinh duyet tren Windows."}
        exe = ALLOWED_APPS.get(target.lower())
        if not exe:
            return {"ok": False, "error": f"Ung dung '{target}' khong nam trong danh sach an toan ({', '.join(sorted(ALLOWED_APPS.keys()))})."}
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", "", exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"ok": True, "opened": exe}
        return {"ok": False, "error": "Chi ho tro mo ung dung desktop tren Windows."}

    def _h_run_safe_command(args: Dict[str, Any]) -> Dict[str, Any]:
        cmd = str(args.get("command") or "").strip()
        if not cmd:
            return {"ok": False, "error": "Thieu lenh can chay."}
        if BLOCKED_CMD_PATTERNS.search(cmd) or any(tok in cmd for tok in ("&&", "||", ";", "|", "`", "$(", ">", "<")):
            return {"ok": False, "error": "Lenh bi chan vi chua cu phap shell hoac thao tac nguy hiem."}
        try:
            argv = shlex.split(cmd, posix=(os.name != "nt"))
        except ValueError as exc:
            return {"ok": False, "error": f"Cu phap lenh khong hop le: {exc}"}
        if not argv:
            return {"ok": False, "error": "Lenh rong."}
        exe_base = Path(argv[0]).stem.lower()
        if exe_base not in SAFE_EXEC_ALLOWLIST:
            return {
                "ok": False,
                "error": f"Lenh '{argv[0]}' khong nam trong danh sach cho phep ({', '.join(sorted(SAFE_EXEC_ALLOWLIST))}).",
            }
        try:
            proc = subprocess.run(
                argv, shell=False, cwd=str(PROJECT_ROOT),
                capture_output=True, text=True, timeout=20,
            )
            return {
                "ok": proc.returncode == 0,
                "returncode": proc.returncode,
                "stdout": (proc.stdout or "")[-2500:],
                "stderr": (proc.stderr or "")[-1200:],
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    reg.register("get_system_info", "pc_control", "Xem thông tin thực tế của máy tính (hệ điều hành, CPU, dung lượng ổ đĩa trống, Python).", {
        "type": "OBJECT", "properties": {},
    }, _h_system_info, risk_level="safe")

    reg.register("open_app_or_url", "pc_control", "Mở ứng dụng Windows an toàn (notepad, calc, explorer, chrome, edge, vscode...) hoặc mở một đường link https://.", {
        "type": "OBJECT",
        "properties": {"target": {"type": "STRING", "description": "Tên ứng dụng hoặc URL https://."}},
        "required": ["target"],
    }, _h_open_app_or_url, risk_level="safe")

    reg.register("run_safe_command", "pc_control", "Chạy lệnh hệ thống (python, git, npm...) không qua shell trong thư mục dự án (lệnh kiểm thử chỉ đọc tự động an toàn, lệnh khác cần xác nhận).", {
        "type": "OBJECT",
        "properties": {"command": {"type": "STRING", "description": "Lệnh cần chạy, ví dụ 'git status'."}},
        "required": ["command"],
    }, _h_run_safe_command, risk_level="dangerous")

    def _h_web_search(args: Dict[str, Any]) -> Dict[str, Any]:
        q = str(args.get("query") or "").strip()
        if not q:
            return {"ok": False, "error": "Thieu tu khoa tim kiem."}
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote_plus(q)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw_html = resp.read().decode("utf-8", errors="ignore")
            links = re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', raw_html, flags=re.S)
            snips = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', raw_html, flags=re.S)
            items = []
            for i in range(min(6, len(links))):
                href, raw_t = links[i]
                t = html.unescape(re.sub(r"<[^>]+>", "", raw_t)).strip()
                s = html.unescape(re.sub(r"<[^>]+>", "", snips[i])).strip() if i < len(snips) else ""
                items.append({"title": t, "url": html.unescape(href), "snippet": s})
            return {"ok": True, "query": q, "results": items}
        except Exception as exc:
            return {"ok": False, "error": f"Khong tim kiem duoc Internet: {exc}"}

    def _h_fetch_webpage(args: Dict[str, Any]) -> Dict[str, Any]:
        url = str(args.get("url") or "").strip()
        ok, err = _is_safe_public_url(url)
        if not ok:
            return {"ok": False, "error": err}
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read(250_000).decode("utf-8", errors="ignore")
            cleaned = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
            cleaned = html.unescape(re.sub(r"<[^>]+>", " ", cleaned))
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            return {"ok": True, "url": url, "length": len(cleaned), "content": cleaned[:8000]}
        except Exception as exc:
            return {"ok": False, "error": f"Khong doc duoc trang web: {exc}"}

    def _h_search_local_docs(args: Dict[str, Any]) -> Dict[str, Any]:
        q = str(args.get("query") or "").strip()
        try:
            from lumi_os.ai.offline_rag import DEFAULT_DB_PATH, search_context
            ctx = search_context(DEFAULT_DB_PATH, q, top_k=6)
            return {"ok": True, "found": bool(ctx), "content": ctx or "Khong tim thay doan phu hop trong data/knowledge_docs."}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    reg.register("web_search", "internet_and_knowledge", "Tìm kiếm thông tin mới nhất trên Internet (trả về tiêu đề, URL và mô tả ngắn).", {
        "type": "OBJECT",
        "properties": {"query": {"type": "STRING"}},
        "required": ["query"],
    }, _h_web_search, risk_level="safe")

    reg.register("fetch_webpage", "internet_and_knowledge", "Đọc sâu nội dung văn bản của một trang web công khai (https://) sau khi tìm thấy URL từ web_search.", {
        "type": "OBJECT",
        "properties": {"url": {"type": "STRING", "description": "Địa chỉ https:// cần đọc nội dung."}},
        "required": ["url"],
    }, _h_fetch_webpage, risk_level="safe")

    reg.register("search_local_docs", "internet_and_knowledge", "Tra cứu tài liệu nội bộ của người dùng trong data/knowledge_docs bằng SQLite FTS5 BM25.", {
        "type": "OBJECT",
        "properties": {"query": {"type": "STRING"}},
        "required": ["query"],
    }, _h_search_local_docs, risk_level="safe")


_register_builtin_tools(REGISTRY)

_CONFIRM_PHRASES_RE = re.compile(
    r"^(?:"
    r"xác nhận(?:\s+(?:thực hiện|thực thi|làm|chạy|xóa|sửa|ghi|đi|luôn|ngay))?"
    r"|đồng ý(?:\s+(?:thực hiện|thực thi|làm|chạy|xóa|sửa|ghi|đi|luôn))?"
    r"|chấp nhận(?:\s+(?:làm|xóa|sửa))?"
    r"|(?:ok|oke|okay|yes|uk|ừ|ừm|có)(?:\s+(?:xác nhận|đồng ý|làm|chạy|xóa|sửa|tiến hành|áp dụng|thực hiện|đi|luôn))*"
    r"|(?:cứ|hãy)?\s*(?:thực hiện|thực thi|chạy|làm|xóa|sửa|áp dụng|tiến hành)(?:\s+(?:đi|luôn|ngay))?"
    r"|được\s+rồi\s+(?:làm|chạy|xóa|sửa)\s+đi"
    r"|đúng\s+rồi(?:\s+(?:làm|chạy|xóa|sửa)\s+đi)?"
    r"|confirm|proceed|approve|go\s+ahead|do\s+it|sure|yes\s+please"
    r")$"
)

_CANCEL_ALL_PHRASES_RE = re.compile(
    r"^(?:(?:hủy|bỏ)\s+(?:tất\s+cả|hết|toàn\s+bộ)|cancel\s+all|clear\s+all)(?:\s+(?:đi|luôn|ngay))?$"
)

_CANCEL_PHRASES_RE = re.compile(
    r"^(?:"
    r"hủy(?:\s+(?:bỏ|đi|thao\s+tác|lệnh))?"
    r"|không(?:\s+(?:cần|làm(?:\s+nữa)?|đồng\s+ý|xóa|sửa))?"
    r"|ko|k|no|nope|cancel|abort|never\s*mind"
    r"|thôi(?:\s+(?:bỏ(?:\s+qua)?|không|dừng|đi))?"
    r"|bỏ(?:\s+(?:qua|đi))?"
    r"|dừng(?:\s+(?:lại|đi))?"
    r"|đừng(?:\s+(?:làm|xóa|sửa|chạy))?"
    r"|từ\s+chối"
    r")$"
)


def _normalize_confirm_utterance(user_text: str) -> str:
    txt = str(user_text or "").strip().lower()
    txt = re.sub(r"[.!?…,;:\"'`]+$", "", txt).strip()
    txt = re.sub(r"\s+", " ", txt)
    # Loai bo tu dem lich su o cuoi cau de bat tu nhien ("ok làm đi nhé", "hủy bỏ nha", "xác nhận ạ")
    for _ in range(2):
        txt = re.sub(r"\s+(?:nhé|nha|nhỉ|ạ|giúp\s+mình|giúp\s+tôi|hộ\s+mình|please)$", "", txt).strip()
    return txt


def try_handle_pending_confirmation(user_text: str, session_key: str = "default") -> Optional[Dict[str, Any]]:
    if not REGISTRY.has_pending(session_key):
        return None
    norm = _normalize_confirm_utterance(user_text)
    if not norm:
        return None

    if _CANCEL_ALL_PHRASES_RE.fullmatch(norm):
        cleared_list = REGISTRY.clear_all_pending(session_key)
        return {
            "ok": True,
            "cleared_count": len(cleared_list),
            "text": f"Mình đã hủy toàn bộ {len(cleared_list)} thao tác đang chờ trong hàng đợi, không có dữ liệu nào bị thay đổi bạn nhé.",
        }

    if _CONFIRM_PHRASES_RE.fullmatch(norm):
        res = REGISTRY.confirm_and_execute_pending(session_key)
        if not res:
            return None
        tool_name = res.get("confirmed_tool", "thao tác")
        rem = int(res.get("remaining_pending") or 0)
        next_p = res.get("next_pending")
        next_hint = ""
        if rem > 0 and isinstance(next_p, dict):
            next_hint = f" Trong hàng đợi còn {rem} thao tác tiếp theo ('{next_p.get('tool')}'), bạn nhắn 'xác nhận' để chạy tiếp hoặc 'hủy' để bỏ qua nhé."
        if res.get("ok"):
            files = res.get("files") or []
            detail = f" ({', '.join(files)})" if files else ""
            return {
                "ok": True,
                "result": res,
                "text": (
                    f"Mình đã thực thi xong {tool_name}{detail} qua Staging & Test Gate và đã sao lưu an toàn. "
                    f"Nếu cần quay lại bản cũ bạn chỉ cần nói hoàn tác nhé.{next_hint}"
                ),
            }
        return {
            "ok": False,
            "result": res,
            "text": f"Không thể thực thi {tool_name}: {res.get('error', 'lỗi không xác định')}.{next_hint}",
        }

    if _CANCEL_PHRASES_RE.fullmatch(norm):
        cleared = REGISTRY.clear_pending(session_key)
        t_name = (cleared or {}).get("tool", "thao tác")
        rem = REGISTRY.pending_count(session_key)
        next_p = REGISTRY.get_pending(session_key)
        next_hint = ""
        if rem > 0 and isinstance(next_p, dict):
            next_hint = f" Trong hàng đợi vẫn còn {rem} thao tác tiếp theo ('{next_p.get('tool')}'), bạn nhắn 'xác nhận' hoặc 'hủy' nhé."
        return {
            "ok": True,
            "text": f"Mình đã hủy {t_name}, không có dữ liệu nào bị thay đổi bạn nhé.{next_hint}",
        }
    return None


def _build_deep_agent_protocol() -> str:
    return (
        "\n\nQUY TRÌNH AGENT 5 PHA KHÉP KÍN & ĐỌC SÂU (BẮT BUỘC TUYỆT ĐỐI):\n"
        "0. TỰ NHẬN THỨC MÃ NGUỒN CỦA CHÍNH MÌNH (ROBOT LUMI):\n"
        "   - Bạn chính là Robot Lumi đang chạy trực tiếp từ thư mục dự án robot-lumi-ui (gồm lumi_os/, config/, tests/, web/).\n"
        "   - Khi người dùng nói 'code đang có', 'code hiện tại', 'code của bạn', 'tối ưu code', 'sửa code bản thân': PHẢI gọi ngay `list_files`, `search_code`, `get_file_outline`, `read_file` để đọc mã nguồn thật.\n"
        "1. PHA 1 — PHÁT HIỆN (AST/SEARCH): Dùng `list_files` / `search_code` / `get_file_outline` / `read_file` để đọc trọn vẹn ngữ cảnh trước khi kết luận hay sửa.\n"
        "2. PHA 2 & 3 — CÔ LẬP STAGING & TẠO BẢN VÁ: Khi sửa/tạo code, dùng `edit_file` hoặc `apply_patch_batch`. Các tool này tự động chạy qua `StagingPatchTransaction` trong thư mục tạm cô lập và đối chiếu vị trí duy nhất (bảo toàn thụt lề + CRLF/LF).\n"
        "3. PHA 4 — TEST GATE: Mọi bản vá đều phải vượt qua Verify Gate trong Staging (`py_compile`, AST/import cô lập, `node --check`, JSON/YAML, `pytest` mục tiêu). Có thể dùng `run_readonly_test` (`pytest`, `unittest`, `py_compile`, `node --check`) để tự kiểm chứng chỉ đọc bất cứ lúc nào.\n"
        "4. PHA 5 — ÁP DỤNG HOẶC ROLLBACK & NGẮT MẠCH:\n"
        "   - Nếu Test Gate thất bại: phân tích nguyên nhân gốc + diff thất bại rồi tự sửa tối đa 2 vòng; nếu lỗi lặp lại cùng chữ ký phải dừng và báo trung thực nguyên nhân gốc kèm diff thất bại.\n"
        "   - TUYỆT ĐỐI KHÔNG bịa đã sửa/đã chạy nếu tool không trả `ok: true`.\n"
        "   - Nếu tool trả về `status='confirmation_required'`: báo rõ chi tiết thao tác trong hàng đợi và mời người dùng nhắn 'xác nhận' hoặc 'hủy'."
    )


def _format_confirmation_pause_message(fn_name: str, result: Dict[str, Any]) -> str:
    q_size = int(result.get("queue_size") or 1)
    ttl = int(result.get("expires_in_sec") or 300)
    detail = str(result.get("error") or result.get("message") or "").strip()
    return (
        f"Thao tác '{fn_name}' cần bạn xác nhận trước khi thực thi (hàng đợi #{q_size}, hiệu lực {ttl}s). "
        f"{detail}\nHãy nhắn 'xác nhận' để chạy hoặc 'hủy' để bỏ qua."
    ).strip()


def run_gemini_agent_with_tools(
    api_key: str,
    model_name: str,
    system_prompt: str,
    contents: List[Dict[str, Any]],
    temperature: float = 0.3,
    max_output_tokens: int = 3200,
    max_tool_rounds: int = MAX_TOOL_CALLS,
    timeout: float = 30.0,
    session_key: str = "default",
    on_stream_chunk: Optional[Callable[[str, str], None]] = None,
    circuit_breaker: Optional[AgentCircuitBreaker] = None,
) -> Tuple[str, List[str], str]:
    declarations = REGISTRY.get_gemini_declarations()
    deep_mode = _is_deep_task(contents)
    full_sys = (system_prompt or "").strip() + _build_deep_agent_protocol()
    cb = circuit_breaker or AgentCircuitBreaker(
        max_repair_rounds=MAX_REPAIR_ROUNDS,
        max_tool_calls=min(MAX_TOOL_CALLS, max(1, int(max_tool_rounds))),
    )

    try:
        if deep_mode:
            _set_live_status(True, step=1, tool="", detail="phân tích yêu cầu", reset=True)
        return _run_gemini_agent_loop_inner(
            api_key, model_name, full_sys, declarations, contents, deep_mode,
            temperature, max_output_tokens, min(MAX_TOOL_CALLS, max(1, int(max_tool_rounds))),
            timeout, session_key, on_stream_chunk, cb,
        )
    finally:
        _set_live_status(False, step=_LIVE_AGENT_STATUS.get("step", 0), tool="", detail="")


def _run_gemini_agent_loop_inner(
    api_key: str,
    model_name: str,
    full_sys: str,
    declarations: List[Dict[str, Any]],
    contents: List[Dict[str, Any]],
    deep_mode: bool,
    temperature: float,
    max_output_tokens: int,
    max_tool_rounds: int,
    timeout: float,
    session_key: str,
    on_stream_chunk: Optional[Callable[[str, str], None]],
    cb: AgentCircuitBreaker,
) -> Tuple[str, List[str], str]:
    fast_model = model_name.replace("models/", "").strip()
    deep_model = (os.getenv("GEMINI_DEEP_MODEL") or "gemini-3-flash-preview").replace("models/", "").strip()
    deep_model_ok = bool(deep_model)
    convo = list(contents)
    used_tools: List[str] = []
    allow_thinking_budget = True
    force_tool_once = False

    for round_idx in range(max_tool_rounds):
        if not cb.can_call_more_tools():
            msg = cb.format_trip_message()
            _emit_stream_chunk(on_stream_chunk, msg, msg)
            return msg, used_tools, cb.trip_reason

        use_deep_mode = deep_mode or round_idx >= 1
        active_model = deep_model if (use_deep_mode and deep_model_ok) else fast_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{active_model}:generateContent?key={api_key}"
        use_deep_thinking = allow_thinking_budget and use_deep_mode
        _fc_forced = force_tool_once
        force_tool_once = False
        gen_cfg: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens if (deep_mode or round_idx >= 1) else min(max_output_tokens, 1600),
            "thinkingConfig": {"thinkingBudget": 2048 if use_deep_thinking else 0},
        }
        payload: Dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": full_sys}]},
            "contents": _compact_old_tool_responses(convo, keep_recent_turns=8),
            "tools": [{"functionDeclarations": declarations}],
            "toolConfig": {"functionCallingConfig": {"mode": ("ANY" if _fc_forced else "AUTO")}},
            "generationConfig": gen_cfg,
        }

        def _post(p_dict: Dict[str, Any]) -> Dict[str, Any]:
            req = urllib.request.Request(
                url,
                data=json.dumps(p_dict).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))

        try:
            data = _post(payload)
        except urllib.error.HTTPError as he:
            if active_model != fast_model and he.code in (400, 403, 404, 429, 500, 503):
                deep_model_ok = False
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{fast_model}:generateContent?key={api_key}"
                payload["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}
                try:
                    data = _post(payload)
                except Exception as exc2:
                    return "", used_tools, f"HTTP {he.code} -> fallback failed ({exc2})"
            elif he.code == 400 and use_deep_thinking:
                allow_thinking_budget = False
                payload["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}
                try:
                    data = _post(payload)
                except Exception as exc2:
                    return "", used_tools, f"HTTP 400 ({exc2})"
            else:
                return "", used_tools, f"HTTP {he.code}"
        except Exception as exc:
            return "", used_tools, str(exc)[:140]

        candidates = data.get("candidates") or []
        if not candidates:
            return "", used_tools, "Empty candidates"

        parts = (candidates[0].get("content") or {}).get("parts") or []
        fn_calls = [p["functionCall"] for p in parts if isinstance(p, dict) and "functionCall" in p]
        text_parts = [str(p.get("text") or "") for p in parts if isinstance(p, dict) and p.get("text") and not p.get("thought")]

        if not fn_calls:
            final_text = "".join(text_parts).strip()
            if not used_tools and round_idx == 0 and final_text and FAKE_PROMISE_RE.search(final_text):
                convo.append({"role": "model", "parts": parts})
                convo.append({
                    "role": "user",
                    "parts": [{
                        "text": "HỆ THỐNG: Không được nói 'mình đang làm / bạn chờ một xíu' mà không gọi công cụ. Hãy GỌI CÔNG CỤ THỰC TẾ NGAY BÂY GIỜ (list_files, search_code, get_file_outline, read_file, run_readonly_test) để làm xong rồi mới báo kết quả thật."
                    }],
                })
                force_tool_once = True
                _set_live_status(True, step=1, tool="", detail="ép thực thi công cụ thật", reset=True)
                continue
            if final_text:
                _emit_stream_chunk(on_stream_chunk, final_text, final_text)
            return final_text, used_tools, ""

        convo.append({"role": "model", "parts": parts})
        response_parts: List[Dict[str, Any]] = []
        pending_pause_msg = ""
        for fc in fn_calls:
            if not cb.can_call_more_tools():
                msg = cb.format_trip_message()
                _emit_stream_chunk(on_stream_chunk, msg, msg)
                return msg, used_tools, cb.trip_reason

            fn_name = str(fc.get("name") or "")
            fn_args = fc.get("args") or {}
            used_tools.append(fn_name)
            _det = str(fn_args.get("path") or fn_args.get("query") or fn_args.get("target") or fn_args.get("command") or fn_args.get("folder") or "")[:48]
            _set_live_status(True, step=len(used_tools), tool=fn_name, detail=_det, reset=(len(used_tools) == 1 and not deep_mode))
            result = REGISTRY.execute(fn_name, fn_args, session_key=session_key, confirmed=False)
            response_parts.append({"functionResponse": {"name": fn_name, "response": {"result": result}}})

            if result.get("status") == "confirmation_required":
                pending_pause_msg = _format_confirmation_pause_message(fn_name, result)

            if cb.record_outcome(fn_name, fn_args, result) and cb.trip_reason in (
                "repeated_error_signature",
                "max_repair_rounds_exceeded",
                "max_tool_calls_exceeded",
            ):
                msg = cb.format_trip_message()
                _emit_stream_chunk(on_stream_chunk, msg, msg)
                return msg, used_tools, cb.trip_reason

        if pending_pause_msg:
            _emit_stream_chunk(on_stream_chunk, pending_pause_msg, pending_pause_msg)
            return pending_pause_msg, used_tools, ""

        convo.append({"role": "user", "parts": response_parts})

    msg = cb.format_trip_message()
    _emit_stream_chunk(on_stream_chunk, msg, msg)
    return msg, used_tools, cb.trip_reason or "max_tool_rounds"


def _normalize_openai_chat_url(raw_url: str) -> str:
    url = (raw_url or "https://api.openai.com/v1/chat/completions").strip()
    if "localhost:20128" in url:
        url = url.replace("localhost:20128", "127.0.0.1:20128")
    u = url.rstrip("/")
    if u.endswith("/chat/completions"):
        return u
    if u.endswith("/models"):
        u = u[: -len("/models")].rstrip("/")
    parsed = urllib.parse.urlparse(u)
    if not (parsed.path or "").strip("/"):
        return u + "/v1/chat/completions"
    return u + "/chat/completions"


def _parse_openai_tool_args(raw_args: Any) -> Dict[str, Any]:
    if isinstance(raw_args, dict):
        return raw_args
    txt = str(raw_args or "").strip()
    if not txt:
        return {}
    try:
        parsed = json.loads(txt)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def run_openai_agent_with_tools(
    api_key: str,
    model_name: str,
    base_url: str,
    system_prompt: str,
    messages: List[Dict[str, Any]],
    temperature: float = 0.25,
    max_output_tokens: int = 3200,
    max_tool_rounds: int = MAX_TOOL_CALLS,
    timeout: float = 35.0,
    session_key: str = "default",
    on_stream_chunk: Optional[Callable[[str, str], None]] = None,
    circuit_breaker: Optional[AgentCircuitBreaker] = None,
) -> Tuple[str, List[str], str]:
    """Vòng lặp Agent đa bước cho OpenAI / proxy tương thích (9Router, DeepSeek, Groq, vLLM...)."""
    tools_spec = REGISTRY.get_openai_tools()
    full_sys = (system_prompt or "").strip() + _build_deep_agent_protocol()
    url = _normalize_openai_chat_url(base_url)
    cb = circuit_breaker or AgentCircuitBreaker(
        max_repair_rounds=MAX_REPAIR_ROUNDS,
        max_tool_calls=min(MAX_TOOL_CALLS, max(1, int(max_tool_rounds))),
    )

    convo: List[Dict[str, Any]] = [{"role": "system", "content": full_sys}]
    for m in messages:
        role = m.get("role", "user")
        if role == "model":
            role = "assistant"
        convo.append({"role": role, "content": m.get("content", "")})

    used_tools: List[str] = []
    force_tool_once = False
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key or 'local-proxy'}",
        "User-Agent": "RobotLumi/11.0",
    }

    _set_live_status(True, step=1, tool="", detail="phân tích yêu cầu", reset=True)
    try:
        for round_idx in range(min(MAX_TOOL_CALLS, max(1, int(max_tool_rounds)))):
            if not cb.can_call_more_tools():
                msg = cb.format_trip_message()
                _emit_stream_chunk(on_stream_chunk, msg, msg)
                return msg, used_tools, cb.trip_reason

            payload: Dict[str, Any] = {
                "model": model_name,
                "messages": _compact_old_openai_tool_messages(convo, keep_recent=8),
                "tools": tools_spec,
                "tool_choice": "required" if force_tool_once else "auto",
                "max_tokens": max_output_tokens,
                "temperature": round(temperature, 2),
                "stream": False,
            }
            force_tool_once = False

            def _post_oai(p_dict: Dict[str, Any]) -> Dict[str, Any]:
                req = urllib.request.Request(
                    url,
                    data=json.dumps(p_dict).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))

            try:
                data = _post_oai(payload)
            except urllib.error.HTTPError as he:
                if he.code == 400 and payload.get("tool_choice") == "required":
                    payload["tool_choice"] = "auto"
                    try:
                        data = _post_oai(payload)
                    except Exception as exc2:
                        return "", used_tools, f"HTTP {he.code} ({exc2})"
                elif he.code == 400 and "max_tokens" in payload:
                    payload.pop("max_tokens", None)
                    payload["max_completion_tokens"] = max_output_tokens
                    try:
                        data = _post_oai(payload)
                    except Exception as exc2:
                        return "", used_tools, f"HTTP {he.code} ({exc2})"
                else:
                    return "", used_tools, f"HTTP {he.code}"
            except Exception as exc:
                return "", used_tools, str(exc)[:140]

            choices = data.get("choices") or []
            if not choices:
                return "", used_tools, "Empty choices"
            msg_obj = choices[0].get("message") or {}
            tool_calls = msg_obj.get("tool_calls") or []
            text_out = str(msg_obj.get("content") or "").strip()

            if not tool_calls:
                if not used_tools and round_idx == 0 and text_out and FAKE_PROMISE_RE.search(text_out):
                    convo.append({"role": "assistant", "content": text_out})
                    convo.append({
                        "role": "user",
                        "content": "HỆ THỐNG: Không được nói 'mình đang làm / bạn chờ một xíu' mà không gọi công cụ. Hãy GỌI CÔNG CỤ THỰC TẾ NGAY BÂY GIỜ (list_files, search_code, get_file_outline, read_file, run_readonly_test).",
                    })
                    force_tool_once = True
                    _set_live_status(True, step=1, tool="", detail="ép thực thi công cụ thật", reset=True)
                    continue
                if text_out:
                    _emit_stream_chunk(on_stream_chunk, text_out, text_out)
                return text_out, used_tools, ""

            assistant_msg: Dict[str, Any] = {
                "role": "assistant",
                "content": msg_obj.get("content") or "",
                "tool_calls": tool_calls,
            }
            convo.append(assistant_msg)
            pending_pause_msg = ""

            for tc in tool_calls:
                if not cb.can_call_more_tools():
                    msg = cb.format_trip_message()
                    _emit_stream_chunk(on_stream_chunk, msg, msg)
                    return msg, used_tools, cb.trip_reason

                fn_obj = tc.get("function") or {}
                fn_name = str(fn_obj.get("name") or "")
                fn_args = _parse_openai_tool_args(fn_obj.get("arguments"))
                call_id = str(tc.get("id") or f"call_{len(used_tools) + 1}")
                used_tools.append(fn_name)
                _det = str(fn_args.get("path") or fn_args.get("query") or fn_args.get("target") or fn_args.get("command") or fn_args.get("folder") or "")[:48]
                _set_live_status(True, step=len(used_tools), tool=fn_name, detail=_det, reset=False)

                result = REGISTRY.execute(fn_name, fn_args, session_key=session_key, confirmed=False)
                convo.append({
                    "role": "tool",
                    "tool_call_id": call_id,
                    "name": fn_name,
                    "content": json.dumps(result, ensure_ascii=False),
                })
                if result.get("status") == "confirmation_required":
                    pending_pause_msg = _format_confirmation_pause_message(fn_name, result)

                if cb.record_outcome(fn_name, fn_args, result) and cb.trip_reason in (
                    "repeated_error_signature",
                    "max_repair_rounds_exceeded",
                    "max_tool_calls_exceeded",
                ):
                    msg = cb.format_trip_message()
                    _emit_stream_chunk(on_stream_chunk, msg, msg)
                    return msg, used_tools, cb.trip_reason

            if pending_pause_msg:
                _emit_stream_chunk(on_stream_chunk, pending_pause_msg, pending_pause_msg)
                return pending_pause_msg, used_tools, ""

        msg = cb.format_trip_message()
        _emit_stream_chunk(on_stream_chunk, msg, msg)
        return msg, used_tools, cb.trip_reason or "max_tool_rounds"
    finally:
        _set_live_status(False, step=_LIVE_AGENT_STATUS.get("step", 0), tool="", detail="")


def _endpoint_alive_fast(url: str, timeout: float = 0.35) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def run_code_agent_workflow(
    user_text: str,
    system_prompt: str = "",
    history_messages: Optional[List[Dict[str, str]]] = None,
    session_key: str = "default",
    on_stream_chunk: Optional[Callable[[str, str], None]] = None,
    timeout: float = 35.0,
) -> Dict[str, Any]:
    """Điều phối vòng lặp Agent đa bước cho tác vụ kiểm tra/sửa/nâng cấp code qua Gemini hoặc OpenAI-compatible."""
    raw_order = os.environ.get("LLM_FAILOVER_ORDER", "gemini,openai")
    providers = [x.strip().lower() for x in raw_order.split(",") if x.strip() in ("gemini", "openai", "openai_compat")]
    if not providers:
        providers = ["gemini", "openai"]
    for fallback_p in ("gemini", "openai"):
        if fallback_p not in providers:
            providers.append(fallback_p)

    gemini_key = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY")
        or ""
    ).strip()
    gemini_model = (os.environ.get("GEMINI_MODEL") or "gemini-3-flash-preview").strip()

    openai_key = (os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "").strip()
    openai_url = (os.environ.get("OPENAI_BASE_URL") or os.environ.get("LLM_ENDPOINT") or "").strip()
    openai_model = (os.environ.get("LLM_MODEL") or "").strip() or (
        "gh/gpt-4o-mini" if "20128" in openai_url else "gpt-4o-mini"
    )
    is_local_oai = any(h in openai_url.lower() for h in ("127.0.0.1", "localhost", "::1"))
    can_oai = (
        _endpoint_alive_fast(openai_url)
        if is_local_oai
        else (bool(openai_key) and not openai_key.startswith(("your-", "sk-xxx", "placeholder")) and (openai_key.startswith(("sk-", "sess-", "gsk_")) or bool(openai_url)))
    )
    can_gem = bool(gemini_key) and gemini_key != "local_mock" and gemini_key.startswith(("AIza", "AQ."))

    gemini_contents: List[Dict[str, Any]] = []
    oai_messages: List[Dict[str, Any]] = []
    for m in (history_messages or [])[-8:]:
        txt = str(m.get("content") or "").strip()
        if not txt:
            continue
        r = "user" if m.get("role") == "user" else "assistant"
        oai_messages.append({"role": r, "content": txt})
        gemini_contents.append({"role": "user" if r == "user" else "model", "parts": [{"text": txt}]})
    oai_messages.append({"role": "user", "content": user_text})
    gemini_contents.append({"role": "user", "parts": [{"text": user_text}]})

    cb = AgentCircuitBreaker(max_repair_rounds=MAX_REPAIR_ROUNDS, max_tool_calls=MAX_TOOL_CALLS)
    last_err = ""

    for prov in providers:
        if prov == "gemini" and can_gem:
            text, tools_used, err = run_gemini_agent_with_tools(
                api_key=gemini_key,
                model_name=gemini_model,
                system_prompt=system_prompt,
                contents=gemini_contents,
                timeout=timeout,
                session_key=session_key,
                on_stream_chunk=on_stream_chunk,
                circuit_breaker=cb,
            )
            if text:
                return {
                    "ok": not cb.tripped,
                    "text": text,
                    "tools_used": tools_used,
                    "provider": "gemini",
                    "model": gemini_model,
                    "error": err,
                    "circuit_breaker": cb.to_dict(),
                }
            last_err = f"gemini: {err}"
        elif prov in ("openai", "openai_compat") and can_oai:
            text, tools_used, err = run_openai_agent_with_tools(
                api_key=openai_key or "local-proxy",
                model_name=openai_model,
                base_url=openai_url or "https://api.openai.com/v1/chat/completions",
                system_prompt=system_prompt,
                messages=oai_messages,
                timeout=timeout,
                session_key=session_key,
                on_stream_chunk=on_stream_chunk,
                circuit_breaker=cb,
            )
            if text:
                return {
                    "ok": not cb.tripped,
                    "text": text,
                    "tools_used": tools_used,
                    "provider": "openai",
                    "model": openai_model,
                    "error": err,
                    "circuit_breaker": cb.to_dict(),
                }
            last_err = f"openai: {err}"

    return {
        "ok": False,
        "text": "",
        "tools_used": [],
        "provider": "",
        "model": "",
        "error": last_err or "Chưa có cấu hình khóa API Gemini hoặc OpenAI-compatible đang hoạt động.",
        "circuit_breaker": cb.to_dict(),
    }
