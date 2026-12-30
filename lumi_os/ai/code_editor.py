# -*- coding: utf-8 -*-
import ast
import datetime
import difflib
import hashlib
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKUP_DIR = PROJECT_ROOT / "data" / "code_backups"
HISTORY_META = BACKUP_DIR / "history.json"
TX_MANIFEST_DIR = BACKUP_DIR / "transactions"

ALLOWED_EXTS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css",
    ".json", ".md", ".txt", ".bat", ".ps1", ".yaml", ".yml",
}
BLOCKED_NAMES = {".env", ".env.local", "id_rsa", "credentials.json", "secrets.json"}
BLOCKED_DIR_PARTS = {".git", "code_backups"}
SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "code_backups", "logs", "dist", "build", ".pytest_cache",
}
STAGING_SKIP_DIRS = SKIP_DIRS | {"data", "docs"}
MAX_HISTORY = 30

GUARDED_CORE_FILES = {
    "lumi_os/ai/tool_registry.py",
    "lumi_os/runtime/security.py",
}
CODE_EDITOR_REL = "lumi_os/ai/code_editor.py"
CODE_EDITOR_TX_SYMBOLS = {
    "StagingPatchTransaction",
    "apply_batch_atomically",
    "rollback_last_edit",
    "_check_write_guardrail",
    "_write_bytes_atomic",
    "_restore_from_manifest",
    "_verify_manifest_integrity",
    "_strict_unique_replace",
    "_is_safe_path",
    "_load_history",
    "_save_history",
    "_protected_symbol_ranges",
    "_touches_protected_editor_region",
}
CODE_EDITOR_TX_MARKERS = (
    "_TRANSACTION_LOCK",
    "TX_MANIFEST_DIR",
    "BACKUP_DIR",
    "HISTORY_META",
    "BLOCKED_NAMES",
    "BLOCKED_DIR_PARTS",
    "GUARDED_CORE_FILES",
    "CODE_EDITOR_REL",
    "CODE_EDITOR_TX_SYMBOLS",
    "CODE_EDITOR_TX_MARKERS",
)

FILE_RE = re.compile(r"([a-zA-Z0-9_./\\-]+\.(?:json|jsx|tsx|yaml|yml|html|css|bat|ps1|txt|py|js|ts|md)\b)")
QUESTION_RE = re.compile(
    r"(\?|có thể|cso thể|thể sửa|được không|được ko|đc ko|đc không|làm được|biết sửa|khả năng|bạn có.*(sửa|xóa)|làm gì|chưa$|\bko$|\bkhông$|\bnhỉ$)",
    flags=re.IGNORECASE,
)
SCRIPT_TAG_RE = re.compile(r"<script([^>]*)>([\s\S]*?)</script>", flags=re.IGNORECASE)

_CODE_INDEX_CACHE: Dict[str, Any] = {"ts": 0.0, "files": {}}
_LAST_ACTIVE_FILE: str = ""
_TRANSACTION_LOCK = threading.RLock()


def _is_safe_path(target: Path, project_root: Optional[Path] = None) -> bool:
    root = (project_root or PROJECT_ROOT).resolve()
    try:
        resolved = target.resolve()
        rel = resolved.relative_to(root)
    except Exception:
        return False
    low_parts = {part.lower() for part in rel.parts}
    if low_parts & BLOCKED_DIR_PARTS:
        return False
    name_low = resolved.name.lower()
    if name_low in BLOCKED_NAMES or name_low.startswith(".env"):
        return False
    return resolved.suffix.lower() in ALLOWED_EXTS


def _rel_str(p: Path, project_root: Optional[Path] = None) -> str:
    root = (project_root or PROJECT_ROOT).resolve()
    return str(p.resolve().relative_to(root)).replace("\\", "/")


