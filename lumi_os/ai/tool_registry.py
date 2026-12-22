# -*- coding: utf-8 -*-
import datetime
import importlib.util
import json
import os
import shlex
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from lumi_os.ai.code_editor import PROJECT_ROOT

AUDIT_LOG_PATH = PROJECT_ROOT / "data" / "tool_audit.jsonl"
PLUGINS_DIR = PROJECT_ROOT / "lumi_os" / "ai" / "plugins"

DEFAULT_PENDING_TTL_SEC = 300.0
SAFE_RISK_LEVELS = {"safe", "safe_readonly_test"}
SAFE_READONLY_TEST_GROUP = "safe_readonly_tests"
SAFE_READONLY_PYTHON_MODULES = {"pytest", "unittest", "py_compile"}

_SHELL_META_TOKENS = ("&&", "||", ";", "|", "`", "$(", ">", "<", "\n", "\r")
_BLOCKED_NODE_FLAGS = {"-e", "--eval", "-p", "--print", "-i", "--interactive"}


def is_safe_readonly_test_command(cmd: str) -> Tuple[bool, str, List[str]]:
    """Kiểm tra lệnh có thuộc nhóm kiểm thử chỉ đọc an toàn (pytest, unittest, py_compile, node --check) hay không."""
    raw = str(cmd or "").strip()
    if not raw:
        return False, "Lệnh kiểm thử rỗng.", []
    if any(tok in raw for tok in _SHELL_META_TOKENS):
        return False, "Lệnh bị chặn vì chứa ký tự điều hướng shell.", []
    try:
        argv = shlex.split(raw, posix=(os.name != "nt"))
    except ValueError as exc:
        return False, f"Cú pháp lệnh không hợp lệ: {exc}", []
    if not argv:
        return False, "Lệnh kiểm thử rỗng.", []

    exe = Path(argv[0]).stem.lower()
    if exe == "pytest":
        return True, "", argv

    if exe in ("python", "python3", "py"):
        if len(argv) >= 3 and argv[1] == "-m" and argv[2] in SAFE_READONLY_PYTHON_MODULES:
            return True, "", argv
        return (
            False,
            "Chỉ cho phép chạy python -m pytest / unittest / py_compile trong nhóm kiểm thử chỉ đọc.",
            [],
        )

    if exe == "node":
        rest = argv[1:]
        if any(flag in _BLOCKED_NODE_FLAGS for flag in rest):
            return False, "Cấm cờ thực thi mã inline của node trong lệnh kiểm thử chỉ đọc.", []
        if ("--check" in rest or "-c" in rest) and any(not tok.startswith("-") for tok in rest):
            return True, "", argv
        return False, "Chỉ cho phép node --check <file.js> trong nhóm kiểm thử chỉ đọc.", []

    return (
        False,
        "Lệnh không thuộc nhóm kiểm thử chỉ đọc an toàn (pytest, unittest, py_compile, node --check).",
        [],
    )


def classify_command_risk(cmd: str) -> str:
    """Phân loại mức rủi ro của lệnh: 'safe_readonly_test' hoặc 'dangerous'."""
    ok, _err, _argv = is_safe_readonly_test_command(cmd)
    return "safe_readonly_test" if ok else "dangerous"


