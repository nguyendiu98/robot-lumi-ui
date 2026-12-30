"""International Enterprise UI Standard Tests (LUMI-MASTER-SPEC-2026-V10.0).

Programmatically verifies across ALL HTML, CSS, 7 modular JS files, Blade, and Mock Server UI surfaces:
- 0% Emojis, 0% <canvas>, 0% forbidden Unicode icon glyphs
- 0% external CDN links (100% offline enterprise autonomy)
- Controlled inline SVG security (0% <script> or inline JS handlers inside SVG)
- Legacy fake canvas files (lumi-face.js, lumi-radar.js) deleted
- Anti-Clutter rules: #liveMediaDock hidden, #contextualDrawer hidden, #roboticsStage hidden,
  #cmdPaletteBackdrop hidden, single .lumi-btn-primary, <= 7 fixed controls in Kiosk mode
- Exact W3C WCAG 2.2 AAA relative luminance contrast >= 7.59:1 on Light & Dark themes
"""
import os
import re
from html.parser import HTMLParser

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

UI_SURFACES = [
    os.path.join(ROOT_DIR, "web", "dialogue_1on1.html"),
    os.path.join(ROOT_DIR, "web", "kiosk.html"),
    os.path.join(ROOT_DIR, "web", "assets", "css", "lumi-design-system.css"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-icons.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-charts.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-sse.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-ui-store.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-autonomous.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-robotics-studio.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-sensors-hub.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-scenes.js"),
    os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-app.js"),
    os.path.join(ROOT_DIR, "infra", "laravel-admin", "resources", "views", "dashboard.blade.php"),
    os.path.join(ROOT_DIR, "infra", "mock_server.py"),
]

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
    "\u2630",  # ☰
    "\u2318",  # ⌘
    "\u2715",  # ✕
    "\u21b5",  # ↵
    "\u21bb",  # ↻
    "\u21ba",  # ↺
    "\u2713",  # ✓
    "\u26a0",  # ⚠
    "\u25cf",  # ●
    "\u2022",  # •
    "\u26f6",  # ⛶
    "\u2197",  # ↗
]

EXTERNAL_CDN_RE = re.compile(
    r"https?://(?:fonts\.googleapis\.com|fonts\.gstatic\.com|cdn\.jsdelivr\.net|unpkg\.com|cdnjs\.cloudflare\.com)",
    re.IGNORECASE,
)

UNSAFE_SVG_RE = re.compile(
    r"<svg\b(?:(?!</svg>)[\s\S])*?(?:<script\b|javascript:|\bon[a-z]+\s*=)",
    re.IGNORECASE,
)


def _hex_to_rgb(hex_color: str):
    h = hex_color.strip().lstrip("#")
    assert len(h) == 6, f"Expected 6-digit hex color, got {hex_color}"
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _relative_luminance(hex_color: str) -> float:
    def _lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _hex_to_rgb(hex_color)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = _relative_luminance(fg_hex)
    l2 = _relative_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _parse_css_block_vars(css_text: str, selector: str) -> dict:
    pattern = re.compile(re.escape(selector) + r"\s*\{([^}]*)\}", re.DOTALL)
    m = pattern.search(css_text)
    assert m, f"CSS selector {selector} not found"
    block = m.group(1)
    return {k: v.strip() for k, v in re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})\s*;", block)}


