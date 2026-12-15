#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/deploy_verify.py
Bo kiem dinh 4 Cong tu dong truoc phat hanh (LUMI-MASTER-SPEC-2026-V10.0):
- Cong 1: Toan ven ma nguon Python (py_compile + Built-in AST Undefined-Name Linter + optional flake8/ruff)
          & JavaScript (node --check tren toan bo 7 mo-dun JS)
- Cong 2: Kiem dinh Giao dien Precision Vector HMI v10.0
          (0 Emoji, 0 Forbidden Glyphs, 0 <canvas>, 0 External CDN, SVG an toan 100%, xoa file canvas gia)
- Cong 3: Toan ven 30+ tep WAV 5 ngon ngu tai robot/audio_fixed/, xoa ban trung hong o goc,
          cau hinh JSON/YAML & SQLite PRAGMA quick_check
- Cong 4: Chay toan bo bo kiem thu tu dong pytest & kiem_tra_toan_dien.py
"""
import ast
import builtins
import glob
import importlib.util
import json
import os
import py_compile
import re
import shutil
import sqlite3
import subprocess
import sys
import wave

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0000FE0F"
    "]",
    flags=re.UNICODE,
)
FORBIDDEN_GLYPHS = [
    "\u2630", "\u2318", "\u2715", "\u21b5", "\u21bb",
    "\u21ba", "\u2713", "\u26a0", "\u25cf", "\u2022", "\u26f6", "\u2197",
]
EXTERNAL_CDN_RE = re.compile(
    r"https?://(?:fonts\.googleapis\.com|fonts\.gstatic\.com|cdn\.jsdelivr\.net|unpkg\.com|cdnjs\.cloudflare\.com)",
    re.IGNORECASE,
)
UNSAFE_SVG_RE = re.compile(r"<svg\b(?:(?!</svg>)[\s\S])*?(?:<script\b|javascript:|\bon[a-z]+\s*=)", re.IGNORECASE)

FRONTEND_JS_MODULES = (
    "lumi-icons.js",
    "lumi-charts.js",
    "lumi-sse.js",
    "lumi-ui-store.js",
    "lumi-autonomous.js",
    "lumi-robotics-studio.js",
    "lumi-sensors-hub.js",
    "lumi-galaxy-webgl.js",
    "lumi-scenes.js",
    "lumi-app.js",
)

_BUILTINS = set(dir(builtins)) | {
    "__file__", "__name__", "__package__", "__spec__", "__doc__", "__builtins__",
}


class _AstUndefinedNameChecker(ast.NodeVisitor):
    """Zero-dependency static analyzer catching undefined names & duplicate arguments."""

    def __init__(self, rel_path: str):
        self.rel_path = rel_path
        self.scopes = [set(_BUILTINS)]
        self.errors = []

    def _define(self, name: str):
        self.scopes[-1].add(name)

    def _is_defined(self, name: str) -> bool:
        return any(name in sc for sc in reversed(self.scopes))

    def _collect_targets(self, target):
        if isinstance(target, ast.Name):
            self._define(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for elt in target.elts:
                self._collect_targets(elt)
        elif isinstance(target, ast.Starred):
            self._collect_targets(target.value)

    def _predeclare(self, stmts):
        for stmt in stmts:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                self._define(stmt.name)
            elif isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    self._define(alias.asname or alias.name.split(".")[0])
            elif isinstance(stmt, ast.ImportFrom):
                for alias in stmt.names:
                    if alias.name == "*":
                        self._define("__STAR_IMPORT__")
                    else:
                        self._define(alias.asname or alias.name)
            elif isinstance(stmt, ast.Assign):
                for t in stmt.targets:
                    self._collect_targets(t)
            elif isinstance(stmt, ast.AnnAssign):
                self._collect_targets(stmt.target)
            elif isinstance(stmt, (ast.For, ast.AsyncFor)):
                self._collect_targets(stmt.target)
                self._predeclare(stmt.body)
                self._predeclare(stmt.orelse)
            elif isinstance(stmt, (ast.With, ast.AsyncWith)):
                for item in stmt.items:
                    if item.optional_vars:
                        self._collect_targets(item.optional_vars)
                self._predeclare(stmt.body)
            elif isinstance(stmt, ast.If):
                self._predeclare(stmt.body)
                self._predeclare(stmt.orelse)
            elif isinstance(stmt, ast.Try):
                self._predeclare(stmt.body)
                for h in stmt.handlers:
                    if h.name:
                        self._define(h.name)
                    self._predeclare(h.body)
                self._predeclare(stmt.orelse)
                self._predeclare(stmt.finalbody)
            elif isinstance(stmt, ast.While):
                self._predeclare(stmt.body)
                self._predeclare(stmt.orelse)

    def visit_Module(self, node):
        self._predeclare(node.body)
        if "__STAR_IMPORT__" in self.scopes[-1]:
            return
        self.generic_visit(node)

    def _visit_fn(self, node):
        for d in node.decorator_list:
            self.visit(d)
        for d in node.args.defaults + [x for x in node.args.kw_defaults if x is not None]:
            self.visit(d)
        self.scopes.append(set())
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            self._define(arg.arg)
        if node.args.vararg:
            self._define(node.args.vararg.arg)
        if node.args.kwarg:
            self._define(node.args.kwarg.arg)
        self._predeclare(node.body)
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()

    visit_FunctionDef = _visit_fn
    visit_AsyncFunctionDef = _visit_fn

    def visit_ClassDef(self, node):
        for b in node.bases:
            self.visit(b)
        for kw in node.keywords:
            self.visit(kw.value)
        for d in node.decorator_list:
            self.visit(d)
        self.scopes.append(set())
        self._predeclare(node.body)
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()

    def visit_Lambda(self, node):
        self.scopes.append(set())
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            self._define(arg.arg)
        if node.args.vararg:
            self._define(node.args.vararg.arg)
        if node.args.kwarg:
            self._define(node.args.kwarg.arg)
        self.visit(node.body)
        self.scopes.pop()

    def _visit_comp(self, generators, exprs):
        self.scopes.append(set())
        for gen in generators:
            self.visit(gen.iter)
            self._collect_targets(gen.target)
            for cond in gen.ifs:
                self.visit(cond)
        for e in exprs:
            self.visit(e)
        self.scopes.pop()

    def visit_ListComp(self, node):
        self._visit_comp(node.generators, [node.elt])

    def visit_SetComp(self, node):
        self._visit_comp(node.generators, [node.elt])

    def visit_GeneratorExp(self, node):
        self._visit_comp(node.generators, [node.elt])

    def visit_DictComp(self, node):
        self._visit_comp(node.generators, [node.key, node.value])

    def visit_NamedExpr(self, node):
        self.visit(node.value)
        self._collect_targets(node.target)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load) and not self._is_defined(node.id):
            self.errors.append(f"AST F821 undefined name '{node.id}' in {self.rel_path}:{node.lineno}")


def _find_node() -> str:
    for p in ("/mnt/c/Program Files/nodejs/node.exe", "/usr/bin/node", "/usr/local/bin/node"):
        if os.path.isfile(p):
            return p
    return shutil.which("node") or ""


def _collect_python_sources() -> list:
    py_files = [
        os.path.join(ROOT_DIR, "main.py"),
        os.path.join(ROOT_DIR, "server", "mock_server.py"),
    ]
    for pattern in (
        os.path.join(ROOT_DIR, "lumi_os", "*.py"),
        os.path.join(ROOT_DIR, "lumi_os", "*", "*.py"),
        os.path.join(ROOT_DIR, "legacy_standalone", "*.py"),
        os.path.join(ROOT_DIR, "scripts", "*.py"),
        os.path.join(ROOT_DIR, "tb3_avoid", "tb3_avoid", "*.py"),
        os.path.join(ROOT_DIR, "tb3_avoid", "scripts", "gazebo_lumi_controller.py"),
    ):
        py_files.extend(glob.glob(pattern))
    return sorted({os.path.abspath(p) for p in py_files if os.path.isfile(p)})


def gate_1_static_code() -> tuple:
    errors = []
    py_files = _collect_python_sources()
    for pf in py_files:
        rel = os.path.relpath(pf, ROOT_DIR)
        try:
            py_compile.compile(pf, doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"py_compile failed on {rel}: {exc}")
            continue
        # Built-in AST undefined-name static check on core modular packages
        if rel.startswith("lumi_os" + os.sep) or rel in ("main.py", os.path.join("scripts", "deploy_verify.py")):
            try:
                with open(pf, "r", encoding="utf-8") as f:
                    tree = ast.parse(f.read(), filename=pf)
                checker = _AstUndefinedNameChecker(rel)
                checker.visit(tree)
                errors.extend(checker.errors)
            except Exception as exc:
                errors.append(f"AST parse error on {rel}: {exc}")

    # Optional external flake8 if installed in current Python interpreter
    if importlib.util.find_spec("flake8") is not None:
        rc = subprocess.run(
            [
                sys.executable, "-m", "flake8",
                "--select=E9,F63,F7,F82,F821,F822,F823,F811,F831",
                "--exclude=install,build,log,.pytest_cache,__pycache__",
                ".",
            ],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
        )
        if rc.returncode != 0:
            detail = (rc.stdout.strip() + "\n" + rc.stderr.strip()).strip()
            errors.append(f"flake8 errors:\n{detail}")

    node_bin = _find_node()
    if node_bin:
        for js in FRONTEND_JS_MODULES:
            js_path = os.path.join(ROOT_DIR, "web", "assets", "js", js)
            if not os.path.isfile(js_path):
                errors.append(f"Missing required JS module: web/assets/js/{js}")
                continue
            arg_path = js_path
            if node_bin.lower().endswith(".exe") and arg_path.startswith("/mnt/") and len(arg_path) > 6 and arg_path[6] == "/":
                arg_path = f"{arg_path[5].upper()}:\\{arg_path[7:].replace('/', chr(92))}"
            res = subprocess.run(
                [node_bin, "--check", arg_path],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=10,
            )
            if res.returncode != 0:
                errors.append(f"node --check failed on {js}: {res.stderr.strip()}")
    return len(errors) == 0, errors


def gate_2_ui_vector_standard() -> tuple:
    errors = []
    for deleted_js in ("lumi-face.js", "lumi-radar.js"):
        p = os.path.join(ROOT_DIR, "web", "assets", "js", deleted_js)
        if os.path.exists(p):
            errors.append(f"Legacy fake canvas file must be deleted: web/assets/js/{deleted_js}")

    ui_files = [
        os.path.join(ROOT_DIR, "web", "dialogue_1on1.html"),
        os.path.join(ROOT_DIR, "web", "kiosk.html"),
        os.path.join(ROOT_DIR, "web", "assets", "css", "lumi-design-system.css"),
        os.path.join(ROOT_DIR, "server", "laravel-admin", "resources", "views", "dashboard.blade.php"),
    ] + [os.path.join(ROOT_DIR, "web", "assets", "js", js) for js in FRONTEND_JS_MODULES]

    for uf in ui_files:
        if not os.path.isfile(uf):
            errors.append(f"Missing required UI file: {os.path.relpath(uf, ROOT_DIR)}")
            continue
        with open(uf, "r", encoding="utf-8") as f:
            txt = f.read()
        rel = os.path.relpath(uf, ROOT_DIR)
        if EMOJI_RE.search(txt):
            errors.append(f"Emoji detected in {rel}")
        if "<canvas" in txt.lower():
            errors.append(f"Legacy <canvas> tag detected in {rel}")
        if EXTERNAL_CDN_RE.search(txt):
            errors.append(f"External CDN URL detected in {rel}")
        if UNSAFE_SVG_RE.search(txt):
            errors.append(f"Unsafe script or inline handler inside SVG in {rel}")
        for glyph in FORBIDDEN_GLYPHS:
            if glyph in txt:
                errors.append(f"Forbidden icon glyph U+{ord(glyph):04X} detected in {rel}")
    return len(errors) == 0, errors


# Backward-compatible alias
gate_2_ui_zero_icon = gate_2_ui_vector_standard


def gate_3_audio_configs_db() -> tuple:
    errors = []
    # Broken duplicate root audio_fixed/ should stay removed (canonical home is robot/audio_fixed/)
    root_audio_dup = os.path.join(ROOT_DIR, "audio_fixed")
    if os.path.exists(root_audio_dup):
        errors.append("Duplicate root audio_fixed/ must not exist; canonical assets live in robot/audio_fixed/")

    audio_dir = os.path.join(ROOT_DIR, "robot", "audio_fixed")
    expected = [
        "earcon_boot_ready.wav",
        "earcon_wake_ack.wav",
        "earcon_barge_in.wav",
        "earcon_privacy_clear.wav",
        "earcon_estop_alert.wav",
    ]
    for pref in ("filler", "welcome", "offline", "repeat", "battery_low"):
        for lang in ("vi", "en", "zh", "ko", "ja"):
            expected.append(f"{pref}_{lang}.wav")
    for fname in expected:
        p = os.path.join(audio_dir, fname)
        if not os.path.isfile(p):
            errors.append(f"Missing WAV asset: robot/audio_fixed/{fname}")
            continue
        try:
            with wave.open(p, "rb") as wf:
                if wf.getnframes() <= 0:
                    errors.append(f"Empty WAV asset: {fname}")
        except Exception as exc:
            errors.append(f"Corrupt WAV asset {fname}: {exc}")

    # Validate JSON configs
    for jrel in ("config/audio_params.json", "config/runtime_tuning.json", "data/tts_lexicon.json", "data/holdout_eval_30.json"):
        jp = os.path.join(ROOT_DIR, jrel)
        if not os.path.isfile(jp):
            errors.append(f"Missing JSON file: {jrel}")
            continue
        try:
            with open(jp, "r", encoding="utf-8") as f:
                json.load(f)
        except Exception as exc:
            errors.append(f"Invalid JSON in {jrel}: {exc}")

    # Validate YAML configs
    try:
        import yaml
        for yrel in (
            "config/dialogue_rules.yaml",
            "config/hardware_pins.yaml",
            "config/nav2_params.yaml",
            "config/diff_drive_controllers.yaml",
            "robot/src/lumi_core/config/lumi.yaml",
        ):
            yp = os.path.join(ROOT_DIR, yrel)
            if not os.path.isfile(yp):
                errors.append(f"Missing YAML file: {yrel}")
                continue
            with open(yp, "r", encoding="utf-8") as f:
                parsed = yaml.safe_load(f)
            if not isinstance(parsed, dict):
                errors.append(f"YAML root must be mapping in {yrel}")
    except ImportError:
        pass

    # SQLite quick_check
    db_path = os.path.join(ROOT_DIR, "data", "robot_local_store.db")
    if os.path.isfile(db_path):
        try:
            with sqlite3.connect(db_path, timeout=5.0) as conn:
                res = conn.execute("PRAGMA quick_check").fetchone()
                if not res or res[0] != "ok":
                    errors.append(f"SQLite quick_check failed: {res}")
        except Exception as exc:
            errors.append(f"SQLite open error: {exc}")

    return len(errors) == 0, errors


def gate_4_tests() -> tuple:
    errors = []
    res1 = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT_DIR)
    if res1.returncode != 0:
        errors.append(f"pytest failed with exit code {res1.returncode}")
    res2 = subprocess.run([sys.executable, os.path.join(ROOT_DIR, "scripts", "kiem_tra_toan_dien.py")], cwd=ROOT_DIR)
    if res2.returncode != 0:
        errors.append(f"kiem_tra_toan_dien.py failed with exit code {res2.returncode}")
    return len(errors) == 0, errors


def main():
    skip_tests = "--skip-tests" in sys.argv
    gates = [
        ("GATE 1: Static Code Integrity (Python + AST Linter + 7 JS Modules)", gate_1_static_code),
        ("GATE 2: Precision Vector HMI v10.0 Standard (0 Emoji/Canvas/CDN + Safe SVG)", gate_2_ui_vector_standard),
        ("GATE 3: 30+ Studio WAV Audio Assets, Configs & SQLite WAL", gate_3_audio_configs_db),
    ]
    if not skip_tests:
        gates.append(("GATE 4: Full Pytest & System Health Suite", gate_4_tests))

    print("====================================================================")
    print("  ROBOT LUMI AUTONOMOUS OS v10.0 - DEPLOY VERIFICATION (4 GATES)    ")
    print("====================================================================")
    all_ok = True
    for title, fn in gates:
        ok, errs = fn()
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {title}")
        for e in errs:
            print(f"       - {e}")
        all_ok = all_ok and ok

    print("====================================================================")
    if all_ok:
        print("RESULT: ALL VERIFICATION GATES PASSED. READY FOR 24/7 DEPLOYMENT.")
        return 0
    print("RESULT: DEPLOY VERIFICATION FAILED. FIX ISSUES ABOVE BEFORE RELEASE.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