def _invalidate_index() -> None:
    _CODE_INDEX_CACHE["ts"] = 0.0


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _detect_newline(text: str) -> str:
    if "\r\n" in text:
        crlf = text.count("\r\n")
        lf = text.count("\n")
        if crlf >= max(1, lf // 2):
            return "\r\n"
    return "\n"


def _read_text_preserve_newlines(path: Path) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore", newline="") as f:
        return f.read()


def _write_bytes_atomic(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".lumi_atomic_", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            try:
                os.remove(tmp_name)
            except OSError:
                pass
        raise


def _strict_unique_replace(text: str, search: str, replace: str) -> Tuple[Optional[str], str]:
    """Thay thế chính xác tại vị trí duy nhất, từ chối trùng lặp và bảo toàn thụt lề + CRLF/LF."""
    if not search:
        return None, "Chuỗi tìm kiếm (search) không được rỗng."
    eff_search = search
    eff_replace = replace
    if eff_search not in text:
        if "\r\n" in text and "\r\n" not in eff_search:
            cand_search = eff_search.replace("\n", "\r\n")
            if cand_search in text:
                eff_search = cand_search
                eff_replace = eff_replace.replace("\r\n", "\n").replace("\n", "\r\n")
        elif "\r\n" not in text and "\r\n" in eff_search:
            cand_search = eff_search.replace("\r\n", "\n")
            if cand_search in text:
                eff_search = cand_search
                eff_replace = eff_replace.replace("\r\n", "\n")

    hits = text.count(eff_search)
    if hits == 0:
        return None, f"Không tìm thấy đoạn code khớp chính xác: {search[:80]}"
    if hits > 1:
        return (
            None,
            f"Chuỗi tìm kiếm xuất hiện {hits} lần (trùng lặp vị trí), từ chối thay ngầm. Hãy cung cấp thêm ngữ cảnh xung quanh.",
        )
    return text.replace(eff_search, eff_replace, 1), ""


def _protected_symbol_ranges(source: str) -> Optional[List[Tuple[str, int, int]]]:
    """Lấy dải dòng 1-based của các thành phần giao dịch/rollback trong code_editor.py."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    ranges: List[Tuple[str, int, int]] = []
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in CODE_EDITOR_TX_SYMBOLS:
            s = node.decorator_list[0].lineno if getattr(node, "decorator_list", None) else node.lineno
            e = int(getattr(node, "end_lineno", node.lineno))
            ranges.append((node.name, int(s), e))
    for idx, line in enumerate(source.splitlines(), 1):
        if any(line.lstrip().startswith(m) for m in CODE_EDITOR_TX_MARKERS):
            ranges.append((line.strip().split("=")[0].strip(), idx, idx))
    return ranges


def _touches_protected_editor_region(orig_text: str, updated_text: str) -> bool:
    ranges = _protected_symbol_ranges(orig_text)
    if ranges is None:
        return True
    orig_lines = orig_text.splitlines()
    upd_lines = updated_text.splitlines()
    sm = difflib.SequenceMatcher(None, orig_lines, upd_lines)
    for tag, i1, i2, _j1, _j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        # i1..i2 la chi so 0-based tren orig_lines; neu chen tai i1==i2 van kiem tra dong lan can
        chk_start = i1 + 1
        chk_end = max(i1 + 1, i2)
        for _sym, s_line, e_line in ranges:
            if not (chk_end < s_line or chk_start > e_line):
                return True
    return False


def _check_write_guardrail(
    rel: str,
    action: str,
    confirmed: bool,
    orig_text: str = "",
    updated_text: str = "",
    has_full_content: bool = False,
) -> Tuple[bool, str]:
    rel_norm = rel.replace("\\", "/").lstrip("./")
    low = rel_norm.lower()
    parts = {p.lower() for p in Path(rel_norm).parts}
    name_low = Path(rel_norm).name.lower()

    if parts & BLOCKED_DIR_PARTS or name_low in BLOCKED_NAMES or name_low.startswith(".env"):
        return False, f"Bị chặn bởi guardrail: không được phép tự xóa/ghi đè '{rel_norm}'."

    if rel_norm in GUARDED_CORE_FILES and not confirmed:
        return (
            False,
            f"Tệp lõi bảo vệ '{rel_norm}' bị chặn tự xóa/ghi đè khi chưa có xác nhận tường minh (confirmed=True).",
        )

    if rel_norm == CODE_EDITOR_REL and not confirmed:
        if action in ("delete_file", "create") or has_full_content:
            return (
                False,
                "Không được tự xóa hoặc ghi đè toàn bộ lumi_os/ai/code_editor.py khi chưa có xác nhận tường minh.",
            )
        if _touches_protected_editor_region(orig_text, updated_text):
            return (
                False,
                "Không được sửa phần giao dịch/rollback trong lumi_os/ai/code_editor.py khi chưa có xác nhận tường minh.",
            )
    return True, ""


def _get_code_index(ttl: float = 25.0) -> Dict[str, List[str]]:
    now = time.monotonic()
    if _CODE_INDEX_CACHE["files"] and (now - _CODE_INDEX_CACHE["ts"] < ttl):
        return _CODE_INDEX_CACHE["files"]
    index: Dict[str, List[str]] = {}
    for root, dirs, files in os.walk(PROJECT_ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            p = Path(root) / fn
            if not _is_safe_path(p):
                continue
            try:
                if p.stat().st_size > 1_200_000:
                    continue
                index[_rel_str(p)] = p.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue
    _CODE_INDEX_CACHE["files"] = index
    _CODE_INDEX_CACHE["ts"] = now
    return index


def resolve_project_file(hint: str, project_root: Optional[Path] = None) -> Optional[Path]:
    root = (project_root or PROJECT_ROOT).resolve()
    raw = str(hint or "").strip().strip("`'\".,;:()[]")
    if not raw:
        return None
    norm = raw.replace("\\", "/")
    direct = root / norm
    if direct.is_file() and _is_safe_path(direct, project_root=root):
        return direct.resolve()
    base = Path(norm).name.lower()
    if root == PROJECT_ROOT.resolve():
        candidates = list(_get_code_index().keys())
    else:
        candidates = []
        for cur_root, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in files:
                fp = Path(cur_root) / fn
                if _is_safe_path(fp, project_root=root):
                    candidates.append(_rel_str(fp, project_root=root))
    matches = [rel for rel in candidates if Path(rel).name.lower() == base]
    if len(matches) == 1:
        return (root / matches[0]).resolve()
    if len(matches) > 1:
        for rel in matches:
            if rel.lower().endswith(norm.lower()):
                return (root / rel).resolve()
        return (root / matches[0]).resolve()
    return None


def search_codebase(query: str, max_results: int = 8) -> List[Dict[str, Any]]:
    raw = str(query or "").strip()
    if not raw:
        return []
    tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9_à-ỹÀ-Ỹ./-]{2,}", raw) if len(t) >= 2]
    stop = {"sửa", "code", "file", "chỉnh", "lỗi", "fix", "tìm", "xem", "hàm", "trong", "phần", "của", "cho", "giúp", "mình", "đổi", "thành", "thêm", "vào", "xóa", "bỏ", "đi", "đoạn", "này", "đó"}
    keywords = [t for t in tokens if t not in stop] or tokens
    if not keywords:
        return []
    idx = _get_code_index()
    scored: List[Tuple[int, str, int, str]] = []
    for rel, lines in idx.items():
        rel_low = rel.lower()
        for lineno, line in enumerate(lines, 1):
            low_line = line.lower()
            score = 0
            for kw in keywords:
                if kw in low_line:
                    score += 3 if ("def " in low_line or "function " in low_line or "class " in low_line) else 2
                if kw in rel_low:
                    score += 1
            if score >= 2:
                scored.append((score, rel, lineno, line.strip()[:140]))
    scored.sort(key=lambda x: (-x[0], x[1], x[2]))
    seen = set()
    out: List[Dict[str, Any]] = []
    for score, rel, lineno, preview in scored:
        key = (rel, lineno // 12)
        if key in seen:
            continue
        seen.add(key)
        out.append({"file": rel, "line": lineno, "score": score, "preview": preview})
        if len(out) >= max_results:
            break
    return out


def extract_relevant_context(file_path: Path, query: str, max_chars: int = 20000) -> str:
    content = file_path.read_text(encoding="utf-8", errors="ignore")
    if len(content) <= max_chars:
        return content
    lines = content.splitlines()
    tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9_]{3,}", str(query or ""))]
    hit_lines = [i for i, l in enumerate(lines) if any(t in l.lower() for t in tokens)]
    if not hit_lines:
        return "\n".join(lines[:260]) + "\n... [TRUNCATED] ..."
    windows: List[Tuple[int, int]] = []
    for h in hit_lines[:5]:
        s, e = max(0, h - 40), min(len(lines), h + 50)
        if windows and s <= windows[-1][1] + 4:
            windows[-1] = (windows[-1][0], max(windows[-1][1], e))
        else:
            windows.append((s, e))
    chunks: List[str] = []
    total_len = 0
    for s, e in windows:
        block = f"/* --- LINES {s+1}-{e} --- */\n" + "\n".join(lines[s:e])
        if total_len + len(block) > max_chars:
            break
        chunks.append(block)
        total_len += len(block)
    return "\n\n".join(chunks)


def _node_check_source(code_text: str, suffix: str = ".js") -> Tuple[bool, str]:
    node_bin = shutil.which("node")
    if not node_bin:
        return True, "Bo qua node --check (chua cai node)"
    with tempfile.TemporaryDirectory(prefix="lumi_jschk_") as tmp_dir:
        tmp_path = Path(tmp_dir) / f"check{suffix}"
        with open(tmp_path, "w", encoding="utf-8", newline="") as f:
            f.write(code_text)
        try:
            proc = subprocess.run([node_bin, "--check", str(tmp_path)], capture_output=True, text=True, timeout=8)
            if proc.returncode != 0:
                return False, (proc.stderr or proc.stdout or "Loi cu phap JS").strip()[:280]
            return True, "JS hop le"
        except Exception as exc:
            return False, f"Khong kiem tra duoc JS: {exc}"


def _check_html_inline_scripts(html_text: str, rel_label: str = "file.html") -> Tuple[bool, str]:
    scripts = SCRIPT_TAG_RE.findall(html_text or "")
    for idx, (attrs, body) in enumerate(scripts):
        attr_low = (attrs or "").lower()
        if "src=" in attr_low or not (body or "").strip():
            continue
        if "application/json" in attr_low or "application/ld+json" in attr_low or "text/template" in attr_low:
            continue
        sfx = ".mjs" if 'type="module"' in attr_low or "type='module'" in attr_low else ".js"
        ok, msg = _node_check_source(body, suffix=sfx)
        if not ok:
            return False, f"{rel_label} <script #{idx + 1}>: {msg}"
    return True, "HTML scripts hop le"


def validate_syntax(file_path: Path, new_content: str) -> Tuple[bool, str]:
    ext = file_path.suffix.lower()
    if ext == ".json":
        try:
            json.loads(new_content)
            return True, "JSON hop le"
        except Exception as exc:
            return False, f"Loi cu phap JSON: {exc}"
    if ext in (".yaml", ".yml"):
        if yaml is None:
            return False, "Thieu thu vien PyYAML de kiem tra YAML"
        try:
            yaml.safe_load(new_content)
            return True, "YAML hop le"
        except Exception as exc:
            return False, f"Loi cu phap YAML: {exc}"
    if ext == ".py":
        try:
            ast.parse(new_content)
        except SyntaxError as exc:
            return False, f"Loi cu phap Python dong {exc.lineno}: {exc.msg}"
        with tempfile.TemporaryDirectory(prefix="lumi_pychk_") as tmp_dir:
            src_tmp = Path(tmp_dir) / "target.py"
            pyc_tmp = Path(tmp_dir) / "target.pyc"
            with open(src_tmp, "w", encoding="utf-8", newline="") as f:
                f.write(new_content)
            try:
                py_compile.compile(str(src_tmp), cfile=str(pyc_tmp), doraise=True)
                return True, "Python hop le"
            except Exception as exc:
                return False, f"Loi py_compile Python: {exc}"
    if ext in (".js", ".mjs"):
        ok, msg = _node_check_source(new_content, suffix=ext)
        return (ok, msg if ok else f"Loi cu phap JS: {msg}")
    if ext == ".html":
        return _check_html_inline_scripts(new_content, rel_label=file_path.name)
    return True, "OK"


def _load_history(history_meta: Optional[Path] = None) -> List[Dict[str, Any]]:
    meta = history_meta or HISTORY_META
    if not meta.is_file():
        return []
    try:
        data = json.loads(meta.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_history(items: List[Dict[str, Any]], history_meta: Optional[Path] = None) -> None:
    meta = history_meta or HISTORY_META
    meta.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(items[-MAX_HISTORY:], ensure_ascii=False, indent=2).encode("utf-8")
    _write_bytes_atomic(meta, payload)


def list_edit_history(limit: int = 8) -> List[Dict[str, Any]]:
    return list(reversed(_load_history()[-limit:]))


def _verify_manifest_integrity(manifest: Dict[str, Any]) -> Tuple[bool, str]:
    files = manifest.get("files") or []
    if not isinstance(files, list):
        return False, "Manifest khong hop le."
    for rec in files:
        if rec.get("existed"):
            bak = Path(str(rec.get("backup_file") or ""))
            if not bak.is_file():
                return False, f"Thieu snapshot cho {rec.get('file')}."
            expected = str(rec.get("orig_sha256") or "")
            if expected:
                actual = _sha256_bytes(bak.read_bytes())
                if actual != expected:
                    return False, f"Snapshot {rec.get('file')} bi sai lech SHA-256."
    return True, ""


def _restore_from_manifest(
    records: List[Dict[str, Any]],
    project_root: Optional[Path] = None,
) -> Tuple[bool, List[str], str]:
    root = (project_root or PROJECT_ROOT).resolve()
    restored: List[str] = []
    # Chup trang thai truoc rollback de tu khoi phuc neu rollback gap loi I/O giua chung
    pre_rollback: List[Tuple[str, bool, Optional[bytes]]] = []
    try:
        for rec in records:
            rel = str(rec.get("file") or "")
            target = (root / rel).resolve()
            if not _is_safe_path(target, project_root=root):
                continue
            existed_now = target.is_file()
            pre_rollback.append((rel, existed_now, target.read_bytes() if existed_now else None))

            if rec.get("existed"):
                bak_str = str(rec.get("backup_file") or "")
                bak_path = Path(bak_str)
                if not bak_path.is_file():
                    raise FileNotFoundError(f"Khong tim thay file sao luu cho {rel}")
                bak_bytes = bak_path.read_bytes()
                expected_sha = str(rec.get("orig_sha256") or "")
                if expected_sha and _sha256_bytes(bak_bytes) != expected_sha:
                    raise ValueError(f"Sai lech SHA-256 snapshot cho {rel}")
                _write_bytes_atomic(target, bak_bytes)
                restored.append(rel)
            else:
                if target.is_file():
                    target.unlink()
                    restored.append(rel + " (đã xóa file mới tạo)")
        return True, restored, ""
    except Exception as exc:
        for rel, existed_now, raw_b in reversed(pre_rollback):
            t = (root / rel).resolve()
            try:
                if existed_now and raw_b is not None:
                    _write_bytes_atomic(t, raw_b)
                elif not existed_now and t.is_file():
                    t.unlink()
            except Exception:
                pass
        return False, [], str(exc)


class StagingPatchTransaction:
    """Giao dịch vá mã nguồn qua lớp phủ Staging tạm (`TemporaryDirectory`) và Verify Gate trước khi commit."""

    def __init__(
        self,
        summary: str = "",
        confirmed: bool = False,
        run_pytest: bool = True,
        test_targets: Optional[List[str]] = None,
        project_root: Optional[Path] = None,
        backup_dir: Optional[Path] = None,
    ) -> None:
        self.project_root = (project_root or PROJECT_ROOT).resolve()
        self.backup_dir = (backup_dir or BACKUP_DIR).resolve()
        self.history_meta = self.backup_dir / "history.json"
        self.tx_manifest_dir = self.backup_dir / "transactions"
        self.tx_id = uuid.uuid4().hex
        self.summary = (summary or "").strip() or "Cap nhat ma nguon"
        self.confirmed = bool(confirmed)
        self.run_pytest = bool(run_pytest)
        self.test_targets = list(test_targets) if test_targets is not None else None

        self._tmpdir_obj: Optional[tempfile.TemporaryDirectory] = tempfile.TemporaryDirectory(
            prefix=f"lumi_stage_{self.tx_id[:8]}_"
        )
        self.staging_root = Path(self._tmpdir_obj.name).resolve()
        self._overlay_ready = False
        self._operations: List[Dict[str, Any]] = []
        self._originals: Dict[str, Dict[str, Any]] = {}
        self._staged_actions: Dict[str, str] = {}
        self._verified = False
        self._committed = False
        self._rolled_back = False
        self._cleaned = False
        self._last_verify_report: Dict[str, Any] = {}
        self._manifest_path: Optional[Path] = None

    def __enter__(self) -> "StagingPatchTransaction":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        try:
            if not self._committed and not self._rolled_back:
                self.rollback()
        finally:
            self.cleanup()

    def cleanup(self) -> None:
        """Dọn dẹp sạch thư mục Staging tạm, đảm bảo an toàn khi gọi lặp lại."""
        if self._cleaned:
            return
        self._cleaned = True
        if self._tmpdir_obj is not None:
            try:
                self._tmpdir_obj.cleanup()
            except Exception:
                shutil.rmtree(self.staging_root, ignore_errors=True)
            finally:
                if self.staging_root.exists():
                    shutil.rmtree(self.staging_root, ignore_errors=True)
                self._tmpdir_obj = None

    def _ensure_staging_overlay(self) -> None:
        if self._overlay_ready:
            return
        self._overlay_ready = True
        for root, dirs, files in os.walk(self.project_root):
            rel_dir = Path(root).resolve().relative_to(self.project_root)
            rel_dir_posix = rel_dir.as_posix()
            dirs[:] = [
                d
                for d in dirs
                if d not in STAGING_SKIP_DIRS
                and not (rel_dir_posix == "robot" and d == "audio_fixed")
            ]
            dest_dir = self.staging_root / rel_dir
            dest_dir.mkdir(parents=True, exist_ok=True)
            for fn in files:
                src = Path(root) / fn
                if not _is_safe_path(src, project_root=self.project_root):
                    continue
                try:
                    if src.stat().st_size > 2_000_000:
                        continue
                    shutil.copyfile(src, dest_dir / fn)
                except Exception:
                    continue
        (self.staging_root / "data").mkdir(parents=True, exist_ok=True)

    def _build_staging_env(self) -> Dict[str, str]:
        env = os.environ.copy()
        old_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{self.staging_root}{os.pathsep}{old_pp}" if old_pp else str(self.staging_root)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["LUMI_OFFLINE_ONLY"] = "1"
        env["LUMI_TEST_MODE"] = "1"
        env["LUMI_IN_STAGING_VERIFY"] = "1"
        return env

    def _capture_original(self, rel: str, target: Path) -> None:
        if rel in self._originals:
            return
        existed = target.is_file()
        raw_bytes = target.read_bytes() if existed else b""
        orig_text = raw_bytes.decode("utf-8", errors="ignore") if existed else ""
        self._originals[rel] = {
            "existed": existed,
            "raw_bytes": raw_bytes,
            "sha256": _sha256_bytes(raw_bytes) if existed else "",
            "text": orig_text,
            "newline": _detect_newline(orig_text) if existed else "\n",
        }
        stage_file = self.staging_root / rel
        if existed and not stage_file.is_file():
            stage_file.parent.mkdir(parents=True, exist_ok=True)
            _write_bytes_atomic(stage_file, raw_bytes)

    def stage_operation(self, op: Dict[str, Any]) -> Dict[str, Any]:
        if self._committed or self._cleaned:
            return {"ok": False, "error": "Giao dịch đã đóng, không thể stage thêm thao tác."}
        self._verified = False
        self._ensure_staging_overlay()

        action = str(op.get("action") or "edit").lower()
        rel_hint = str(op.get("file") or "").strip().replace("\\", "/")
        if not rel_hint:
            return {"ok": False, "error": "Thiếu đường dẫn file."}

        if action == "delete_file":
            target = resolve_project_file(rel_hint, project_root=self.project_root)
            if not target or not target.is_file():
                return {"ok": False, "error": f"Không tìm thấy file để xóa: {rel_hint}"}
            rel = _rel_str(target, project_root=self.project_root)
            ok_g, err_g = _check_write_guardrail(rel, "delete_file", self.confirmed)
            if not ok_g:
                return {"ok": False, "requires_confirmation": True, "error": err_g}
            self._capture_original(rel, target)
            stage_target = self.staging_root / rel
            if stage_target.is_file():
                stage_target.unlink()
            self._staged_actions[rel] = "delete_file"
            self._operations.append({"action": "delete_file", "file": rel})
            return {"ok": True, "file": rel, "action": "delete_file"}

        if action == "create":
            target = (self.project_root / rel_hint).resolve()
            if not _is_safe_path(target, project_root=self.project_root):
                return {"ok": False, "error": f"Đường dẫn tạo mới không hợp lệ hoặc bị cấm: {rel_hint}"}
            rel = _rel_str(target, project_root=self.project_root)
            ok_g, err_g = _check_write_guardrail(rel, "create", self.confirmed, has_full_content=True)
            if not ok_g:
                return {"ok": False, "requires_confirmation": True, "error": err_g}
            self._capture_original(rel, target)
            new_content = str(op.get("content") or "")
            if self._originals[rel]["existed"]:
                nl = self._originals[rel]["newline"]
                if nl == "\r\n" and "\r\n" not in new_content:
                    new_content = new_content.replace("\n", "\r\n")
            _write_bytes_atomic(self.staging_root / rel, new_content.encode("utf-8"))
            self._staged_actions[rel] = "create"
            self._operations.append({"action": "create", "file": rel})
            return {"ok": True, "file": rel, "action": "create"}

        # action == "edit"
        target = resolve_project_file(rel_hint, project_root=self.project_root)
        if not target or not target.is_file():
            return {"ok": False, "error": f"Không tìm thấy file hợp lệ: {rel_hint}"}
        rel = _rel_str(target, project_root=self.project_root)
        self._capture_original(rel, target)
        stage_target = self.staging_root / rel
        if not stage_target.is_file():
            return {"ok": False, "error": f"File '{rel}' đã bị đánh dấu xóa trong cùng giao dịch."}

        current_text = _read_text_preserve_newlines(stage_target)
        has_full = "full_content" in op and op["full_content"] is not None
        if has_full:
            updated = str(op["full_content"])
            if self._originals[rel]["newline"] == "\r\n" and "\r\n" not in updated:
                updated = updated.replace("\n", "\r\n")
        else:
            edits = op.get("edits") or []
            if not edits:
                return {"ok": False, "error": f"Không có đoạn thay thế nào cho {rel}."}
            updated = current_text
            applied = 0
            for ed in edits:
                s = str(ed.get("search") or "")
                r = str(ed.get("replace") if ed.get("replace") is not None else "")
                next_text, err_rep = _strict_unique_replace(updated, s, r)
                if next_text is None:
                    return {"ok": False, "error": f"{rel}: {err_rep}"}
                updated = next_text
                applied += 1
            if applied == 0:
                return {"ok": False, "error": f"Không có sửa đổi hợp lệ cho {rel}."}

        if updated == self._originals[rel]["text"]:
            return {"ok": False, "error": f"Nội dung {rel} không thay đổi."}

        ok_g, err_g = _check_write_guardrail(
            rel,
            "edit",
            self.confirmed,
            orig_text=self._originals[rel]["text"],
            updated_text=updated,
            has_full_content=has_full,
        )
        if not ok_g:
            return {"ok": False, "requires_confirmation": True, "error": err_g}

        _write_bytes_atomic(stage_target, updated.encode("utf-8"))
        self._staged_actions[rel] = "edit"
        self._operations.append({"action": "edit", "file": rel})
        return {"ok": True, "file": rel, "action": "edit"}

    add_operation = stage_operation

    def stage_batch(self, file_ops: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not file_ops:
            return {"ok": False, "error": "Không có thao tác file nào để áp dụng."}
        for op in file_ops:
            res = self.stage_operation(op)
            if not res.get("ok"):
                return res
        return {"ok": True, "staged_files": list(self._staged_actions.keys())}

    def get_diff_preview(self) -> str:
        diffs: List[str] = []
        for rel, orig_info in self._originals.items():
            orig_lines = orig_info["text"].splitlines()
            stage_target = self.staging_root / rel
            if self._staged_actions.get(rel) == "delete_file" or not stage_target.is_file():
                new_lines: List[str] = []
            else:
                new_lines = _read_text_preserve_newlines(stage_target).splitlines()
            udiff = list(
                difflib.unified_diff(
                    orig_lines,
                    new_lines,
                    fromfile=f"a/{rel}",
                    tofile=f"b/{rel}",
                    lineterm="",
                    n=2,
                )
            )
            if udiff:
                diffs.append("\n".join(udiff))
        return "\n\n".join(diffs)

    def _resolve_targeted_tests(self) -> List[str]:
        if self.test_targets is not None:
            return [t for t in self.test_targets if (self.staging_root / t).exists()]
        touched = set(self._staged_actions.keys())
        chosen: Set[str] = set()
        if (self.staging_root / "tests" / "test_smoke.py").is_file():
            chosen.add("tests/test_smoke.py")
        for rel in touched:
            if rel.startswith("tests/test_") and rel.endswith(".py"):
                chosen.add(rel)
            elif rel in (
                "lumi_os/ai/code_editor.py",
                "lumi_os/ai/agent_tools.py",
                "lumi_os/ai/tool_registry.py",
            ) or rel.startswith("lumi_os/ai/plugins/"):
                chosen.update(["tests/test_lumi_agent_core.py", "tests/test_voice_lock.py"])
            elif rel in (
                "lumi_os/ai/engine.py",
                "lumi_os/ai/intent.py",
                "lumi_os/ai/pedagogy.py",
                "lumi_os/ai/tools.py",
                "lumi_os/server/speech.py",
                "lumi_os/runtime/training.py",
            ):
                chosen.update(["tests/test_qa_routing_and_voice.py", "tests/test_voice_lock.py"])
            elif rel in (
                "config/voice_lock.json",
                "lumi_os/server/app.py",
            ) or rel.startswith("web/"):
                chosen.update(["tests/test_voice_lock.py", "tests/test_qa_routing_and_voice.py"])
            elif rel in (
                "config/runtime_tuning.json",
                "lumi_os/server/ros2_hw_client.py",
                "lumi_os/server/sim3d_bridge.py",
            ):
                chosen.add("tests/test_1200p_upgrades.py")
        if len(chosen) <= 1 and (self.staging_root / "tests" / "test_lumi_agent_core.py").is_file():
            chosen.add("tests/test_lumi_agent_core.py")
        return sorted(t for t in chosen if (self.staging_root / t).is_file())

    def _collect_staging_files(self, exts: Tuple[str, ...]) -> List[Path]:
        matched: List[Path] = []
        for root, dirs, files in os.walk(self.staging_root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for fn in files:
                p = Path(root) / fn
                if p.suffix.lower() in exts:
                    matched.append(p)
        return sorted(matched)

    def _verify_python_and_isolated_imports(self, env: Dict[str, str]) -> Tuple[bool, str, str]:
        py_files = self._collect_staging_files((".py",))
        with tempfile.TemporaryDirectory(prefix="lumi_pyc_") as pyc_dir:
            for idx, pf in enumerate(py_files):
                rel = _rel_str(pf, project_root=self.staging_root)
                src = _read_text_preserve_newlines(pf)
                try:
                    ast.parse(src)
                except SyntaxError as exc:
                    return False, "ast", f"{rel}: Lỗi cú pháp AST dòng {exc.lineno}: {exc.msg}"
                try:
                    py_compile.compile(str(pf), cfile=str(Path(pyc_dir) / f"m{idx}.pyc"), doraise=True)
                except Exception as exc:
                    return False, "py_compile", f"{rel}: Lỗi py_compile: {exc}"

        modules_to_import: List[str] = []
        for rel, act in self._staged_actions.items():
            if act == "delete_file" or not rel.endswith(".py"):
                continue
            p = Path(rel)
            parts = list(p.with_suffix("").parts)
            if parts and parts[-1] == "__init__":
                parts = parts[:-1]
            if not parts:
                continue
            # Chi import cac module thuoc package co __init__.py hoac module cap 1 khong phai script doc lap
            if len(parts) == 1:
                if parts[0] in ("main", "conftest") or parts[0].startswith("test_"):
                    continue
                modules_to_import.append(parts[0])
            elif (self.staging_root / parts[0] / "__init__.py").is_file():
                modules_to_import.append(".".join(parts))

        if modules_to_import:
            probe_code = (
                "import importlib, json, pathlib, sys\n"
                "root = pathlib.Path(sys.argv[1]).resolve()\n"
                "mods = json.loads(sys.argv[2])\n"
                "for m in mods:\n"
                "    mod = importlib.import_module(m)\n"
                "    mf = getattr(mod, '__file__', '')\n"
                "    if mf:\n"
                "        p = pathlib.Path(mf).resolve()\n"
                "        assert p.is_relative_to(root), f'Import leak ngoai staging: {m} -> {p}'\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", probe_code, str(self.staging_root), json.dumps(modules_to_import)],
                cwd=str(self.staging_root),
                env=env,
                capture_output=True,
                text=True,
                timeout=25,
            )
            if proc.returncode != 0:
                err_txt = (proc.stderr or proc.stdout or "Loi import co lap").strip()[-400:]
                return False, "isolated_import", err_txt
        return True, "ok", ""

    def verify(self) -> Dict[str, Any]:
        """Chạy đầy đủ Verify Gate trong Staging (py_compile, AST/import cô lập, node --check, YAML/JSON, pytest)."""
        if self._cleaned:
            return {"ok": False, "stage": "staging", "error": "Staging đã bị dọn dẹp."}
        if not self._staged_actions:
            return {"ok": False, "stage": "staging", "error": "Chưa có thay đổi nào được stage để kiểm tra."}

        self._ensure_staging_overlay()
        staging_env = self._build_staging_env()
        checks: Dict[str, Any] = {}

        # 1. py_compile + AST + import co lap
        ok_py, stage_py, err_py = self._verify_python_and_isolated_imports(staging_env)
        checks["python_ast_import"] = {"ok": ok_py, "detail": err_py or "OK"}
        if not ok_py:
            self._verified = False
            self._last_verify_report = {"ok": False, "stage": stage_py, "error": err_py, "checks": checks}
            return self._last_verify_report

        # 2. node --check cho toan bo .js va <script> trong .html
        for js_path in self._collect_staging_files((".js", ".mjs")):
            rel = _rel_str(js_path, project_root=self.staging_root)
            ok_js, msg_js = _node_check_source(_read_text_preserve_newlines(js_path), suffix=js_path.suffix.lower())
            if not ok_js:
                checks["node_check"] = {"ok": False, "file": rel, "error": msg_js}
                self._verified = False
                self._last_verify_report = {"ok": False, "stage": "node_check", "error": f"{rel}: {msg_js}", "checks": checks}
                return self._last_verify_report

        for html_path in self._collect_staging_files((".html",)):
            rel = _rel_str(html_path, project_root=self.staging_root)
            ok_html, msg_html = _check_html_inline_scripts(_read_text_preserve_newlines(html_path), rel_label=rel)
            if not ok_html:
                checks["node_check"] = {"ok": False, "file": rel, "error": msg_html}
                self._verified = False
                self._last_verify_report = {"ok": False, "stage": "node_check", "error": msg_html, "checks": checks}
                return self._last_verify_report
        checks["node_check"] = {"ok": True}

        # 3. PyYAML / json
        for j_path in self._collect_staging_files((".json",)):
            rel = _rel_str(j_path, project_root=self.staging_root)
            try:
                json.loads(_read_text_preserve_newlines(j_path))
            except Exception as exc:
                checks["config_parse"] = {"ok": False, "file": rel, "error": str(exc)}
                self._verified = False
                self._last_verify_report = {"ok": False, "stage": "json", "error": f"{rel}: {exc}", "checks": checks}
                return self._last_verify_report

        for y_path in self._collect_staging_files((".yaml", ".yml")):
            rel = _rel_str(y_path, project_root=self.staging_root)
            if yaml is None:
                checks["config_parse"] = {"ok": False, "file": rel, "error": "Thieu PyYAML"}
                self._verified = False
                self._last_verify_report = {"ok": False, "stage": "yaml", "error": "Thieu thu vien PyYAML", "checks": checks}
                return self._last_verify_report
            try:
                yaml.safe_load(_read_text_preserve_newlines(y_path))
            except Exception as exc:
                checks["config_parse"] = {"ok": False, "file": rel, "error": str(exc)}
                self._verified = False
                self._last_verify_report = {"ok": False, "stage": "yaml", "error": f"{rel}: {exc}", "checks": checks}
                return self._last_verify_report
        checks["config_parse"] = {"ok": True}

        # 4. Kiem tra khoa giong tieng Viet trong Staging (neu du an co cac file nay)
        vl_file = self.staging_root / "config" / "voice_lock.json"
        if vl_file.is_file():
            try:
                vl_cfg = json.loads(_read_text_preserve_newlines(vl_file))
                if not str(vl_cfg.get("primary_edge_voice") or "").startswith("vi-VN-"):
                    raise ValueError("primary_edge_voice phai la giong vi-VN-*")
                if not vl_cfg.get("forbid_cross_language_fallback", False):
                    raise ValueError("forbid_cross_language_fallback phai la true")
            except Exception as exc:
                self._verified = False
                self._last_verify_report = {"ok": False, "stage": "voice_lock", "error": f"config/voice_lock.json: {exc}", "checks": checks}
                return self._last_verify_report
        sp_file = self.staging_root / "lumi_os" / "server" / "speech.py"
        if sp_file.is_file():
            if "if (-not $v)" not in _read_text_preserve_newlines(sp_file):
                self._verified = False
                self._last_verify_report = {"ok": False, "stage": "voice_lock", "error": "lumi_os/server/speech.py: thieu lop chan giong tieng Anh SAPI5 (if (-not $v))", "checks": checks}
                return self._last_verify_report

        # 5. Pytest muc tieu (tru test_healthz_live)
        if self.run_pytest and os.environ.get("LUMI_IN_STAGING_VERIFY") != "1":
            targets = self._resolve_targeted_tests()
            if targets:
                proc = subprocess.run(
                    [sys.executable, "-m", "pytest", *targets, "-k", "not test_healthz_live", "-q"],
                    cwd=str(self.staging_root),
                    env=staging_env,
                    capture_output=True,
                    text=True,
                    timeout=90,
                )
                checks["pytest"] = {"ok": proc.returncode == 0, "targets": targets, "returncode": proc.returncode}
                if proc.returncode != 0:
                    out_err = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[-800:]
                    self._verified = False
                    self._last_verify_report = {
                        "ok": False,
                        "stage": "pytest",
                        "error": f"Pytest mục tiêu thất bại ({', '.join(targets)}): {out_err}",
                        "checks": checks,
                    }
                    return self._last_verify_report

        self._verified = True
        self._last_verify_report = {"ok": True, "tx_id": self.tx_id, "checks": checks}
        return self._last_verify_report

    def commit(self) -> Dict[str, Any]:
        """Verify đạt 100% mới khóa RLock, lập snapshot UUID+SHA256 (Manifest) và ghi nguyên tử vào workspace."""
        global _LAST_ACTIVE_FILE
        try:
            if self._committed:
                return {"ok": False, "error": "Giao dịch này đã được commit trước đó."}
            if self._rolled_back or self._cleaned:
                return {"ok": False, "error": "Giao dịch đã bị hủy hoặc dọn dẹp."}
            if not self._staged_actions:
                return {"ok": False, "error": "Không có thao tác nào để commit."}

            if not self._verified:
                v_res = self.verify()
                if not v_res.get("ok"):
                    return {
                        "ok": False,
                        "tx_id": self.tx_id,
                        "error": f"Verify Gate thất bại ({v_res.get('stage', 'verify')}): {v_res.get('error')}",
                        "verify_report": v_res,
                    }

            with _TRANSACTION_LOCK:
                # Kiem tra xung dot thay doi ngoai luong truoc khi ghi
                for rel, orig in self._originals.items():
                    target = (self.project_root / rel).resolve()
                    cur_existed = target.is_file()
                    cur_sha = _sha256_bytes(target.read_bytes()) if cur_existed else ""
                    if cur_existed != orig["existed"] or cur_sha != orig["sha256"]:
                        return {
                            "ok": False,
                            "tx_id": self.tx_id,
                            "error": f"Xung đột ghi: '{rel}' đã bị thay đổi bên ngoài trước khi commit.",
                        }

                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                tx_dir = self.tx_manifest_dir / self.tx_id
                bak_root = tx_dir / "files"
                tx_dir.mkdir(parents=True, exist_ok=True)

                batch_records: List[Dict[str, Any]] = []
                write_plan: List[Tuple[str, str, Path, Optional[bytes], Dict[str, Any]]] = []
                total_added = 0
                total_removed = 0

                for rel, act in self._staged_actions.items():
                    orig = self._originals[rel]
                    target = (self.project_root / rel).resolve()
                    bak_path_str = ""
                    if orig["existed"]:
                        bak_file = bak_root / rel
                        _write_bytes_atomic(bak_file, orig["raw_bytes"])
                        bak_path_str = str(bak_file.resolve())

                    if act == "delete_file":
                        new_bytes: Optional[bytes] = None
                        new_sha = ""
                        added, removed = 0, len(orig["text"].splitlines())
                    else:
                        stage_file = self.staging_root / rel
                        new_bytes = stage_file.read_bytes()
                        new_sha = _sha256_bytes(new_bytes)
                        new_text = new_bytes.decode("utf-8", errors="ignore")
                        diff_lines = list(
                            difflib.unified_diff(
                                orig["text"].splitlines(),
                                new_text.splitlines(),
                                lineterm="",
                                n=1,
                            )
                        )
                        added = sum(1 for l in diff_lines if l.startswith("+") and not l.startswith("+++"))
                        removed = sum(1 for l in diff_lines if l.startswith("-") and not l.startswith("---"))

                    total_added += added
                    total_removed += removed
                    rec = {
                        "file": rel,
                        "action": act,
                        "existed": orig["existed"],
                        "orig_sha256": orig["sha256"],
                        "new_sha256": new_sha,
                        "backup_file": bak_path_str,
                        "added": added,
                        "removed": removed,
                        "newline": "CRLF" if orig["newline"] == "\r\n" else "LF",
                    }
                    batch_records.append(rec)
                    write_plan.append((rel, act, target, new_bytes, orig))

                manifest = {
                    "tx_id": self.tx_id,
                    "timestamp": ts,
                    "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
                    "summary": self.summary,
                    "status": "prepared",
                    "files": batch_records,
                }
                manifest_path = tx_dir / "manifest.json"
                _write_bytes_atomic(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))

                applied_so_far: List[Tuple[str, Path, Dict[str, Any]]] = []
                try:
                    for rel, act, target, new_bytes, orig in write_plan:
                        if act == "delete_file":
                            if target.is_file():
                                target.unlink()
                        else:
                            assert new_bytes is not None
                            _write_bytes_atomic(target, new_bytes)
                        applied_so_far.append((rel, target, orig))
                except Exception as io_exc:
                    for _rel_r, target_r, orig_r in reversed(applied_so_far):
                        try:
                            if orig_r["existed"]:
                                _write_bytes_atomic(target_r, orig_r["raw_bytes"])
                            elif target_r.is_file():
                                target_r.unlink()
                        except Exception:
                            pass
                    manifest["status"] = "rolled_back_io_error"
                    manifest["error"] = str(io_exc)
                    _write_bytes_atomic(
                        manifest_path,
                        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
                    )
                    return {
                        "ok": False,
                        "tx_id": self.tx_id,
                        "rolled_back": True,
                        "error": f"Lỗi I/O giữa lô, đã tự động hoàn tác nguyên trạng cả lô: {io_exc}",
                    }

                manifest["status"] = "committed"
                _write_bytes_atomic(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
                self._manifest_path = manifest_path

                hist = _load_history(self.history_meta)
                hist.append({
                    "tx_id": self.tx_id,
                    "timestamp": ts,
                    "summary": self.summary,
                    "manifest_path": str(manifest_path.resolve()),
                    "files": batch_records,
                })
                _save_history(hist, self.history_meta)
                if self.project_root == PROJECT_ROOT.resolve():
                    for r in batch_records:
                        if r["action"] != "delete_file":
                            _LAST_ACTIVE_FILE = r["file"]
                    _invalidate_index()
                self._committed = True
                return {
                    "ok": True,
                    "tx_id": self.tx_id,
                    "manifest_path": str(manifest_path.resolve()),
                    "files": [r["file"] for r in batch_records],
                    "added_lines": total_added,
                    "removed_lines": total_removed,
                    "timestamp": ts,
                    "summary": self.summary,
                }
        finally:
            self.cleanup()

    def rollback(self) -> Dict[str, Any]:
        """Hủy bản vá Staging (nếu chưa commit) hoặc hoàn tác nguyên tử theo Manifest UUID+SHA256 (nếu đã commit)."""
        try:
            if self._rolled_back:
                return {"ok": True, "tx_id": self.tx_id, "mode": "already_rolled_back"}
            if not self._committed:
                self._rolled_back = True
                return {
                    "ok": True,
                    "tx_id": self.tx_id,
                    "mode": "staging_discarded",
                    "text": "Đã hủy bản vá trong Staging và dọn sạch thư mục tạm.",
                }
            with _TRANSACTION_LOCK:
                if not self._manifest_path or not self._manifest_path.is_file():
                    return {"ok": False, "tx_id": self.tx_id, "error": "Không tìm thấy Transaction Manifest để hoàn tác."}
                manifest = json.loads(self._manifest_path.read_text(encoding="utf-8"))
                ok_int, err_int = _verify_manifest_integrity(manifest)
                if not ok_int:
                    return {"ok": False, "tx_id": self.tx_id, "error": err_int}
                ok_res, restored, err_res = _restore_from_manifest(
                    manifest.get("files") or [],
                    project_root=self.project_root,
                )
                if not ok_res:
                    return {"ok": False, "tx_id": self.tx_id, "error": f"Không thể hoàn tác giao dịch: {err_res}"}
                manifest["status"] = "rolled_back"
                _write_bytes_atomic(
                    self._manifest_path,
                    json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
                )
                hist = _load_history(self.history_meta)
                hist = [h for h in hist if h.get("tx_id") != self.tx_id]
                _save_history(hist, self.history_meta)
                if self.project_root == PROJECT_ROOT.resolve():
                    _invalidate_index()
                self._rolled_back = True
                return {
                    "ok": True,
                    "tx_id": self.tx_id,
                    "files": restored,
                    "text": f"Đã hoàn tác giao dịch {self.tx_id[:8]} ({len(restored)} file).",
                }
        finally:
            self.cleanup()


def apply_batch_atomically(
    file_ops: List[Dict[str, Any]],
    summary: str = "",
    confirmed: bool = False,
    run_pytest: bool = True,
    test_targets: Optional[List[str]] = None,
) -> Dict[str, Any]:
    if not file_ops:
        return {"ok": False, "error": "Không co thao tac file nao de ap dung."}
    with StagingPatchTransaction(
        summary=summary,
        confirmed=confirmed,
        run_pytest=run_pytest,
        test_targets=test_targets,
    ) as tx:
        st_res = tx.stage_batch(file_ops)
        if not st_res.get("ok"):
            return st_res
        return tx.commit()


def rollback_last_edit() -> Dict[str, Any]:
    with _TRANSACTION_LOCK:
        hist = _load_history()
        if not hist:
            return {"ok": False, "text": "Chưa có lịch sử sửa code nào để hoàn tác bạn nhé."}
        last_batch = hist[-1]
        manifest_path_str = str(last_batch.get("manifest_path") or "")
        records = last_batch.get("files") or []
        manifest_obj: Optional[Dict[str, Any]] = None
        if manifest_path_str and Path(manifest_path_str).is_file():
            try:
                manifest_obj = json.loads(Path(manifest_path_str).read_text(encoding="utf-8"))
                ok_int, err_int = _verify_manifest_integrity(manifest_obj)
                if not ok_int:
                    return {"ok": False, "text": f"Không thể hoàn tác vì snapshot không toàn vẹn: {err_int}"}
                records = manifest_obj.get("files") or records
            except Exception as exc:
                return {"ok": False, "text": f"Không đọc được Transaction Manifest: {exc}"}

        ok_res, restored, err_res = _restore_from_manifest(records, project_root=PROJECT_ROOT)
        if not ok_res:
            return {"ok": False, "text": f"Không thể hoàn tác sửa code: {err_res}"}
        if not restored:
            return {"ok": False, "text": "Không tìm thấy file sao lưu hợp lệ để hoàn tác bạn nhé."}

        if manifest_obj is not None and manifest_path_str:
            manifest_obj["status"] = "rolled_back"
            _write_bytes_atomic(
                Path(manifest_path_str),
                json.dumps(manifest_obj, ensure_ascii=False, indent=2).encode("utf-8"),
            )
        hist.pop()
        _save_history(hist)
        _invalidate_index()
        return {
            "ok": True,
            "tx_id": last_batch.get("tx_id", ""),
            "files": restored,
            "text": f"Mình đã hoàn tác {len(restored)} file ({', '.join(restored)}) về phiên bản trước đó bạn nhé.",
        }


def list_project_files(subdir: str = "", limit: int = 35) -> Dict[str, Any]:
    idx = _get_code_index()
    prefix = str(subdir or "").strip().replace("\\", "/").lower()
    files = sorted([rel for rel in idx.keys() if not prefix or rel.lower().startswith(prefix)])
    if not files:
        return {"ok": True, "files": [], "text": f"Không có file mã nguồn nào khớp với '{subdir}' bạn nhé."}
    shown = files[:limit]
    extra = f" (và còn {len(files) - limit} file khác)" if len(files) > limit else ""
    return {"ok": True, "files": files, "text": f"Dự án hiện có {len(files)} file mã nguồn: {', '.join(shown)}{extra}."}


def read_file_snippet(file_hint: str, start_line: int = 1, end_line: int = 200, max_chars: int = 12000) -> Dict[str, Any]:
    global _LAST_ACTIVE_FILE
    target = resolve_project_file(file_hint)
    if not target or not target.is_file():
        return {"ok": False, "text": f"Mình không tìm thấy file '{file_hint}' trong dự án bạn nhé."}
    file_lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
    total = len(file_lines)
    if total == 0:
        return {"ok": True, "file": _rel_str(target), "total_lines": 0, "start_line": 0, "end_line": 0, "has_more": False, "text": "(File rong)"}
    s = max(1, min(int(start_line or 1), total))
    e = min(total, max(s, int(end_line or (s + 199))), s + 249)
    rel = _rel_str(target)
    _LAST_ACTIVE_FILE = rel
    out_lines: List[str] = []
    char_count = 0
    actual_end = s
    for i in range(s, e + 1):
        row = f"{i}: {file_lines[i - 1]}"
        if out_lines and char_count + len(row) + 1 > max_chars:
            break
        out_lines.append(row)
        char_count += len(row) + 1
        actual_end = i
    has_more = actual_end < total
    snippet = "\n".join(out_lines)
    return {
        "ok": True,
        "file": rel,
        "total_lines": total,
        "start_line": s,
        "end_line": actual_end,
        "has_more": has_more,
        "next_start_line": (actual_end + 1) if has_more else None,
        "text": f"File {rel} (tổng {total} dòng, đang xem dòng {s}-{actual_end}):\n{snippet}",
    }


def get_file_outline(file_hint: str, max_symbols: int = 120) -> Dict[str, Any]:
    """Trích xuất bản đồ cấu trúc (class, function, method, heading + số dòng) để đọc sâu nhanh."""
    target = resolve_project_file(file_hint)
    if not target or not target.is_file():
        return {"ok": False, "error": f"Khong tim thay file '{file_hint}'."}
    text = target.read_text(encoding="utf-8", errors="ignore")
    file_lines = text.splitlines()
    rel = _rel_str(target)
    symbols: List[Dict[str, Any]] = []
    suffix = target.suffix.lower()

    if suffix == ".py":
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    kind = "class" if isinstance(node, ast.ClassDef) else "def"
                    symbols.append({
                        "kind": kind,
                        "name": node.name,
                        "line": int(getattr(node, "lineno", 1)),
                        "end_line": int(getattr(node, "end_lineno", getattr(node, "lineno", 1))),
                    })
            symbols.sort(key=lambda x: x["line"])
        except SyntaxError as exc:
            return {"ok": False, "file": rel, "total_lines": len(file_lines), "error": f"Loi cu phap Python dong {exc.lineno}: {exc.msg}"}
    elif suffix in (".js", ".ts", ".jsx", ".tsx"):
        pat = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?(function\s+\w+|class\s+\w+|const\s+\w+\s*=\s*(?:async\s*)?\()")
        for idx, ln in enumerate(file_lines, 1):
            if pat.search(ln):
                symbols.append({"kind": "symbol", "name": ln.strip()[:90], "line": idx})
    elif suffix in (".md", ".txt"):
        for idx, ln in enumerate(file_lines, 1):
            if ln.lstrip().startswith("#"):
                symbols.append({"kind": "heading", "name": ln.strip()[:100], "line": idx})
    else:
        return {"ok": True, "file": rel, "total_lines": len(file_lines), "symbols": [], "note": "Dung read_file voi start_line/end_line de doc chi tiet."}

    return {
        "ok": True,
        "file": rel,
        "total_lines": len(file_lines),
        "symbol_count": len(symbols),
        "symbols": symbols[:max_symbols],
    }


def search_codebase_deep(query: str, path_filter: str = "", context_lines: int = 2, max_results: int = 25) -> Dict[str, Any]:
    """Tìm kiếm mã nguồn sâu có kèm dòng ngữ cảnh (grep -C) và lọc thư mục/đuôi file."""
    q = str(query or "").strip()
    if not q:
        return {"ok": False, "error": "Thieu tu khoa tim kiem."}
    q_low = q.lower()
    pf_low = str(path_filter or "").strip().replace("\\", "/").lower()
    ctx = max(0, min(int(context_lines or 0), 5))
    hits: List[Dict[str, Any]] = []
    idx = _get_code_index(ttl=5.0)
    for rel in sorted(idx.keys()):
        if pf_low and pf_low not in rel.lower():
            continue
        p = (PROJECT_ROOT / rel).resolve()
        if not p.is_file():
            continue
        try:
            file_lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            continue
        for i, ln in enumerate(file_lines):
            if q_low in ln.lower():
                s = max(0, i - ctx)
                e = min(len(file_lines), i + ctx + 1)
                block = "\n".join(f"{k + 1}: {file_lines[k][:180]}" for k in range(s, e))
                hits.append({"file": rel, "line": i + 1, "snippet": block})
                if len(hits) >= max_results:
                    return {"ok": True, "count": len(hits), "truncated": True, "hits": hits}
    return {"ok": True, "count": len(hits), "truncated": False, "hits": hits}


def check_project_health() -> Dict[str, Any]:
    errors: List[str] = []
    checked = 0
    for rel in sorted(_get_code_index().keys()):
        p = (PROJECT_ROOT / rel).resolve()
        if p.suffix.lower() in (".py", ".json", ".yaml", ".yml", ".js", ".html"):
            checked += 1
            try:
                ok, msg = validate_syntax(p, _read_text_preserve_newlines(p))
                if not ok:
                    errors.append(f"{rel}: {msg}")
            except Exception as exc:
                errors.append(f"{rel}: {exc}")

    vl_file = PROJECT_ROOT / "config" / "voice_lock.json"
    if vl_file.is_file():
        try:
            vl_cfg = json.loads(vl_file.read_text(encoding="utf-8"))
            if not str(vl_cfg.get("primary_edge_voice") or "").startswith("vi-VN-"):
                errors.append("config/voice_lock.json: primary_edge_voice phai la giong vi-VN-*")
            if not vl_cfg.get("forbid_cross_language_fallback", False):
                errors.append("config/voice_lock.json: forbid_cross_language_fallback phai la true")
        except Exception as exc:
            errors.append(f"config/voice_lock.json: {exc}")
    sp_file = PROJECT_ROOT / "lumi_os" / "server" / "speech.py"
    if sp_file.is_file():
        sp_src = sp_file.read_text(encoding="utf-8", errors="ignore")
        if "if (-not $v)" not in sp_src:
            errors.append("lumi_os/server/speech.py: thieu lop chan giong tieng Anh SAPI5 (if (-not $v))")
    if not errors:
        return {"ok": True, "checked": checked, "errors": [], "text": f"Đã kiểm tra cú pháp {checked} file (Python, JSON, YAML, JS, HTML) và khóa giọng tiếng Việt — tất cả đều hợp lệ bạn nhé."}
    return {"ok": False, "checked": checked, "errors": errors, "text": f"Phát hiện {len(errors)} lỗi cú pháp trong {checked} file: " + "; ".join(errors[:5])}


def show_last_diff() -> Dict[str, Any]:
    hist = _load_history()
    if hist:
        last = hist[-1]
        parts = [f"{f['file']} ({f['action']}, +{f.get('added', 0)}/-{f.get('removed', 0)} dòng)" for f in last.get("files", [])]
        return {"ok": True, "batch": last, "text": f"Lần sửa gần nhất ({last['timestamp']} - {last.get('summary', '')}): " + "; ".join(parts) + "."}
    return {"ok": True, "text": "Chưa có thay đổi sửa code nào được ghi nhận bạn nhé."}


def delete_lines_instant(file_hint: str, start_line: int, end_line: int, confirmed: bool = False) -> Dict[str, Any]:
    target = resolve_project_file(file_hint)
    if not target:
        return {"ok": False, "text": f"Không tìm thấy file '{file_hint}' trong dự án bạn nhé."}
    lines = _read_text_preserve_newlines(target).splitlines(keepends=True)
    if start_line < 1 or end_line < start_line or start_line > len(lines):
        return {"ok": False, "text": f"Số dòng {start_line}-{end_line} vượt quá phạm vi file ({len(lines)} dòng) bạn nhé."}
    end_c = min(end_line, len(lines))
    res = apply_batch_atomically(
        [{"action": "edit", "file": _rel_str(target), "full_content": "".join(lines[:start_line - 1] + lines[end_c:])}],
        summary=f"Xoa dong {start_line}-{end_c}",
        confirmed=confirmed,
    )
    if not res.get("ok"):
        return {"ok": False, "text": f"Không thể xóa dòng: {res.get('error')}"}
    res["text"] = f"Mình đã xóa dòng {start_line} đến {end_c} trong {res['files'][0]} bạn nhé."
    return res


def delete_symbol_instant(symbol_name: str, file_hint: str = "", confirmed: bool = False) -> Dict[str, Any]:
    target: Optional[Path] = resolve_project_file(file_hint) if file_hint else None
    if not target:
        for h in search_codebase(symbol_name, max_results=5):
            if any(k in h["preview"] for k in (f"def {symbol_name}", f"class {symbol_name}", f"function {symbol_name}")):
                target = (PROJECT_ROOT / h["file"]).resolve()
                break
    if not target or not target.is_file():
        return {"ok": False, "text": f"Không tìm thấy hàm hoặc lớp '{symbol_name}' trong dự án bạn nhé."}
    text = _read_text_preserve_newlines(target)
    lines = text.splitlines(keepends=True)
    ext = target.suffix.lower()
    if ext == ".py":
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == symbol_name:
                s = (node.decorator_list[0].lineno if getattr(node, "decorator_list", None) else node.lineno) - 1
                e = node.end_lineno
                res = apply_batch_atomically(
                    [{"action": "edit", "file": _rel_str(target), "full_content": "".join(lines[:s] + lines[e:])}],
                    summary=f"Xoa {symbol_name}",
                    confirmed=confirmed,
                )
                if not res.get("ok"):
                    return {"ok": False, "text": f"Không xóa được '{symbol_name}': {res.get('error')}"}
                res["text"] = f"Mình đã xóa toàn bộ {symbol_name} trong {res['files'][0]} (bỏ {res['removed_lines']} dòng) bạn nhé."
                return res
    if ext in (".js", ".jsx", ".ts", ".tsx"):
        pat = re.compile(rf"^\s*(?:async\s+)?function\s+{re.escape(symbol_name)}\s*\(")
        start_i = next((i for i, l in enumerate(lines) if pat.search(l)), -1)
        if start_i != -1:
            depth, opened, end_i = 0, False, start_i
            for idx in range(start_i, len(lines)):
                for ch in lines[idx]:
                    if ch == "{":
                        depth += 1
                        opened = True
                    elif ch == "}":
                        depth -= 1
                if opened and depth <= 0:
                    end_i = idx + 1
                    break
            if opened and end_i > start_i:
                res = apply_batch_atomically(
                    [{"action": "edit", "file": _rel_str(target), "full_content": "".join(lines[:start_i] + lines[end_i:])}],
                    summary=f"Xoa ham JS {symbol_name}",
                    confirmed=confirmed,
                )
                if not res.get("ok"):
                    return {"ok": False, "text": f"Không xóa được '{symbol_name}': {res.get('error')}"}
                res["text"] = f"Mình đã xóa hàm {symbol_name} trong {res['files'][0]} (bỏ {res['removed_lines']} dòng) bạn nhé."
                return res
    return {"ok": False, "text": f"Chưa tách được khối '{symbol_name}' trong {_rel_str(target)} bạn nhé."}


def update_json_key_instant(key_name: str, raw_val: str, file_hint: str = "config/runtime_tuning.json") -> Optional[Dict[str, Any]]:
    target = resolve_project_file(file_hint)
    if not target or target.suffix.lower() != ".json":
        return None
    try:
        raw_text = _read_text_preserve_newlines(target)
        nl = _detect_newline(raw_text)
        data = json.loads(raw_text)
        if not isinstance(data, dict) or key_name not in data:
            return None
        v_str = raw_val.strip().rstrip(".!?").strip("\"'")
        if v_str.lower() in ("true", "bật"):
            parsed: Any = True
        elif v_str.lower() in ("false", "tắt"):
            parsed = False
        else:
            try:
                parsed = int(v_str) if re.fullmatch(r"-?\d+", v_str) else float(v_str.replace(",", "."))
            except ValueError:
                parsed = v_str
        data[key_name] = parsed
        dumped = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if nl == "\r\n":
            dumped = dumped.replace("\n", "\r\n")
        res = apply_batch_atomically(
            [{"action": "edit", "file": _rel_str(target), "full_content": dumped}],
            summary=f"Doi {key_name} = {parsed}",
        )
        if res.get("ok"):
            res["text"] = f"Mình đã đổi {key_name} thành {parsed} trong {res['files'][0]} ngay lập tức bạn nhé."
        return res
    except Exception:
        return None


def try_handle_code_command(user_text: str) -> Optional[Dict[str, Any]]:
    raw = str(user_text or "").strip()
    low = raw.lower()
    if not raw:
        return None
    m_file = FILE_RE.search(raw)
    file_hint = m_file.group(1) if m_file else ""

    if not file_hint and QUESTION_RE.search(low):
        return None

    if re.search(r"(hoàn tác|rollback|khôi phục|quay lại).*(sửa code|code|file vừa sửa|xóa)", low):
        return rollback_last_edit()
    if re.search(r"(lịch sử|danh sách).*(sửa code|backup code|sao lưu code)", low):
        hist = list_edit_history(5)
        if not hist:
            return {"ok": True, "text": "Chưa có lần sửa code nào được ghi nhận bạn nhé."}
        parts = [f"{h['timestamp']}: {', '.join(f['file'] for f in h.get('files', []))} ({h.get('summary', '')})" for h in hist]
        return {"ok": True, "history": hist, "text": "Các lần sửa code gần nhất: " + "; ".join(parts) + "."}
    if re.search(r"(xem diff|thay đổi vừa sửa|vừa sửa gì|chi tiết sửa code)", low):
        return show_last_diff()
    if re.search(r"(kiểm tra lỗi code|check lỗi code|kiểm tra cú pháp|test cú pháp|quét lỗi dự án)", low):
        return check_project_health()
    if re.search(r"(xem cấu trúc dự án|liệt kê file|danh sách file code)", low):
        return list_project_files()
    if re.search(r"^(?:xem|đọc|mở)\s+(?:file|code)\s+", low) and file_hint:
        m_rng = re.search(r"dòng\s*(\d+)(?:\s*(?:đến|tới|-)\s*(\d+))?", low)
        s_l = int(m_rng.group(1)) if m_rng else 1
        e_l = int(m_rng.group(2)) if (m_rng and m_rng.group(2)) else (s_l + 35)
        return read_file_snippet(file_hint, s_l, e_l)

    m_search = re.match(r"^(?:tìm code|tra code|tìm hàm|tìm trong code)\s+(.+)$", low)
    if m_search:
        q = raw[len(raw) - len(m_search.group(1)):].strip()
        hits = search_codebase(q, max_results=5)
        if not hits:
            return {"ok": True, "text": f"Mình không tìm thấy đoạn code nào khớp với '{q}' trong dự án bạn nhé."}
        desc = "; ".join(f"{h['file']} dòng {h['line']}" for h in hits[:4])
        return {"ok": True, "hits": hits, "text": f"Mình tìm thấy '{q}' tại: {desc}."}

    m_del_lines = re.search(r"(?:xóa|bỏ)\s*dòng\s*(\d+)(?:\s*(?:đến|tới|-)\s*(\d+))?", low)
    if m_del_lines and (file_hint or _LAST_ACTIVE_FILE):
        return delete_lines_instant(file_hint or _LAST_ACTIVE_FILE, int(m_del_lines.group(1)), int(m_del_lines.group(2) or m_del_lines.group(1)))

    m_del_sym = re.search(r"(?:xóa|bỏ)\s*(?:hàm|function|class|lớp)\s+([a-zA-Z_][a-zA-Z0-9_]*)", raw, flags=re.IGNORECASE)
    if m_del_sym:
        return delete_symbol_instant(m_del_sym.group(1), file_hint)

    if re.search(r"^(?:hãy\s+)?(?:xóa|bỏ)\s+file\s+", low) and file_hint and not re.search(r"(dòng|hàm|đoạn|phần|trong)", low):
        res = apply_batch_atomically([{"action": "delete_file", "file": file_hint}], summary=f"Xoa file {file_hint}")
        if not res.get("ok"):
            return {"ok": False, "text": f"Không thể xóa file {file_hint}: {res.get('error')}"}
        res["text"] = f"Mình đã sao lưu và xóa file {res['files'][0]} bạn nhé. Nói hoàn tác sửa code để lấy lại."
        return res

    m_cfg = re.search(r"(?:đổi|chỉnh|đặt|sửa)\s+([a-z][a-z0-9_]{3,})\s*(?:thành|bằng|=|lên|xuống)\s*([^\s,;]+)", raw, flags=re.IGNORECASE)
    if m_cfg:
        cfg_res = update_json_key_instant(m_cfg.group(1), m_cfg.group(2), file_hint or "config/runtime_tuning.json")
        if cfg_res and cfg_res.get("ok"):
            return cfg_res

    return None