def test_legacy_fake_canvas_scripts_deleted():
    assert not os.path.exists(os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-face.js"))
    assert not os.path.exists(os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-radar.js"))


def test_zero_emoji_canvas_glyphs_cdn_and_safe_vector_svg_across_all_surfaces():
    for path in UI_SURFACES:
        assert os.path.isfile(path), f"Missing UI file: {path}"
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        rel = os.path.relpath(path, ROOT_DIR)
        assert not EMOJI_RE.search(content), f"Emoji found in {rel}"
        assert "<canvas" not in content.lower(), f"<canvas> found in {rel}"
        assert not EXTERNAL_CDN_RE.search(content), f"External CDN URL found in {rel}"
        assert not UNSAFE_SVG_RE.search(content), f"Unsafe SVG script/handler found in {rel}"
        for g in FORBIDDEN_GLYPHS:
            assert g not in content, f"Forbidden icon glyph U+{ord(g):04X} found in {rel}"


def test_wcag_2_2_aaa_contrast_light_and_dark_themes():
    css_path = os.path.join(ROOT_DIR, "web", "assets", "css", "lumi-design-system.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()

    light = _parse_css_block_vars(css, ":root")
    dark = _parse_css_block_vars(css, '[data-theme="dark"]')

    light_pairs = [
        ("--text-primary", "--bg-canvas"),
        ("--text-primary", "--bg-surface"),
        ("--text-secondary", "--bg-surface"),
        ("--text-muted", "--bg-canvas"),
        ("--text-muted", "--bg-surface"),
        ("--text-muted", "--bg-subtle"),
        ("--accent-primary", "--bg-surface"),
        ("--accent-primary", "--bg-canvas"),
        ("--on-accent", "--accent-primary"),
        ("--status-safe", "--bg-surface"),
        ("--status-warn", "--bg-surface"),
        ("--status-danger", "--bg-surface"),
        ("--status-danger", "--bg-canvas"),
        ("--estop-fg", "--estop-bg"),
    ]
    for fg, bg in light_pairs:
        ratio = _contrast_ratio(light[fg], light[bg])
        assert ratio >= 7.59, f"Light contrast {fg} ({light[fg]}) on {bg} ({light[bg]}) = {ratio:.2f}:1 < 7.59:1"

    dark_pairs = [
        ("--text-primary", "--bg-canvas"),
        ("--text-primary", "--bg-surface"),
        ("--text-secondary", "--bg-surface"),
        ("--text-muted", "--bg-canvas"),
        ("--text-muted", "--bg-surface"),
        ("--text-muted", "--bg-subtle"),
        ("--accent-primary", "--bg-surface"),
        ("--on-accent", "--accent-primary"),
        ("--status-safe", "--bg-surface"),
        ("--status-warn", "--bg-surface"),
        ("--status-danger", "--bg-surface"),
        ("--estop-fg", "--estop-bg"),
    ]
    for fg, bg in dark_pairs:
        ratio = _contrast_ratio(dark[fg], dark[bg])
        assert ratio >= 7.59, f"Dark contrast {fg} ({dark[fg]}) on {bg} ({dark[bg]}) = {ratio:.2f}:1 < 7.59:1"

    assert "orientation: portrait" in css
    assert "min-height: 46px" in css
    assert "border-bottom: 2px solid" in css
    assert "border-bottom: 2px dashed" in css


def test_anti_clutter_dom_structure_and_kiosk_control_budget():
    html_path = os.path.join(ROOT_DIR, "web", "dialogue_1on1.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    # Single .lumi-btn-primary across the entire viewport
    primary_count = len(re.findall(r'class="[^"]*\blumi-btn-primary\b[^"]*"', html))
    assert primary_count == 1, f"Expected exactly 1 .lumi-btn-primary, found {primary_count}"

    # Conditional surfaces must be hidden by default
    for elem_id in (
        "liveMediaDock",
        "contextualDrawer",
        "adminModalBackdrop",
        "cmdPaletteBackdrop",
        "roboticsStage",
        "sensorsStage",
        "activityStage",
        "scenesStage",
        "sceneFullscreenOverlay",
        "globalEstopBanner",
        "newReplyPill",
    ):
        m = re.search(rf'id="{elem_id}"[^>]*>', html)
        assert m, f"Missing element #{elem_id}"
        assert "hidden" in m.group(0), f"Element #{elem_id} must have hidden attribute by default"

    # Static campus directory view & sidebar entry removed by decision UI-1 (Campus KB/RAG preserved)
    assert 'id="directoryStage"' not in html
    assert 'id="navDirectoryBtn"' not in html

    # Admin modal token input gate removed by decision UI-2 (local LAN demo; Close + 6 tabs preserved)
    for removed_id in (
        "adminTokenControls",
        "adminAuthBadge",
        "adminTokenInput",
        "toggleAdminTokenBtn",
        "verifyTokenBtn",
        "logoutAdminTokenBtn",
    ):
        assert f'id="{removed_id}"' not in html, f"Expected #{removed_id} to be removed in UI-2"
    assert 'id="closeAdminModalBtn"' in html
    for tab_id in ("tuning", "audio", "providers", "training", "configs", "diagnostics"):
        assert f'data-admin-tab="{tab_id}"' in html, f"Missing admin tab '{tab_id}'"

    # Count fixed interactive controls visible in Kiosk mode inside <header> and <footer>
    VOID_TAGS = {"input", "img", "br", "hr", "meta", "link"}

    class _KioskCounter(HTMLParser):
        def __init__(self):
            super().__init__()
            self.zone_depth = 0
            self.skip_stack = []
            self.controls = []

        def handle_starttag(self, tag, attrs):
            ad = dict(attrs)
            cls = ad.get("class", "").split()
            if tag in ("header", "footer"):
                self.zone_depth += 1
            if self.skip_stack:
                if tag not in VOID_TAGS:
                    self.skip_stack.append(tag)
                return
            is_skipped = (ad.get("id") == "liveMediaDock") or ("lumi-admin-only" in cls)
            if self.zone_depth > 0 and is_skipped:
                if tag not in VOID_TAGS:
                    self.skip_stack.append(tag)
                return
            if self.zone_depth > 0:
                if tag in ("button", "select", "input"):
                    if tag == "input" and ad.get("type") == "file":
                        return
                    self.controls.append(ad.get("id") or tag)

        def handle_endtag(self, tag):
            if self.skip_stack and self.skip_stack[-1] == tag:
                self.skip_stack.pop()
            if tag in ("header", "footer"):
                self.zone_depth = max(0, self.zone_depth - 1)

    parser = _KioskCounter()
    parser.feed(html)
    assert len(parser.controls) <= 7, f"Kiosk fixed controls exceeded 7: {parser.controls}"


def test_light_theme_elevation_sunlight_completeness_and_studio_umd_boot():
    css_path = os.path.join(ROOT_DIR, "web", "assets", "css", "lumi-design-system.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()

    # Dedicated Light Theme layering & focus/autofill fixes
    assert '[data-theme="light"] .lumi-kpi-card' in css
    assert '[data-theme="light"] .lumi-composer-card' in css
    assert '[data-theme="light"] input:-webkit-autofill' in css
    assert "--focus-ring:" in css
    assert "--backdrop-modal:" in css

    # Sunlight high-contrast block must override tints and input backgrounds completely
    sunlight = _parse_css_block_vars(css, '[data-contrast="sunlight"]')
    for req_var in ("--bg-canvas", "--input-bg", "--status-safe", "--status-danger", "--surface-safe-tint"):
        assert req_var in sunlight, f"Missing {req_var} in [data-contrast=\"sunlight\"]"

    # Robotics studio UMD wrapper must pass root into factory(root)
    studio_path = os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-robotics-studio.js")
    with open(studio_path, "r", encoding="utf-8") as f:
        studio_js = f.read()
    assert "factory(root)" in studio_js
    assert "function (root)" in studio_js


def test_laravel_admin_v10_wcag_aaa_contrast_and_crud_routes():
    blade_path = os.path.join(ROOT_DIR, "infra", "laravel-admin", "resources", "views", "dashboard.blade.php")
    with open(blade_path, "r", encoding="utf-8") as f:
        blade = f.read()

    # Blade Light & Dark themes must meet WCAG 2.2 AAA >= 7.59:1
    light = _parse_css_block_vars(blade, ":root")
    dark = _parse_css_block_vars(blade, '[data-theme="dark"]')
    pairs = [
        ("--text-primary", "--bg-canvas"),
        ("--text-primary", "--bg-surface"),
        ("--text-secondary", "--bg-surface"),
        ("--text-muted", "--bg-canvas"),
        ("--text-muted", "--bg-surface"),
        ("--accent-primary", "--bg-surface"),
        ("--on-accent", "--accent-primary"),
        ("--status-safe", "--bg-surface"),
        ("--status-warn", "--bg-surface"),
        ("--status-danger", "--bg-surface"),
        ("--estop-fg", "--estop-bg"),
    ]
    for theme_name, palette in (("Laravel Light", light), ("Laravel Dark", dark)):
        for fg, bg in pairs:
            ratio = _contrast_ratio(palette[fg], palette[bg])
            assert ratio >= 7.59, f"{theme_name} contrast {fg} ({palette[fg]}) on {bg} ({palette[bg]}) = {ratio:.2f}:1 < 7.59:1"

    # No inline JS event handlers in Blade template
    assert "onsubmit=" not in blade.lower()
    assert "onclick=" not in blade.lower()

    # Verify v10 Laravel Admin routes & controllers
    with open(os.path.join(ROOT_DIR, "infra", "laravel-admin", "routes", "web.php"), "r", encoding="utf-8") as f:
        web_php = f.read()
    for route_name in (
        "dashboard.snapshot",
        "dashboard.edge_status",
        "knowledge.update",
        "knowledge.toggle",
        "knowledge.destroy",
        "knowledge.export.csv",
        "robot.cmd.expression",
        "robot.cmd.smart_mode",
        "robot.cmd.nav_goal",
    ):
        assert route_name in web_php, f"Missing Laravel web route: {route_name}"

    with open(os.path.join(ROOT_DIR, "infra", "laravel-admin", "routes", "api.php"), "r", encoding="utf-8") as f:
        api_php = f.read()
    for api_ep in ("'sync'", "'dashboard/snapshot'", "'fleet'", "'robot/expression'", "'robot/smart_mode'"):
        assert api_ep in api_php, f"Missing Laravel API route: {api_ep}"


def test_technical_seo_and_semantic_html_across_all_dashboards():
    """Verify Enterprise Technical SEO, Semantic HTML5, single <h1>, and Admin noindex across all panels."""
    # 1. Public Web HMI Dashboard (dialogue_1on1.html)
    dialogue_html = open(os.path.join(ROOT_DIR, "web", "dialogue_1on1.html"), "r", encoding="utf-8").read()
    assert len(re.findall(r"<h1\b", dialogue_html, re.IGNORECASE)) == 1, "dialogue_1on1.html must have exactly 1 <h1>"
    assert len(re.findall(r"<main\b", dialogue_html, re.IGNORECASE)) == 1, "dialogue_1on1.html must have exactly 1 <main>"
    for token in (
        'name="description"',
        'name="robots" content="index, follow"',
        'rel="canonical"',
        'rel="icon" type="image/svg+xml" href="/assets/img/favicon.svg"',
        'property="og:title"',
        'property="og:description"',
        'name="twitter:card"',
        'application/ld+json',
        '"BreadcrumbList"',
        '"featureList"',
        'class="lumi-breadcrumb"',
        'class="lumi-sens-figure"',
        'class="lumi-sr-only"',
        'scope="col"',
        'id="interimBar"',
        'id="composerMicToggleBtn"',
        'id="sidebarMicToggleBtn"',
    ):
        assert token in dialogue_html, f"Missing SEO/accessibility token in dialogue_1on1.html: {token}"

    # 2. Public Kiosk (kiosk.html) — zoomable viewport, single <h1>, <main>, canonical, JSON-LD
    kiosk_html = open(os.path.join(ROOT_DIR, "web", "kiosk.html"), "r", encoding="utf-8").read()
    assert "user-scalable=no" not in kiosk_html, "kiosk.html must not disable pinch zoom (Lighthouse SEO/A11y)"
    assert len(re.findall(r"<h1\b", kiosk_html, re.IGNORECASE)) == 1, "kiosk.html must have exactly 1 <h1>"
    assert len(re.findall(r"<main\b", kiosk_html, re.IGNORECASE)) == 1, "kiosk.html must have exactly 1 <main>"
    for token in ('name="description"', 'rel="canonical"', 'property="og:title"', 'application/ld+json', 'href="/assets/img/favicon.svg"'):
        assert token in kiosk_html, f"Missing SEO token in kiosk.html: {token}"

    # 3. Private Admin Consoles (Laravel Blade & Mock Server) — strict noindex, nofollow + single <h1>
    blade_html = open(os.path.join(ROOT_DIR, "infra", "laravel-admin", "resources", "views", "dashboard.blade.php"), "r", encoding="utf-8").read()
    assert len(re.findall(r"<h1\b", blade_html, re.IGNORECASE)) == 1, "dashboard.blade.php must have exactly 1 <h1>"
    assert 'name="robots" content="noindex, nofollow, noarchive"' in blade_html
    assert 'name="description"' in blade_html
    assert 'href="/assets/img/favicon.svg"' in blade_html

    mock_py = open(os.path.join(ROOT_DIR, "infra", "mock_server.py"), "r", encoding="utf-8").read()
    assert 'name="robots" content="noindex, nofollow, noarchive"' in mock_py
    assert "'/robots.txt'" in mock_py

    # 4. Technical SEO assets: robots.txt, sitemap.xml, site.webmanifest, favicon.svg
    web_robots = open(os.path.join(ROOT_DIR, "web", "robots.txt"), "r", encoding="utf-8").read()
    assert "Disallow: /api/" in web_robots and "Sitemap:" in web_robots
    admin_robots = open(os.path.join(ROOT_DIR, "infra", "laravel-admin", "public", "robots.txt"), "r", encoding="utf-8").read()
    assert "Disallow: /" in admin_robots
    sitemap_xml = open(os.path.join(ROOT_DIR, "web", "sitemap.xml"), "r", encoding="utf-8").read()
    assert "/dialogue_1on1.html" in sitemap_xml and "/kiosk.html" in sitemap_xml and "?view=sensors" in sitemap_xml and "?view=scenes" in sitemap_xml
    manifest = open(os.path.join(ROOT_DIR, "web", "site.webmanifest"), "r", encoding="utf-8").read()
    assert "/assets/img/favicon.svg" in manifest
    favicon_svg = open(os.path.join(ROOT_DIR, "web", "assets", "img", "favicon.svg"), "r", encoding="utf-8").read()
    assert "<svg" in favicon_svg and not UNSAFE_SVG_RE.search(favicon_svg)


def test_ten_scenic_themes_wcag_2_2_aaa_contrast_and_controls():
    """Verify all 10 Light & Dark scenic themes (5 Light + 5 Dark) meet WCAG 2.2 AAA >= 7.59:1 contrast."""
    css_path = os.path.join(ROOT_DIR, "web", "assets", "css", "lumi-design-system.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()

    light_scenes = (
        "daylight-slate",
        "hanoi-sunrise",
        "spring-blossom",
        "bamboo-mist",
        "halong-breeze",
    )
    dark_scenes = (
        "obsidian-core",
        "mid-autumn-night",
        "hoian-lanterns",
        "aurora-borealis",
        "milky-galaxy",
    )

    common_pairs = [
        ("--text-primary", "--bg-canvas"),
        ("--text-primary", "--bg-surface"),
        ("--text-secondary", "--bg-surface"),
        ("--text-muted", "--bg-canvas"),
        ("--text-muted", "--bg-surface"),
        ("--text-muted", "--bg-subtle"),
        ("--accent-primary", "--bg-surface"),
        ("--on-accent", "--accent-primary"),
        ("--status-safe", "--bg-surface"),
        ("--status-warn", "--bg-surface"),
        ("--status-danger", "--bg-surface"),
        ("--estop-fg", "--estop-bg"),
    ]

    for sid in light_scenes:
        pal = _parse_css_block_vars(css, f'[data-scene="{sid}"]')
        for fg, bg in common_pairs + [("--accent-primary", "--bg-canvas")]:
            ratio = _contrast_ratio(pal[fg], pal[bg])
            assert ratio >= 7.59, f"Light scene '{sid}' contrast {fg} ({pal[fg]}) on {bg} ({pal[bg]}) = {ratio:.2f}:1 < 7.59:1"

    for sid in dark_scenes:
        pal = _parse_css_block_vars(css, f'[data-scene="{sid}"]')
        for fg, bg in common_pairs:
            ratio = _contrast_ratio(pal[fg], pal[bg])
            assert ratio >= 7.59, f"Dark scene '{sid}' contrast {fg} ({pal[fg]}) on {bg} ({pal[bg]}) = {ratio:.2f}:1 < 7.59:1"

    # Verify Scene Studio HTML & JS expose all 10 scenes and settings controls
    scenes_js = open(os.path.join(ROOT_DIR, "web", "assets", "js", "lumi-scenes.js"), "r", encoding="utf-8").read()
    for sid in light_scenes + dark_scenes:
        assert f"id: '{sid}'" in scenes_js, f"Missing scene '{sid}' in lumi-scenes.js"

    dialogue_html = open(os.path.join(ROOT_DIR, "web", "dialogue_1on1.html"), "r", encoding="utf-8").read()
    for elem_id in (
        "lumiSceneBackdrop",
        "navScenesBtn",
        "sceneQuickBtn",
        "sceneQuickPopover",
        "scenesStage",
        "sceneGalleryGrid",
        "sceneAutoScheduleChk",
        "sceneDaySelect",
        "sceneNightSelect",
        "sceneSaveServerBtn",
    ):
        assert f'id="{elem_id}"' in dialogue_html, f"Missing scene UI element #{elem_id}"


def test_admin_lan_ui_implicit_token_blocks_public_ip_and_cross_site():
    from lumi_os.server import app as app_srv

    class _DummyHandler:
        def __init__(self, client_ip, headers, path="/api/config?file=audio_params.json"):
            self.client_address = (client_ip, 54321)
            self.headers = headers
            self.path = path

        _client_ip = app_srv.Handler._client_ip
        _is_trusted_lan_ui_request = app_srv.Handler._is_trusted_lan_ui_request
        _extract_token = app_srv.Handler._extract_token

    expected_tok = app_srv.get_active_admin_token()

    # 1. Trusted same-origin local/RFC1918 LAN UI request gets server .env token implicitly
    lan_ok = _DummyHandler(
        "192.168.1.42",
        {
            "X-Lumi-Local-UI": "1",
            "Host": "192.168.1.10:8085",
            "Origin": "http://192.168.1.10:8085",
            "Sec-Fetch-Site": "same-origin",
        },
    )
    assert lan_ok._is_trusted_lan_ui_request() is True
    assert lan_ok._extract_token() == expected_tok

    # 2. Raw request without X-Lumi-Local-UI header does NOT get implicit token
    raw_lan = _DummyHandler("192.168.1.42", {"Host": "192.168.1.10:8085"})
    assert raw_lan._is_trusted_lan_ui_request() is False
    assert raw_lan._extract_token() == ""

    # 3. Public Internet IP or proxied public X-Forwarded-For is strictly rejected
    pub_direct = _DummyHandler("203.0.113.55", {"X-Lumi-Local-UI": "1"})
    assert pub_direct._is_trusted_lan_ui_request() is False
    assert pub_direct._extract_token() == ""

    pub_xff = _DummyHandler(
        "127.0.0.1",
        {"X-Lumi-Local-UI": "1", "X-Forwarded-For": "8.8.8.8, 127.0.0.1"},
    )
    assert pub_xff._is_trusted_lan_ui_request() is False
    assert pub_xff._extract_token() == ""

    # 4. Cross-site browser request (CSRF attempt on LAN) is strictly rejected
    csrf_sec = _DummyHandler(
        "192.168.1.42",
        {"X-Lumi-Local-UI": "1", "Sec-Fetch-Site": "cross-site"},
    )
    assert csrf_sec._is_trusted_lan_ui_request() is False
    assert csrf_sec._extract_token() == ""

    csrf_origin = _DummyHandler(
        "192.168.1.42",
        {
            "X-Lumi-Local-UI": "1",
            "Host": "192.168.1.10:8085",
            "Origin": "https://evil.example.com",
        },
    )
    assert csrf_origin._is_trusted_lan_ui_request() is False
    assert csrf_origin._extract_token() == ""