def _gemini_schema_to_openai(schema: Any) -> Any:
    """Chuyển JSON Schema kiểu Gemini (OBJECT/STRING/...) sang JSON Schema OpenAI chuẩn."""
    if isinstance(schema, list):
        return [_gemini_schema_to_openai(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    out: Dict[str, Any] = {}
    for k, v in schema.items():
        if k == "type" and isinstance(v, str):
            out[k] = v.lower()
        elif k == "properties" and isinstance(v, dict):
            out[k] = {pk: _gemini_schema_to_openai(pv) for pk, pv in v.items()}
        elif k == "items":
            out[k] = _gemini_schema_to_openai(v)
        else:
            out[k] = v
    if out.get("type") == "object" and "properties" not in out:
        out["properties"] = {}
    return out


@dataclass
class ToolSpec:
    name: str
    group: str
    description: str
    parameters: Dict[str, Any]
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    risk_level: str = "safe"


class ToolRegistry:
    def __init__(self, pending_ttl_sec: float = DEFAULT_PENDING_TTL_SEC) -> None:
        self._tools: Dict[str, ToolSpec] = {}
        self._pending_actions: Dict[str, List[Dict[str, Any]]] = {}
        self._pending_ttl_sec: float = max(0.01, float(pending_ttl_sec))
        self._plugins_loaded: bool = False
        self._lock = threading.RLock()
        self._exec_ctx = threading.local()

    def is_current_confirmed(self) -> bool:
        return bool(getattr(self._exec_ctx, "confirmed", False))

    def register(
        self,
        name: str,
        group: str,
        description: str,
        parameters: Dict[str, Any],
        handler: Callable[[Dict[str, Any]], Dict[str, Any]],
        risk_level: str = "safe",
    ) -> None:
        self._tools[name] = ToolSpec(
            name=name,
            group=group,
            description=description,
            parameters=parameters,
            handler=handler,
            risk_level=risk_level,
        )

    def load_external_plugins(self) -> List[str]:
        if self._plugins_loaded:
            return []
        self._plugins_loaded = True
        loaded: List[str] = []
        if not PLUGINS_DIR.is_dir():
            return loaded
        for py_file in sorted(PLUGINS_DIR.glob("*.py")):
            if py_file.name.startswith("_"):
                continue
            try:
                spec = importlib.util.spec_from_file_location(f"lumi_plugin_{py_file.stem}", str(py_file))
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    reg_fn = getattr(mod, "register_tools", None)
                    if callable(reg_fn):
                        reg_fn(self)
                        loaded.append(py_file.name)
            except Exception as exc:
                self._write_audit("plugin_loader", {"plugin": py_file.name}, {"ok": False, "error": str(exc)}, 0.0)
        return loaded

    def get_gemini_declarations(self) -> List[Dict[str, Any]]:
        self.load_external_plugins()
        return [
            {"name": t.name, "description": f"[{t.group}] {t.description}", "parameters": t.parameters}
            for t in self._tools.values()
        ]

    def get_openai_tools(self) -> List[Dict[str, Any]]:
        self.load_external_plugins()
        return [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": f"[{t.group}] {t.description}",
                    "parameters": _gemini_schema_to_openai(t.parameters),
                },
            }
            for t in self._tools.values()
        ]

    def list_capabilities(self) -> Dict[str, List[Dict[str, str]]]:
        self.load_external_plugins()
        grouped: Dict[str, List[Dict[str, str]]] = {}
        for t in self._tools.values():
            grouped.setdefault(t.group, []).append(
                {"name": t.name, "risk": t.risk_level, "description": t.description[:120]}
            )
        return grouped

    def _write_audit(self, tool_name: str, args: Dict[str, Any], result: Dict[str, Any], elapsed_ms: float) -> None:
        try:
            AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            rec = {
                "ts": datetime.datetime.now().isoformat(timespec="seconds"),
                "tool": tool_name,
                "args": args,
                "ok": bool(result.get("ok")),
                "status": result.get("status", "executed"),
                "error": result.get("error", ""),
                "ms": round(elapsed_ms, 2),
            }
            with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def _prune_expired(self, session_key: Optional[str] = None, now: Optional[float] = None) -> int:
        cur = time.time() if now is None else float(now)
        removed = 0
        with self._lock:
            keys = [session_key] if session_key is not None else list(self._pending_actions.keys())
            for sk in keys:
                q = self._pending_actions.get(sk)
                if not q:
                    self._pending_actions.pop(sk, None)
                    continue
                alive = [
                    item
                    for item in q
                    if float(item.get("expires_at") or (float(item.get("created_at") or 0.0) + self._pending_ttl_sec)) > cur
                ]
                removed += len(q) - len(alive)
                if alive:
                    self._pending_actions[sk] = alive
                else:
                    self._pending_actions.pop(sk, None)
        return removed

    def enqueue_pending(
        self,
        session_key: str,
        tool_name: str,
        args: Dict[str, Any],
        ttl_sec: Optional[float] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        eff_ttl = max(0.01, float(ttl_sec if ttl_sec is not None else self._pending_ttl_sec))
        with self._lock:
            self._prune_expired(session_key, now=now)
            q = self._pending_actions.setdefault(session_key, [])
            item = {
                "id": uuid.uuid4().hex[:12],
                "tool": tool_name,
                "args": dict(args or {}),
                "created_at": now,
                "expires_at": now + eff_ttl,
                "ttl_sec": eff_ttl,
            }
            q.append(item)
            return dict(item)

    def has_pending(self, session_key: str = "default") -> bool:
        with self._lock:
            self._prune_expired(session_key)
            return bool(self._pending_actions.get(session_key))

    def get_pending(self, session_key: str = "default") -> Optional[Dict[str, Any]]:
        with self._lock:
            self._prune_expired(session_key)
            q = self._pending_actions.get(session_key)
            return dict(q[0]) if q else None

    def list_pending(self, session_key: str = "default") -> List[Dict[str, Any]]:
        with self._lock:
            self._prune_expired(session_key)
            return [dict(item) for item in self._pending_actions.get(session_key, [])]

    def pending_count(self, session_key: str = "default") -> int:
        with self._lock:
            self._prune_expired(session_key)
            return len(self._pending_actions.get(session_key, []))

    def clear_pending(self, session_key: str = "default", clear_all: bool = False) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._prune_expired(session_key)
            q = self._pending_actions.get(session_key)
            if not q:
                return None
            if clear_all:
                first = dict(q[0])
                self._pending_actions.pop(session_key, None)
                return first
            popped = dict(q.pop(0))
            if not q:
                self._pending_actions.pop(session_key, None)
            return popped

    def clear_all_pending(self, session_key: str = "default") -> List[Dict[str, Any]]:
        with self._lock:
            self._prune_expired(session_key)
            items = [dict(x) for x in self._pending_actions.pop(session_key, [])]
            return items

    def execute(self, name: str, args: Dict[str, Any], session_key: str = "default", confirmed: bool = False) -> Dict[str, Any]:
        self.load_external_plugins()
        spec = self._tools.get(name)
        if not spec:
            return {"ok": False, "error": f"Cong cu '{name}' chua duoc dang ky."}
        args = dict(args or {})

        effective_risk = spec.risk_level
        if name == "run_safe_command":
            if is_safe_readonly_test_command(str(args.get("command") or ""))[0]:
                effective_risk = "safe_readonly_test"

        if effective_risk == "dangerous" and not confirmed:
            item = self.enqueue_pending(session_key, name, args)
            q_size = self.pending_count(session_key)
            res = {
                "ok": False,
                "status": "confirmation_required",
                "tool": name,
                "args": args,
                "pending_id": item["id"],
                "queue_size": q_size,
                "expires_in_sec": int(item["ttl_sec"]),
                "message": (
                    f"Thao tác '{name}' thuộc nhóm có rủi ro (hàng đợi #{q_size}, hết hạn sau {int(item['ttl_sec'])}s). "
                    "Hãy báo rõ chi tiết và mời người dùng nhắn 'xác nhận' để thực thi hoặc 'hủy' để bỏ qua."
                ),
            }
            self._write_audit(name, args, res, 0.0)
            return res

        t0 = time.perf_counter()
        prev_confirmed = getattr(self._exec_ctx, "confirmed", False)
        self._exec_ctx.confirmed = bool(confirmed)
        try:
            res = spec.handler(args)
            if not isinstance(res, dict):
                res = {"ok": True, "result": res}
        except Exception as exc:
            res = {"ok": False, "error": str(exc)}
        finally:
            self._exec_ctx.confirmed = prev_confirmed

        if res.get("requires_confirmation") and not confirmed:
            item = self.enqueue_pending(session_key, name, args)
            q_size = self.pending_count(session_key)
            res = {
                "ok": False,
                "status": "confirmation_required",
                "tool": name,
                "args": args,
                "pending_id": item["id"],
                "queue_size": q_size,
                "expires_in_sec": int(item["ttl_sec"]),
                "error": res.get("error", ""),
                "message": (
                    f"Thao tác '{name}' chạm vùng bảo vệ (hàng đợi #{q_size}). "
                    "Hãy mời người dùng nhắn 'xác nhận' để thực thi hoặc 'hủy' để bỏ qua."
                ),
            }

        self._write_audit(name, args, res, (time.perf_counter() - t0) * 1000.0)
        return res

    def confirm_and_execute_pending(self, session_key: str = "default") -> Optional[Dict[str, Any]]:
        pending = self.clear_pending(session_key, clear_all=False)
        if not pending:
            return None
        res = self.execute(pending["tool"], pending["args"], session_key=session_key, confirmed=True)
        res["confirmed_tool"] = pending["tool"]
        res["pending_id"] = pending.get("id", "")
        next_item = self.get_pending(session_key)
        res["remaining_pending"] = self.pending_count(session_key)
        res["next_pending"] = next_item
        return res
