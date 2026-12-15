<!DOCTYPE html>
<html lang="vi" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="csrf-token" content="{{ csrf_token() }}">
  <title>LUMI Admin OS v{{ $appVersion ?? '10.0.0' }} / HPC - Trung tâm Quản trị Robot &amp; Tri thức</title>
  <meta name="description" content="Cổng quản trị nội bộ Robot LUMI OS v10.0: giám sát đội robot ROS 2, quản lý kho tri thức HPC, đồng bộ Outbox, API Vault và điều khiển MQTT thời gian thực.">
  <meta name="robots" content="noindex, nofollow, noarchive">
  <meta name="theme-color" content="#F1F5F9" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#090A0C" media="(prefers-color-scheme: dark)">
  <link rel="icon" type="image/svg+xml" href="/assets/img/favicon.svg">
  <style>
    :root {
      color-scheme: light;
      /* Daylight Slate Executive Light Theme (WCAG 2.2 AAA >= 8.10:1) */
      --bg-canvas: #F1F5F9;
      --bg-sidebar: #FFFFFF;
      --bg-surface: #FFFFFF;
      --bg-subtle: #EDF2F7;
      --bg-hover: #E2E8F0;
      --input-bg: #FFFFFF;
      --border-hairline: #CBD5E1;
      --border-strong: #64748B;
      --text-primary: #0F172A;
      --text-secondary: #1E293B;
      --text-muted: #334155;
      --accent-primary: #1D3B64;
      --accent-hover: #132948;
      --on-accent: #FFFFFF;
      --status-safe: #0C5230;
      --status-warn: #733604;
      --status-danger: #8C1616;
      --estop-bg: #8C1616;
      --estop-fg: #FFFFFF;
      --surface-safe-tint: #EBF9F1;
      --surface-warn-tint: #FEF7EA;
      --surface-danger-tint: #FDF0F0;
      --surface-accent-tint: #E8F0FA;
      --bar-track: #CBD5E1;
      --focus-ring: rgba(29, 59, 100, 0.20);
      --backdrop-modal: rgba(15, 23, 42, 0.45);
      --shadow-xs: 0 1px 2px rgba(15, 23, 42, 0.06), 0 1px 1px rgba(15, 23, 42, 0.04);
      --shadow-md: 0 10px 28px rgba(15, 23, 42, 0.14);
      --font-sans: "IBM Plex Sans", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
      --font-mono: "IBM Plex Mono", "Cascadia Mono", ui-monospace, SFMono-Regular, Consolas, monospace;
      --radius-xs: 4px;
      --radius-sm: 6px;
      --radius-md: 8px;
      --radius-lg: 10px;
    }
    [data-theme="dark"] {
      color-scheme: dark;
      /* Executive Obsidian & Graphite Dark Theme (WCAG 2.2 AAA >= 8.13:1) */
      --bg-canvas: #090A0C;
      --bg-sidebar: #0E1013;
      --bg-surface: #131519;
      --bg-subtle: #1A1D23;
      --bg-hover: #22262E;
      --input-bg: #101217;
      --border-hairline: #252932;
      --border-strong: #3B414F;
      --text-primary: #F2F4F7;
      --text-secondary: #D1D5DE;
      --text-muted: #AEB4C2;
      --accent-primary: #B4BCCB;
      --accent-hover: #CDD4E0;
      --on-accent: #090A0C;
      --status-safe: #58E096;
      --status-warn: #F2C864;
      --status-danger: #FF9494;
      --estop-bg: #8E1818;
      --estop-fg: #FFFFFF;
      --surface-safe-tint: #102118;
      --surface-warn-tint: #231D0F;
      --surface-danger-tint: #261315;
      --surface-accent-tint: #1D2129;
      --bar-track: #232730;
      --focus-ring: rgba(180, 188, 203, 0.18);
      --backdrop-modal: rgba(0, 0, 0, 0.72);
      --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.35);
      --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.62);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: var(--font-sans);
      background: var(--bg-canvas);
      color: var(--text-primary);
      min-height: 100vh;
      line-height: 1.55;
      font-size: 14px;
      -webkit-font-smoothing: antialiased;
    }
    [hidden] { display: none !important; }
    button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible, a:focus-visible {
      outline: 2px solid var(--accent-primary);
      outline-offset: 2px;
    }
    .ico {
      display: inline-block;
      vertical-align: middle;
      flex-shrink: 0;
    }
    .dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      display: inline-block;
      flex-shrink: 0;
      background: var(--text-muted);
    }
    .dot.safe { background: var(--status-safe); }
    .dot.warn { background: var(--status-warn); }
    .dot.danger { background: var(--status-danger); }

    /* Layout Shell */
    .admin-layout {
      display: grid;
      grid-template-columns: 244px minmax(0, 1fr);
      min-height: 100vh;
    }
    @media (max-width: 980px) {
      .admin-layout { grid-template-columns: 1fr; }
    }

    /* Sidebar */
    .sidebar {
      background: var(--bg-sidebar);
      border-right: 1px solid var(--border-hairline);
      padding: 18px 14px;
      display: flex;
      flex-direction: column;
      gap: 16px;
      box-shadow: var(--shadow-xs);
    }
    @media (min-width: 981px) {
      .sidebar {
        position: sticky;
        top: 0;
        height: 100vh;
        overflow-y: auto;
      }
    }
    .brand-block {
      padding: 2px 6px 14px;
      border-bottom: 1px solid var(--border-hairline);
    }
    .brand-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .brand-block .brand-name {
      font-size: 16px;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--text-primary);
    }
    .brand-ver {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      padding: 2px 7px;
      border-radius: var(--radius-xs);
      border: 1px solid var(--border-hairline);
      background: var(--bg-subtle);
      color: var(--text-secondary);
    }
    .brand-block p {
      font-size: 12px;
      color: var(--text-muted);
      margin-top: 3px;
    }
    .nav-list {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .nav-btn {
      appearance: none;
      width: 100%;
      text-align: left;
      padding: 9px 11px;
      border-radius: var(--radius-sm);
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-secondary);
      font-family: inherit;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 9px;
      position: relative;
      transition: background-color 120ms ease, color 120ms ease, border-color 120ms ease;
    }
    .nav-btn:hover {
      background: var(--bg-subtle);
      color: var(--text-primary);
    }
    .nav-btn.is-active {
      background: var(--surface-accent-tint);
      border-color: var(--border-strong);
      color: var(--accent-primary);
      font-weight: 600;
    }
    .nav-btn.is-active::before {
      content: "";
      position: absolute;
      left: -1px;
      top: 7px;
      bottom: 7px;
      width: 3px;
      border-radius: 2px;
      background: var(--accent-primary);
    }
    [data-theme="light"] .nav-btn.is-active {
      border-color: #A8C0DC;
    }
    .nav-badge {
      margin-left: auto;
      font-family: var(--font-mono);
      font-size: 10.5px;
      font-weight: 600;
      color: var(--text-muted);
    }
    .sidebar-foot {
      margin-top: auto;
      padding-top: 14px;
      border-top: 1px solid var(--border-hairline);
      display: flex;
      flex-direction: column;
      gap: 7px;
    }

    /* Topbar & Main Content */
    .main-col {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .topbar {
      min-height: 54px;
      background: var(--bg-surface);
      border-bottom: 1px solid var(--border-hairline);
      padding: 8px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      box-shadow: var(--shadow-xs);
    }
    .topbar-left {
      display: flex;
      align-items: center;
      gap: 12px;
      min-width: 0;
    }
    .topbar-title {
      font-weight: 700;
      font-size: 15.5px;
      letter-spacing: -0.01em;
    }
    .topbar-sync-note {
      font-family: var(--font-mono);
      font-size: 11.5px;
      color: var(--text-muted);
    }
    .topbar-right {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .content-area {
      padding: 20px 24px 32px;
      max-width: 1360px;
      width: 100%;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    /* Tags, Buttons & Controls */
    .status-tag {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: var(--radius-xs);
      border: 1px solid var(--border-hairline);
      background: var(--bg-subtle);
      color: var(--text-secondary);
      font-size: 11.5px;
      font-weight: 600;
      font-family: var(--font-mono);
      white-space: nowrap;
    }
    .status-tag.safe { border-color: var(--status-safe); color: var(--status-safe); background: var(--surface-safe-tint); }
    .status-tag.warn { border-color: var(--status-warn); color: var(--status-warn); background: var(--surface-warn-tint); }
    .status-tag.danger { border-color: var(--status-danger); color: var(--status-danger); background: var(--surface-danger-tint); }

    .btn {
      appearance: none;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 7px;
      padding: 7px 13px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border-strong);
      background: var(--bg-surface);
      color: var(--text-primary);
      font-family: inherit;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      white-space: nowrap;
      box-shadow: var(--shadow-xs);
      transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
    }
    .btn:hover {
      background: var(--bg-hover);
      border-color: var(--accent-primary);
    }
    [data-theme="light"] .btn:not(.btn-primary):not(.btn-danger) {
      border-color: #94A3B8;
    }
    [data-theme="light"] .btn:not(.btn-primary):not(.btn-danger):hover {
      background: var(--surface-accent-tint);
      border-color: var(--accent-primary);
      color: var(--accent-primary);
    }
    .btn-sm { padding: 5px 10px; font-size: 12px; }
    .btn-primary {
      background: var(--accent-primary);
      border-color: var(--accent-primary);
      color: var(--on-accent);
    }
    .btn-primary:hover {
      background: var(--accent-hover);
      border-color: var(--accent-hover);
    }
    [data-theme="dark"] .btn-primary {
      background: #232833;
      border-color: #495264;
      color: #F2F4F7;
    }
    [data-theme="dark"] .btn-primary:hover {
      background: #2E3544;
      border-color: #636F85;
      color: #F2F4F7;
    }
    .btn-danger {
      background: var(--estop-bg);
      border-color: var(--estop-bg);
      color: var(--estop-fg);
    }
    .btn-danger:hover { filter: brightness(1.08); }
    .btn-danger-outline {
      background: var(--surface-danger-tint);
      border-color: var(--status-danger);
      color: var(--status-danger);
    }
    .btn-danger-outline:hover {
      background: var(--estop-bg);
      color: var(--estop-fg);
    }

    /* Flash Alerts */
    .alerts { display: flex; flex-direction: column; gap: 8px; }
    .alert {
      padding: 10px 14px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border-hairline);
      font-size: 13px;
      font-weight: 600;
    }
    .alert.success { border-color: var(--status-safe); background: var(--surface-safe-tint); color: var(--status-safe); }
    .alert.warn { border-color: var(--status-warn); background: var(--surface-warn-tint); color: var(--status-warn); }
    .alert.error { border-color: var(--status-danger); background: var(--surface-danger-tint); color: var(--status-danger); }

    /* Cards & Grids */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
    }
    @media (max-width: 1020px) { .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 560px) { .kpi-grid { grid-template-columns: 1fr; } }

    .card {
      background: var(--bg-surface);
      border: 1px solid var(--border-hairline);
      border-radius: var(--radius-md);
      padding: 16px 18px;
      box-shadow: var(--shadow-xs);
    }
    .kpi-label {
      font-size: 11.5px;
      font-weight: 600;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      color: var(--text-muted);
    }
    .kpi-val {
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.02em;
      margin: 5px 0 3px;
      font-variant-numeric: tabular-nums;
      color: var(--text-primary);
    }
    .kpi-sub { font-size: 12px; color: var(--text-muted); }

    .section-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      padding-bottom: 12px;
      margin-bottom: 14px;
      border-bottom: 1px solid var(--border-hairline);
    }
    .section-head h2 {
      font-size: 15px;
      font-weight: 700;
      letter-spacing: -0.01em;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }
    .head-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    /* Fleet Cards & Sparklines */
    .fleet-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
      gap: 12px;
    }
    .fleet-card {
      background: var(--bg-subtle);
      border: 1px solid var(--border-hairline);
      border-radius: var(--radius-sm);
      padding: 12px 14px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    [data-theme="light"] .fleet-card { background: #F8FAFC; }
    .fleet-card-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .fleet-id { font-family: var(--font-mono); font-size: 13px; font-weight: 700; }
    .fleet-meta { font-size: 12px; color: var(--text-muted); }

    .spark-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
    }
    @media (max-width: 1020px) { .spark-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .spark-box {
      background: var(--bg-subtle);
      border: 1px solid var(--border-hairline);
      border-radius: var(--radius-sm);
      padding: 10px 12px;
    }
    [data-theme="light"] .spark-box { background: #F8FAFC; }
    .spark-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 11.5px;
      font-weight: 600;
      color: var(--text-muted);
      margin-bottom: 6px;
    }
    .spark-val { font-family: var(--font-mono); color: var(--text-primary); }
    .spark-canvas { height: 42px; }

    /* Forms & Inputs */
    .form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
    @media (max-width: 860px) { .form-grid { grid-template-columns: 1fr; } }
    .form-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-end; margin-bottom: 12px; }
    .field { display: flex; flex-direction: column; gap: 5px; flex: 1; min-width: 140px; }
    label { font-size: 12px; font-weight: 600; color: var(--text-secondary); }
    input:not([type="checkbox"]), select, textarea {
      background: var(--input-bg);
      color: var(--text-primary);
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      padding: 8px 10px;
      font-size: 13.5px;
      font-family: inherit;
      width: 100%;
      transition: border-color 120ms ease, box-shadow 120ms ease;
    }
    [data-theme="light"] input:not([type="checkbox"]),
    [data-theme="light"] select,
    [data-theme="light"] textarea {
      border-color: #94A3B8;
    }
    input:not([type="checkbox"]):focus, select:focus, textarea:focus {
      border-color: var(--accent-primary);
      outline: none;
      box-shadow: 0 0 0 3px var(--focus-ring);
    }
    textarea { min-height: 78px; resize: vertical; }
    .select-compact { width: auto !important; padding: 5px 9px !important; font-size: 12px !important; }

    /* Tables */
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td {
      padding: 9px 11px;
      text-align: left;
      border-bottom: 1px solid var(--border-hairline);
      vertical-align: top;
    }
    th {
      background: var(--bg-subtle);
      color: var(--text-secondary);
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      white-space: nowrap;
    }
    [data-theme="light"] th { background: #F8FAFC; }
    tbody tr:last-child td { border-bottom: none; }
    tbody tr:hover td { background: var(--bg-subtle); }
    [data-theme="light"] tbody tr:hover td { background: #F8FAFC; }
    .mono { font-family: var(--font-mono); font-size: 12px; font-variant-numeric: tabular-nums; }
    .row-actions { display: inline-flex; align-items: center; gap: 6px; flex-wrap: nowrap; }

    /* 3D Chips & Waypoint Grids */
    .chip-grid {
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
    }
    .mode-cards {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }
    @media (max-width: 720px) { .mode-cards { grid-template-columns: 1fr; } }
    .mode-card-btn {
      appearance: none;
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border-hairline);
      background: var(--bg-subtle);
      color: var(--text-primary);
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 3px;
      font-family: inherit;
    }
    [data-theme="light"] .mode-card-btn {
      background: #FFFFFF;
      border-color: #B8C4D4;
      box-shadow: var(--shadow-xs);
    }
    .mode-card-btn:hover {
      border-color: var(--accent-primary);
      background: var(--surface-accent-tint);
    }
    .mode-card-title { font-size: 12.5px; font-weight: 700; }
    .mode-card-desc { font-size: 11.5px; color: var(--text-muted); }

    /* Safety E-Stop Interlock */
    .estop-panel {
      margin-top: 14px;
      padding: 14px 16px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--status-danger);
      background: var(--surface-danger-tint);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }

    /* Modals */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: var(--backdrop-modal);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
      z-index: 100;
    }
    .modal-box {
      width: min(620px, 96vw);
      background: var(--bg-surface);
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-md);
      overflow: hidden;
    }
    .modal-head {
      padding: 14px 18px;
      background: var(--bg-subtle);
      border-bottom: 1px solid var(--border-hairline);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }
    .modal-head h3 { font-size: 15px; font-weight: 700; }
    .modal-body { padding: 18px; display: flex; flex-direction: column; gap: 12px; }
    .modal-foot {
      padding: 12px 18px;
      border-top: 1px solid var(--border-hairline);
      display: flex;
      justify-content: flex-end;
      gap: 8px;
    }
  </style>
</head>
<body>
@php
    $activeRobotId = $robots->first()->robot_id ?? config('lumi.robot_id', 'lumi-01');
    $onlineCount = $robots->where('online', true)->count();
    $edgeBase = rtrim((string) ($edgeUrl ?? config('lumi.edge_url', 'http://127.0.0.1:8085')), '/');
    $langs = [
        'vi' => 'Tiếng Việt (VI)',
        'en' => 'English (EN)',
        'zh' => 'Tiếng Trung (ZH)',
        'ko' => 'Tiếng Hàn (KO)',
        'ja' => 'Tiếng Nhật (JA)',
    ];
    $expressions = [
        'NEUTRAL' => 'Bình thường', 'HAPPY' => 'Vui vẻ', 'EXCITED' => 'Hào hứng',
        'GREETING' => 'Vẫy tay', 'LISTENING' => 'Lắng nghe', 'THINKING' => 'Suy nghĩ',
        'SPEAKING' => 'Đang nói', 'SURPRISED' => 'Ngạc nhiên', 'CURIOUS' => 'Tò mò',
        'WINK' => 'Nháy mắt', 'LOVE' => 'Thân thiện', 'SHY' => 'Ngại ngùng',
        'SAD' => 'Đồng cảm', 'ANGRY' => 'Nghiêm nghị', 'SLEEPY' => 'Tiết kiệm',
        'ALERT' => 'Cảnh báo', 'PROUD' => 'Tự hào', 'DANCING' => 'Nhảy múa',
    ];
    $smartModes = [
        ['CONCIERGE_GREET', 'Lễ tân Thông minh', 'Tự xoay nhìn và vẫy chào khách tiến gần < 2.5m'],
        ['SMART_EXPLORE', 'Thám hiểm Tự hành', 'Khám phá sảnh, tránh vật cản bằng LiDAR 5 vùng'],
        ['GUIDED_TOUR', 'Hướng dẫn viên Toàn cảnh', 'Dẫn đoàn qua toàn bộ điểm mốc trên bản đồ 3D'],
        ['FOLLOW_PERSON', 'Bám theo & Hộ tống', 'Giữ khoảng cách lịch sự 1.25m bám theo khách'],
        ['SECURITY_PATROL', 'Tuần tra An ninh', 'Giám sát liên tục, phát hiện vật cản lạ chắn lối'],
        ['OBSTACLE_SHIELD', 'Khiên Tránh va chạm', 'Tốc độ êm, phanh sớm 0.90m cho khu đông người'],
        ['ECO_STANDBY', 'Tiết kiệm Pin', 'Nghỉ tĩnh lim dim, thức dậy ngay khi có giọng nói'],
        ['SHOWCASE_DEMO', 'Trình diễn Biểu cảm', 'Biểu diễn tuần tự bộ biểu cảm 3D cho hội đồng'],
    ];
    $waypoints = [
        ['Phòng Đào tạo A2-102', -2.0, 2.0],
        ['Thư viện trung tâm B2', 1.5, 1.2],
        ['Hội trường A (Sảnh 1)', 0.0, 0.0],
        ['Phòng CTSV A2-208', -1.5, -1.8],
        ['Nhà ăn Canteen C1', 2.5, -2.0],
        ['Khuê Văn Các (Văn Miếu)', -3.4, 0.8],
        ['Chùa Một Cột & Hồ Sen', -2.4, 3.2],
        ['Hồ Gươm & Tháp Rùa', 2.6, 2.4],
    ];
    $initTelChrono = $latestTelemetry->reverse()->values();
    $initTurnChrono = $recentTurns->reverse()->values();
    $initSparkPayload = [
        'cpu' => $initTelChrono->pluck('cpu_pct')->filter(fn ($v) => $v !== null)->map(fn ($v) => round((float) $v, 1))->values()->all(),
        'ram' => $initTelChrono->pluck('ram_pct')->filter(fn ($v) => $v !== null)->map(fn ($v) => round((float) $v, 1))->values()->all(),
        'temp' => $initTelChrono->pluck('cpu_temp_c')->filter(fn ($v) => $v !== null)->map(fn ($v) => round((float) $v, 1))->values()->all(),
        'latency' => $initTurnChrono->map(fn ($t) => is_array($t->latency_ms) && isset($t->latency_ms['total']) ? round((float) $t->latency_ms['total']) : null)->filter(fn ($v) => $v !== null)->values()->all(),
    ];
@endphp

<div class="admin-layout">
  <!-- LEFT SIDEBAR NAVIGATION -->
  <aside class="sidebar" aria-label="Điều hướng quản trị Robot LUMI">
    <div class="brand-block">
      <div class="brand-row">
        <div class="brand-name">LUMI / HPC</div>
        <span class="brand-ver">v{{ $appVersion ?? '10.0.0' }}</span>
      </div>
      <p>Trung tâm Quản trị Đội Robot &amp; Tri thức</p>
    </div>

    <nav class="nav-list" aria-label="Danh mục quản trị">
      <button type="button" class="nav-btn is-active" data-section="overview">
        <svg class="ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>
        <span>Tổng quan &amp; Đội Robot</span>
        <span class="nav-badge" id="navOnlineBadge">{{ $onlineCount }}/{{ max($robots->count(), 1) }}</span>
      </button>
      <button type="button" class="nav-btn" data-section="knowledge">
        <svg class="ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v18H6.5A2.5 2.5 0 0 1 4 18.5v-13Z"/><path d="M8 7h8M8 11h8M8 15h5"/></svg>
        <span>Kho tri thức HPC</span>
        <span class="nav-badge" id="navKbBadge">{{ $totalKb }}</span>
      </button>
      <button type="button" class="nav-btn" data-section="training">
        <svg class="ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="22 12 18 12 15 20 9 4 6 12 2 12"/></svg>
        <span>Huấn luyện &amp; Outbox</span>
        <span class="nav-badge" id="navSyncBadge">{{ $outboxSyncCount ?? 0 }}</span>
      </button>
      <button type="button" class="nav-btn" data-section="providers">
        <svg class="ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg>
        <span>Nhà cung cấp AI &amp; Vault</span>
      </button>
      <button type="button" class="nav-btn" data-section="control">
        <svg class="ico" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="7" width="16" height="12" rx="3"/><path d="M12 3v4"/><circle cx="9" cy="13" r="1.2"/><circle cx="15" cy="13" r="1.2"/></svg>
        <span>Điều khiển 3D &amp; E-Stop</span>
      </button>
    </nav>

    <div class="sidebar-foot">
      <button type="button" id="themeToggleBtn" class="btn">
        <svg class="ico" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
        <span id="themeToggleText">Chuyển nền Tối</span>
      </button>
      <a class="btn" href="{{ $edgeBase }}/dialogue_1on1.html" target="_blank" rel="noopener">Mở Voice OS 1:1 (:8085)</a>
      <a class="btn" href="{{ $edgeBase }}/dialogue_1on1.html?view=robotics" target="_blank" rel="noopener">Mở Trung tâm 3D (:8085)</a>
      <a class="btn" href="{{ $edgeBase }}/kiosk.html" target="_blank" rel="noopener">Mở Trạm Kiosk LCD</a>
    </div>
  </aside>

  <!-- MAIN WORKSPACE -->
  <div class="main-col">
    <header class="topbar">
      <div class="topbar-left">
        <h1 class="topbar-title" id="activeSectionHeading">Tổng quan vận hành &amp; Đội Robot</h1>
        <span class="topbar-sync-note" id="lastSyncClock">Đồng bộ: vừa xong</span>
      </div>
      <div class="topbar-right">
        <span id="mqttStatusTag" class="status-tag {{ $brokerOnline ? 'safe' : 'danger' }}">
          <span class="dot {{ $brokerOnline ? 'safe' : 'danger' }}"></span>
          MQTT {{ $brokerOnline ? 'ONLINE' : 'OFFLINE' }} ({{ $mqttHost }}:{{ $mqttPort }})
        </span>
        <select id="autoRefreshSelect" class="select-compact" aria-label="Chu kỳ làm mới dữ liệu AJAX">
          <option value="0">Tự làm mới: Tắt</option>
          <option value="5">Làm mới AJAX: 5s</option>
          <option value="15">Làm mới AJAX: 15s</option>
        </select>
        <button type="button" id="manualRefreshBtn" class="btn btn-sm">
          <svg class="ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><polyline points="21 3 21 8 16 8"/></svg>
          <span>Làm mới</span>
        </button>
      </div>
    </header>

    <main class="content-area">
      @if (session('success') || session('warn') || session('error') || $errors->any())
        <div class="alerts" role="status">
          @if (session('success'))
            <div class="alert success">THÀNH CÔNG: {{ session('success') }}</div>
          @endif
          @if (session('warn'))
            <div class="alert warn">CẢNH BÁO: {{ session('warn') }}</div>
          @endif
          @if (session('error'))
            <div class="alert error">LỖI: {{ session('error') }}</div>
          @endif
          @foreach ($errors->all() as $err)
            <div class="alert error">LỖI XÁC THỰC: {{ $err }}</div>
          @endforeach
        </div>
      @endif

      <!-- SECTION 1: OVERVIEW & FLEET HEALTH -->
      <section data-panel="overview">
        <div class="kpi-grid" style="margin-bottom:16px;">
          <article class="card">
            <div class="kpi-label">Robot trực tuyến</div>
            <div class="kpi-val" id="kpiOnlineVal">{{ $onlineCount }} / {{ max($robots->count(), 1) }}</div>
            <div class="kpi-sub">Thiết bị chính: <span class="mono" id="activeRobotLabel">{{ $activeRobotId }}</span></div>
          </article>
          <article class="card">
            <div class="kpi-label">Tổng lượt hội thoại</div>
            <div class="kpi-val" id="kpiTurnsVal">{{ number_format($totalTurns) }}</div>
            <div class="kpi-sub">Đồng bộ Outbox: <span class="mono" id="kpiOutboxVal">{{ number_format($outboxSyncCount ?? 0) }}</span> bản ghi</div>
          </article>
          <article class="card">
            <div class="kpi-label">Kho tri thức HPC</div>
            <div class="kpi-val" id="kpiKbVal">{{ number_format($totalKb) }} / {{ number_format($totalKbAll ?? $totalKb) }}</div>
            <div class="kpi-sub">Mục đang kích hoạt (MySQL + CSV)</div>
          </article>
          <article class="card">
            <div class="kpi-label">Độ trễ phản hồi (P50 / P95)</div>
            <div class="kpi-val" id="kpiLatencyVal">
              {{ $medianLatencyMs !== null ? $medianLatencyMs . ' ms' : 'N/A' }}
            </div>
            <div class="kpi-sub" id="kpiLatencySub">
              P95: <span class="mono">{{ ($p95LatencyMs ?? null) !== null ? $p95LatencyMs . ' ms' : 'N/A' }}</span> (Mục tiêu AC-04 &lt; 5,000 ms)
            </div>
          </article>
        </div>

        <!-- Live Fleet Cards -->
        <div class="card" style="margin-bottom:16px;">
          <div class="section-head">
            <h2>
              <svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="7" width="16" height="12" rx="3"/><path d="M12 3v4"/><circle cx="9" cy="13" r="1.2"/><circle cx="15" cy="13" r="1.2"/></svg>
              Trạng thái Đội Robot (Fleet Health)
            </h2>
            <span class="status-tag" id="fleetCountTag">{{ max($robots->count(), 1) }} thiết bị</span>
          </div>
          <div class="fleet-grid" id="fleetGrid">
            @forelse ($robots as $r)
              <div class="fleet-card">
                <div class="fleet-card-top">
                  <span class="fleet-id">{{ $r->robot_id }}</span>
                  <span class="status-tag {{ $r->online ? 'safe' : 'warn' }}">
                    <span class="dot {{ $r->online ? 'safe' : 'warn' }}"></span>
                    {{ $r->online ? 'ONLINE' : 'OFFLINE' }}
                  </span>
                </div>
                <div style="font-weight:600;font-size:13px;">{{ $r->name ?: 'Robot LUMI Autonomous' }}</div>
                <div class="fleet-meta">Vị trí: {{ $r->location ?: 'Sảnh chính HPC' }}</div>
                <div class="fleet-meta">Trạng thái FSM: <span class="mono">{{ $r->last_state ?? 'IDLE' }}</span></div>
                <div class="fleet-meta">Tín hiệu cuối: <span class="mono">{{ $r->last_seen_at ? $r->last_seen_at->format('H:i:s d/m/Y') : '--' }}</span></div>
                <div style="margin-top:4px;">
                  <button type="button" class="btn btn-sm jump-control-btn" data-robot-id="{{ $r->robot_id }}">Điều khiển Robot này</button>
                </div>
              </div>
            @empty
              <div class="fleet-card">
                <div class="fleet-card-top">
                  <span class="fleet-id">{{ $activeRobotId }}</span>
                  <span class="status-tag warn"><span class="dot warn"></span>CHỜ TÍN HIỆU</span>
                </div>
                <div style="font-weight:600;font-size:13px;">Robot LUMI Mặc định</div>
                <div class="fleet-meta">Chưa nhận gói heartbeat MQTT từ worker <code>php artisan mqtt:listen</code>.</div>
              </div>
            @endforelse
          </div>
        </div>

        <!-- Live Hardware & Latency SVG Sparklines -->
        <div class="card" style="margin-bottom:16px;">
          <div class="section-head">
            <h2>
              <svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="22 12 18 12 15 20 9 4 6 12 2 12"/></svg>
              Biểu đồ Xu hướng Phần cứng &amp; Độ trễ (Pure SVG)
            </h2>
            <span class="status-tag">24 mẫu gần nhất</span>
          </div>
          <div class="spark-grid">
            <div class="spark-box">
              <div class="spark-head"><span>Tải CPU (%)</span><span class="spark-val" id="sparkCpuVal">--%</span></div>
              <div class="spark-canvas" id="sparkCpuWrap"></div>
            </div>
            <div class="spark-box">
              <div class="spark-head"><span>Bộ nhớ RAM (%)</span><span class="spark-val" id="sparkRamVal">--%</span></div>
              <div class="spark-canvas" id="sparkRamWrap"></div>
            </div>
            <div class="spark-box">
              <div class="spark-head"><span>Nhiệt độ CPU (C)</span><span class="spark-val" id="sparkTempVal">-- C</span></div>
              <div class="spark-canvas" id="sparkTempWrap"></div>
            </div>
            <div class="spark-box">
              <div class="spark-head"><span>Độ trễ AI (ms)</span><span class="spark-val" id="sparkLatVal">-- ms</span></div>
              <div class="spark-canvas" id="sparkLatWrap"></div>
            </div>
          </div>
        </div>

        <!-- Searchable Recent Turns -->
        <div class="card" style="margin-bottom:16px;">
          <div class="section-head">
            <h2>Nhật ký hội thoại gần nhất</h2>
            <div class="head-actions">
              <input type="search" id="turnSearchInput" placeholder="Tìm nội dung, UID, intent..." style="width:220px;">
              <select id="turnModeFilter" class="select-compact" aria-label="Lọc theo chế độ">
                <option value="">Tất cả chế độ</option>
                <option value="qa">Hỏi đáp (QA)</option>
                <option value="translate">Dịch thuật</option>
                <option value="practice">Luyện nói</option>
                <option value="pronounce">Phát âm</option>
                <option value="roleplay">Nhập vai</option>
              </select>
              <span class="status-tag" id="turnsCountTag">{{ $recentTurns->count() }} lượt</span>
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr><th>Turn UID</th><th>Chế độ</th><th>Đầu vào người dùng</th><th>Phản hồi Robot LUMI</th><th>Độ trễ</th></tr>
              </thead>
              <tbody id="turnsTableBody">
                @forelse ($recentTurns->take(20) as $t)
                  <tr>
                    <td class="mono">{{ $t->turn_uid }}</td>
                    <td><span class="status-tag">{{ $t->mode }}</span></td>
                    <td>{{ $t->text_in }} <span class="mono">[{{ $t->lang_in }}]</span></td>
                    <td>{{ $t->text_out }} <span class="mono">[{{ $t->lang_out }}]</span></td>
                    <td class="mono">{{ is_array($t->latency_ms) && isset($t->latency_ms['total']) ? $t->latency_ms['total'] . ' ms' : '--' }}</td>
                  </tr>
                @empty
                  <tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:18px;">Chưa có lượt hội thoại nào.</td></tr>
                @endforelse
              </tbody>
            </table>
          </div>
        </div>

        <!-- Hardware Telemetry + Safety Events -->
        <div class="form-grid">
          <div class="card">
            <div class="section-head">
              <h2>Sức khỏe phần cứng (Telemetry)</h2>
              <span class="status-tag" id="telCountTag">{{ $latestTelemetry->count() }} mẫu</span>
            </div>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Robot</th><th>Nhiệt độ</th><th>CPU / RAM</th><th>Wi-Fi</th><th>Uptime</th></tr></thead>
                <tbody id="telemetryTableBody">
                  @forelse ($latestTelemetry->take(10) as $tel)
                    <tr>
                      <td class="mono">{{ $tel->robot_id }}</td>
                      <td class="mono">{{ $tel->cpu_temp_c !== null ? $tel->cpu_temp_c . ' C' : '--' }}</td>
                      <td class="mono">{{ $tel->cpu_pct ?? '--' }}% / {{ $tel->ram_pct ?? '--' }}%</td>
                      <td class="mono">{{ $tel->wifi_dbm !== null ? $tel->wifi_dbm . ' dBm' : '--' }}</td>
                      <td class="mono">{{ $tel->uptime_s !== null ? $tel->uptime_s . 's' : '--' }}</td>
                    </tr>
                  @empty
                    <tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:14px;">Chưa nhận gói telemetry MQTT.</td></tr>
                  @endforelse
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="section-head">
              <h2>Sự kiện an toàn &amp; hệ thống</h2>
              <span class="status-tag" id="eventsCountTag">{{ $latestEvents->count() }} sự kiện</span>
            </div>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Mức</th><th>Mã</th><th>Chi tiết</th><th>Thời điểm</th></tr></thead>
                <tbody id="eventsTableBody">
                  @forelse ($latestEvents->take(12) as $ev)
                    @php
                      $lvl = strtolower((string) $ev->level);
                      $cls = in_array($lvl, ['error', 'crit', 'fatal']) ? 'danger' : ($lvl === 'warn' ? 'warn' : 'safe');
                    @endphp
                    <tr>
                      <td><span class="status-tag {{ $cls }}">{{ strtoupper((string) $ev->level) }}</span></td>
                      <td class="mono">{{ $ev->code ?? '--' }}</td>
                      <td>{{ $ev->detail }}</td>
                      <td class="mono">{{ $ev->created_at ? $ev->created_at->format('H:i:s d/m') : '--' }}</td>
                    </tr>
                  @empty
                    <tr><td colspan="4" style="text-align:center;color:var(--text-muted);padding:14px;">Chưa có sự kiện an toàn nào.</td></tr>
                  @endforelse
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      <!-- SECTION 2: KNOWLEDGE BASE FULL CRUD -->
      <section data-panel="knowledge" hidden>
        <div class="card" style="margin-bottom:16px;">
          <div class="section-head">
            <h2>Thêm tri thức khuôn viên HPC</h2>
            <div class="head-actions">
              <span class="status-tag">MySQL Fulltext + CSV Sync</span>
              <a href="{{ route('knowledge.export.csv') }}" class="btn btn-sm">Xuất CSV (kb_seed.csv)</a>
            </div>
          </div>
          <form method="POST" action="{{ route('knowledge.store') }}">
            @csrf
            <div class="form-grid" style="margin-bottom:12px;">
              <div class="field">
                <label for="kbNewCategory">Danh mục (Category)</label>
                <input id="kbNewCategory" type="text" name="category" required maxlength="50" placeholder="thu_vien, dao_tao, hoc_phi, ktx...">
              </div>
              <div class="field">
                <label for="kbNewLang">Ngôn ngữ</label>
                <select id="kbNewLang" name="lang">
                  @foreach ($langs as $code => $label)
                    <option value="{{ $code }}">{{ $label }}</option>
                  @endforeach
                </select>
              </div>
            </div>
            <div class="field" style="margin-bottom:12px;">
              <label for="kbNewTitle">Tiêu đề</label>
              <input id="kbNewTitle" type="text" name="title" required maxlength="200" placeholder="Phòng Đào tạo A2-102 - Giờ tiếp sinh viên">
            </div>
            <div class="field" style="margin-bottom:12px;">
              <label for="kbNewContent">Nội dung trả lời chuẩn</label>
              <textarea id="kbNewContent" name="content" required maxlength="4000" placeholder="Nhập thông tin chính xác đã kiểm chứng..."></textarea>
            </div>
            <div class="form-row" style="margin-bottom:0;">
              <div class="field">
                <label for="kbNewKeywords">Từ khóa tìm kiếm (phân tách bằng dấu phẩy)</label>
                <input id="kbNewKeywords" type="text" name="keywords" maxlength="500" placeholder="đào tạo, a2-102, bảng điểm, lịch học">
              </div>
              <button type="submit" class="btn btn-primary">Lưu tri thức mới</button>
            </div>
          </form>
        </div>

        <div class="card">
          <div class="section-head">
            <h2>Danh sách tri thức hiện hành ({{ $knowledgeItems->count() }} mục)</h2>
            <div class="head-actions">
              <input type="search" id="kbFilterInput" placeholder="Tìm tiêu đề, từ khóa, nội dung..." style="width:240px;">
              <select id="kbLangFilter" class="select-compact" aria-label="Lọc theo ngôn ngữ">
                <option value="">Tất cả ngôn ngữ</option>
                @foreach ($langs as $code => $label)
                  <option value="{{ $code }}">{{ strtoupper($code) }}</option>
                @endforeach
              </select>
              <select id="kbStateFilter" class="select-compact" aria-label="Lọc theo trạng thái">
                <option value="">Tất cả trạng thái</option>
                <option value="active">Đang bật</option>
                <option value="paused">Tạm ẩn</option>
              </select>
            </div>
          </div>
          <div class="table-wrap">
            <table id="kbTable">
              <thead>
                <tr><th>ID</th><th>Danh mục</th><th>Ngôn ngữ</th><th>Trạng thái</th><th>Tiêu đề &amp; Nội dung</th><th>Thao tác</th></tr>
              </thead>
              <tbody>
                @forelse ($knowledgeItems as $kb)
                  <tr data-kb-lang="{{ $kb->lang }}" data-kb-state="{{ $kb->is_active ? 'active' : 'paused' }}">
                    <td class="mono">#{{ $kb->id }}</td>
                    <td><span class="status-tag">{{ $kb->category }}</span></td>
                    <td class="mono">{{ strtoupper($kb->lang) }}</td>
                    <td>
                      <span class="status-tag {{ $kb->is_active ? 'safe' : 'warn' }}">
                        {{ $kb->is_active ? 'ĐANG BẬT' : 'TẠM ẨN' }}
                      </span>
                    </td>
                    <td>
                      <div style="font-weight:600;margin-bottom:2px;">{{ $kb->title }}</div>
                      <div style="color:var(--text-secondary);font-size:12.5px;">{{ $kb->content }}</div>
                      @if ($kb->keywords)
                        <div class="mono" style="color:var(--text-muted);font-size:11px;margin-top:3px;">Từ khóa: {{ $kb->keywords }}</div>
                      @endif
                    </td>
                    <td>
                      <div class="row-actions">
                        <button
                          type="button"
                          class="btn btn-sm kb-edit-btn"
                          data-id="{{ $kb->id }}"
                          data-update-url="{{ route('knowledge.update', ['id' => $kb->id]) }}"
                          data-category="{{ $kb->category }}"
                          data-lang="{{ $kb->lang }}"
                          data-title="{{ $kb->title }}"
                          data-content="{{ $kb->content }}"
                          data-keywords="{{ $kb->keywords ?? '' }}"
                          data-active="{{ $kb->is_active ? '1' : '0' }}"
                        >Sửa</button>
                        <form method="POST" action="{{ route('knowledge.toggle', ['id' => $kb->id]) }}">
                          @csrf
                          <button type="submit" class="btn btn-sm">{{ $kb->is_active ? 'Ẩn' : 'Bật' }}</button>
                        </form>
                        <button
                          type="button"
                          class="btn btn-sm btn-danger-outline kb-delete-btn"
                          data-delete-url="{{ route('knowledge.destroy', ['id' => $kb->id]) }}"
                          data-title="{{ $kb->title }}"
                        >Xóa</button>
                      </div>
                    </td>
                  </tr>
                @empty
                  <tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:18px;">Kho tri thức đang trống. Hãy thêm mục mới ở biểu mẫu phía trên.</td></tr>
                @endforelse
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- SECTION 3: EDGE TRAINING & OUTBOX SYNC -->
      <section data-panel="training" hidden>
        <div class="card" style="margin-bottom:16px;">
          <div class="section-head">
            <h2>Vòng lặp Huấn luyện nhiều đợt &amp; Trạm Biên (:8085)</h2>
            <div class="head-actions">
              <span id="edgeConnBadge" class="status-tag warn"><span class="dot warn"></span>Đang kiểm tra trạm biên...</span>
              <button type="button" id="probeEdgeBtn" class="btn btn-sm">Kiểm tra lại Trạm biên</button>
              <a class="btn btn-primary btn-sm" href="{{ $edgeBase }}/dialogue_1on1.html?modal=training" target="_blank" rel="noopener">Mở Hàng đợi Huấn luyện (:8085)</a>
            </div>
          </div>
          <div class="kpi-grid" style="margin-bottom:14px;">
            <div class="spark-box">
              <div class="kpi-label">Địa chỉ Trạm Biên</div>
              <div class="mono" style="font-weight:700;margin-top:4px;" id="edgeUrlVal">{{ $edgeBase }}</div>
            </div>
            <div class="spark-box">
              <div class="kpi-label">Năng lực Trạm Biên</div>
              <div class="mono" style="font-weight:700;margin-top:4px;" id="edgeCapsVal">-- / 9</div>
            </div>
            <div class="spark-box">
              <div class="kpi-label">Tải phần cứng Biên</div>
              <div class="mono" style="font-weight:700;margin-top:4px;" id="edgeHwVal">CPU --% / RAM --%</div>
            </div>
            <div class="spark-box">
              <div class="kpi-label">Bản ghi Outbox đã nhận</div>
              <div class="mono" style="font-weight:700;margin-top:4px;" id="edgeOutboxVal">{{ number_format($outboxSyncCount ?? 0) }}</div>
            </div>
          </div>
          <p style="color:var(--text-secondary);font-size:13px;">
            Mọi lượt trả lời có tín hiệu lỗi (Fallback, độ trễ cao, lặp câu, hoặc người dùng báo chưa chuẩn) được ẩn danh PII, lưu tại <code>AutoReviewQueue</code> (SQLite WAL) và đồng bộ lũy đẳng về Laravel qua <code>POST /api/v1/sync</code> bằng khóa <code>idempotency_key</code>.
          </p>
        </div>

        <div class="card">
          <div class="section-head">
            <h2>Nhật ký Đồng bộ Outbox gần đây (POST /api/v1/sync)</h2>
            <span class="status-tag">Idempotent Sync</span>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Robot</th><th>Mức</th><th>Chi tiết đồng bộ</th><th>Thời điểm</th></tr></thead>
              <tbody id="outboxEventsBody">
                <tr><td colspan="4" style="text-align:center;color:var(--text-muted);padding:16px;">Đang tải nhật ký đồng bộ Outbox...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- SECTION 4: AI PROVIDERS & TOKEN VAULT -->
      <section data-panel="providers" hidden>
        <div class="card">
          <div class="section-head">
            <h2>Nhà cung cấp AI, Thành phần Trạm Biên &amp; API Vault</h2>
            <div class="head-actions">
              <span class="status-tag safe"><span class="dot safe"></span>Zero Secret Leak Policy</span>
              <a class="btn btn-primary btn-sm" href="{{ $edgeBase }}/dialogue_1on1.html?modal=providers" target="_blank" rel="noopener">Quản lý API Token (:8085)</a>
            </div>
          </div>
          <p style="color:var(--text-secondary);margin-bottom:14px;font-size:13px;">
            Khóa API của các nhà cung cấp (Gemini, Groq, OpenAI, Ollama, Google Speech, Vbee, FPT) và thứ tự dự phòng <code>LLM_FAILOVER_ORDER</code> được lưu nguyên tử trong <code>.env</code> tại trạm biên và KHÔNG BAO GIỜ trả về giá trị thô qua HTTP. Bảng dưới đây phản ánh trạng thái sẵn sàng thực tế từ trạm biên.
          </p>
          <div style="margin-bottom:14px;">
            <span class="status-tag" id="edgeActiveModelTag">Mô hình AI đang hoạt động: Đang thăm dò...</span>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Thành phần hệ thống</th><th>Trạng thái</th><th>Chi tiết vận hành (đã ẩn khóa bí mật)</th></tr></thead>
              <tbody id="edgeCapabilitiesBody">
                <tr><td colspan="3" style="text-align:center;color:var(--text-muted);padding:16px;">Đang thăm dò trạng thái nhà cung cấp từ Trạm Biên...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <!-- SECTION 5: ROBOT 3D CONTROL, MQTT & E-STOP -->
      <section data-panel="control" hidden>
        <div class="card" style="margin-bottom:16px;">
          <div class="section-head">
            <h2>Điều khiển Hội thoại &amp; Phát loa từ xa qua MQTT</h2>
            <div class="head-actions">
              <label for="robotSelector" style="margin:0;">Robot đích:</label>
              <select id="robotSelector" class="select-compact" style="min-width:190px;">
                @forelse ($robots as $r)
                  <option value="{{ $r->robot_id }}">{{ $r->robot_id }} ({{ $r->online ? 'ONLINE' : 'OFFLINE' }} - {{ $r->last_state ?? 'IDLE' }})</option>
                @empty
                  <option value="{{ $activeRobotId }}">{{ $activeRobotId }} (Mặc định)</option>
                @endforelse
              </select>
            </div>
          </div>

          <form id="modeForm" method="POST" action="{{ route('robot.cmd.mode', ['robotId' => $activeRobotId]) }}" data-action-template="/cmd/__ROBOT__/mode">
            @csrf
            <div class="form-row">
              <div class="field">
                <label for="cmdModeSelect">Chế độ hội thoại</label>
                <select id="cmdModeSelect" name="mode">
                  <option value="qa">Hỏi đáp khuôn viên (QA)</option>
                  <option value="translate">Phiên dịch song ngữ (Translate)</option>
                  <option value="practice">Luyện nói ngoại ngữ (Practice)</option>
                  <option value="pronounce">Luyện phát âm IPA (Pronounce)</option>
                  <option value="roleplay">Nhập vai giao tiếp (Roleplay)</option>
                </select>
              </div>
              <div class="field" style="max-width:170px;">
                <label for="cmdSrcLang">Ngôn ngữ nguồn</label>
                <select id="cmdSrcLang" name="src">
                  @foreach ($langs as $code => $label)
                    <option value="{{ $code }}" {{ $code === 'vi' ? 'selected' : '' }}>{{ $label }}</option>
                  @endforeach
                </select>
              </div>
              <div class="field" style="max-width:170px;">
                <label for="cmdDstLang">Ngôn ngữ đích</label>
                <select id="cmdDstLang" name="dst">
                  @foreach ($langs as $code => $label)
                    <option value="{{ $code }}" {{ $code === 'en' ? 'selected' : '' }}>{{ $label }}</option>
                  @endforeach
                </select>
              </div>
              <button type="submit" class="btn btn-primary">Áp dụng chế độ</button>
            </div>
          </form>

          <form id="sayForm" method="POST" action="{{ route('robot.cmd.say', ['robotId' => $activeRobotId]) }}" data-action-template="/cmd/__ROBOT__/say">
            @csrf
            <div class="form-row" style="margin-bottom:0;">
              <div class="field" style="flex:2;">
                <label for="cmdSayText">Phát câu thoại tức thời ra loa robot</label>
                <input id="cmdSayText" type="text" name="text" required maxlength="500" placeholder="Chào mừng quý thầy cô và sinh viên đến với trường HPC...">
              </div>
              <div class="field" style="max-width:170px;">
                <label for="cmdSayLang">Ngôn ngữ đọc</label>
                <select id="cmdSayLang" name="lang">
                  @foreach ($langs as $code => $label)
                    <option value="{{ $code }}">{{ $label }}</option>
                  @endforeach
                </select>
              </div>
              <button type="submit" class="btn">Phát loa ngay</button>
            </div>
          </form>

          <div class="estop-panel">
            <div>
              <div style="font-size:14px;font-weight:700;color:var(--status-danger);">Khóa an toàn khẩn cấp (Hardware E-Stop Interlock)</div>
              <div style="font-size:12.5px;color:var(--text-secondary);">Ngắt tức thì âm thanh, xử lý AI và động cơ di chuyển của robot đích qua MQTT QoS 1.</div>
            </div>
            <div class="head-actions">
              <form id="estopForm" method="POST" action="{{ route('robot.cmd.estop', ['robotId' => $activeRobotId]) }}" data-action-template="/cmd/__ROBOT__/estop">
                @csrf
                <button type="button" id="openEstopConfirmBtn" class="btn btn-danger">KÍCH HOẠT E-STOP</button>
              </form>
              <form id="releaseEstopForm" method="POST" action="{{ route('robot.cmd.estop.release', ['robotId' => $activeRobotId]) }}" data-action-template="/cmd/__ROBOT__/estop/release">
                @csrf
                <button type="submit" class="btn">Mở khóa an toàn</button>
              </form>
            </div>
          </div>
        </div>

        <!-- 3D Expressions & Smart Modes via MQTT -->
        <div class="form-grid" style="margin-bottom:16px;">
          <div class="card">
            <div class="section-head">
              <h2>18 Biểu cảm Khuôn mặt 3D (MQTT)</h2>
              <span class="status-tag">lumi/+/cmd/expression</span>
            </div>
            <form id="expressionForm" method="POST" action="{{ route('robot.cmd.expression', ['robotId' => $activeRobotId]) }}" data-action-template="/cmd/__ROBOT__/expression">
              @csrf
              <input type="hidden" name="expression" id="exprInputVal" value="GREETING">
              <input type="hidden" name="duration_s" value="8">
              <div class="chip-grid">
                @foreach ($expressions as $code => $viLabel)
                  <button type="button" class="btn btn-sm expr-trigger-btn" data-expr="{{ $code }}">{{ $viLabel }}</button>
                @endforeach
              </div>
            </form>
          </div>

          <div class="card">
            <div class="section-head">
              <h2>8 Chế độ Tự chủ Thông minh (MQTT)</h2>
              <span class="status-tag">lumi/+/cmd/smart_mode</span>
            </div>
            <form id="smartModeForm" method="POST" action="{{ route('robot.cmd.smart_mode', ['robotId' => $activeRobotId]) }}" data-action-template="/cmd/__ROBOT__/smart-mode">
              @csrf
              <input type="hidden" name="smart_mode" id="smartModeInputVal" value="CONCIERGE_GREET">
              <div class="mode-cards">
                @foreach ($smartModes as $sm)
                  <button type="button" class="mode-card-btn smart-mode-trigger-btn" data-smart-mode="{{ $sm[0] }}">
                    <span class="mode-card-title">{{ $sm[1] }}</span>
                    <span class="mode-card-desc">{{ $sm[2] }}</span>
                  </button>
                @endforeach
              </div>
            </form>
          </div>
        </div>

        <!-- Waypoint Navigation Dispatcher -->
        <div class="card">
          <div class="section-head">
            <h2>Dẫn đường Điểm mốc Khuôn viên HPC &amp; Di sản Việt Nam</h2>
            <span class="status-tag">lumi/+/cmd/nav_goal</span>
          </div>
          <div class="chip-grid" style="margin-bottom:14px;">
            @foreach ($waypoints as $wp)
              <button
                type="button"
                class="btn btn-sm wp-preset-btn"
                data-name="{{ $wp[0] }}"
                data-x="{{ $wp[1] }}"
                data-y="{{ $wp[2] }}"
              >{{ $wp[0] }} ({{ $wp[1] }}, {{ $wp[2] }})</button>
            @endforeach
          </div>
          <form id="navGoalForm" method="POST" action="{{ route('robot.cmd.nav_goal', ['robotId' => $activeRobotId]) }}" data-action-template="/cmd/__ROBOT__/nav-goal">
            @csrf
            <div class="form-row" style="margin-bottom:0;">
              <div class="field" style="flex:2;">
                <label for="navNameInput">Tên điểm đến</label>
                <input id="navNameInput" type="text" name="name" required maxlength="120" placeholder="Phòng Đào tạo A2-102">
              </div>
              <div class="field" style="max-width:130px;">
                <label for="navXInput">Tọa độ X (m)</label>
                <input id="navXInput" type="number" step="0.1" name="x" required value="0.0">
              </div>
              <div class="field" style="max-width:130px;">
                <label for="navYInput">Tọa độ Y (m)</label>
                <input id="navYInput" type="number" step="0.1" name="y" required value="0.0">
              </div>
              <button type="submit" class="btn btn-primary">Gửi lộ trình dẫn đường</button>
            </div>
          </form>
        </div>
      </section>
    </main>
  </div>
</div>

<!-- EDIT KNOWLEDGE ITEM MODAL -->
<div id="kbEditModal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="kbEditModalTitle" hidden>
  <div class="modal-box">
    <div class="modal-head">
      <h3 id="kbEditModalTitle">Chỉnh sửa mục tri thức HPC</h3>
      <button type="button" class="btn btn-sm" id="closeKbEditModalBtn">Đóng</button>
    </div>
    <form id="kbEditForm" method="POST" action="#">
      @csrf
      @method('PUT')
      <div class="modal-body">
        <div class="form-grid">
          <div class="field">
            <label for="editKbCategory">Danh mục</label>
            <input id="editKbCategory" type="text" name="category" required maxlength="50">
          </div>
          <div class="field">
            <label for="editKbLang">Ngôn ngữ</label>
            <select id="editKbLang" name="lang">
              @foreach ($langs as $code => $label)
                <option value="{{ $code }}">{{ $label }}</option>
              @endforeach
            </select>
          </div>
        </div>
        <div class="field">
          <label for="editKbTitle">Tiêu đề</label>
          <input id="editKbTitle" type="text" name="title" required maxlength="200">
        </div>
        <div class="field">
          <label for="editKbContent">Nội dung</label>
          <textarea id="editKbContent" name="content" required maxlength="4000"></textarea>
        </div>
        <div class="field">
          <label for="editKbKeywords">Từ khóa tìm kiếm</label>
          <input id="editKbKeywords" type="text" name="keywords" maxlength="500">
        </div>
        <label style="display:inline-flex;align-items:center;gap:8px;cursor:pointer;">
          <input type="hidden" name="is_active" value="0">
          <input type="checkbox" id="editKbActive" name="is_active" value="1" style="width:auto;">
          <span>Kích hoạt mục tri thức này cho Robot tra cứu</span>
        </label>
      </div>
      <div class="modal-foot">
        <button type="button" class="btn" id="cancelKbEditBtn">Hủy</button>
        <button type="submit" class="btn btn-primary">Lưu thay đổi</button>
      </div>
    </form>
  </div>
</div>

<!-- CONFIRMATION MODAL (SAFE DELETE & E-STOP INTERLOCK) -->
<div id="confirmModal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="confirmModalTitle" hidden>
  <div class="modal-box" style="width:min(460px, 94vw);">
    <div class="modal-head">
      <h3 id="confirmModalTitle">Xác nhận thao tác</h3>
      <button type="button" class="btn btn-sm" id="closeConfirmModalBtn">Đóng</button>
    </div>
    <div class="modal-body">
      <p id="confirmModalMessage" style="font-size:13.5px;color:var(--text-secondary);"></p>
    </div>
    <div class="modal-foot">
      <button type="button" class="btn" id="cancelConfirmBtn">Hủy bỏ</button>
      <button type="button" class="btn btn-danger" id="proceedConfirmBtn">Xác nhận</button>
    </div>
  </div>
</div>
<form id="kbDeleteHiddenForm" method="POST" action="#" hidden>
  @csrf
  @method('DELETE')
</form>

<script>
(function () {
  'use strict';

  const INIT_SPARKS = @json($initSparkPayload);
  const SNAPSHOT_URL = @json(route('dashboard.snapshot'));
  const EDGE_STATUS_URL = @json(route('dashboard.edge_status'));

  function escHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  /* =========================================================================
     PURE INLINE SVG SPARKLINE ENGINE (ZERO CANVAS / ZERO CDN)
     ========================================================================= */
  function renderSparklineSvg(values, opts) {
    const cfg = opts || {};
    const w = 180;
    const h = 40;
    const padX = 2;
    const padY = 4;
    const color = cfg.color || 'var(--accent-primary)';
    const nums = (Array.isArray(values) ? values : []).map(Number).filter(Number.isFinite);

    if (nums.length < 2) {
      const midY = (h / 2).toFixed(1);
      return '<svg viewBox="0 0 ' + w + ' ' + h + '" width="100%" height="' + h + '" aria-hidden="true">' +
        '<line x1="' + padX + '" y1="' + midY + '" x2="' + (w - padX) + '" y2="' + midY + '" stroke="var(--border-strong)" stroke-opacity="0.5" stroke-width="1.2" stroke-dasharray="3 3"/>' +
        '</svg>';
    }

    const minV = cfg.min != null ? Number(cfg.min) : Math.min.apply(null, nums);
    const maxV = cfg.max != null ? Number(cfg.max) : Math.max.apply(null, nums);
    const range = Math.max(1e-6, maxV - minV);
    const iw = w - padX * 2;
    const ih = h - padY * 2;
    const pts = nums.map(function (v, idx) {
      const x = padX + (idx / (nums.length - 1)) * iw;
      const y = padY + (1 - ((v - minV) / range)) * ih;
      return [x.toFixed(1), y.toFixed(1)];
    });
    const linePts = pts.map(function (p) { return p[0] + ',' + p[1]; }).join(' ');
    const areaPts = padX + ',' + (h - padY) + ' ' + linePts + ' ' + (w - padX) + ',' + (h - padY);
    const last = pts[pts.length - 1];

    return '<svg viewBox="0 0 ' + w + ' ' + h + '" width="100%" height="' + h + '" aria-hidden="true">' +
      '<polygon points="' + areaPts + '" fill="' + color + '" opacity="0.18"/>' +
      '<polyline points="' + linePts + '" fill="none" stroke="' + color + '" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>' +
      '<circle cx="' + last[0] + '" cy="' + last[1] + '" r="2.8" fill="' + color + '"/>' +
      '</svg>';
  }

  function updateSparklines(sp) {
    if (!sp) return;
    const setSpark = function (wrapId, valId, arr, suffix, opts) {
      const wrap = document.getElementById(wrapId);
      const lbl = document.getElementById(valId);
      const list = Array.isArray(arr) ? arr : [];
      if (wrap) wrap.innerHTML = renderSparklineSvg(list, opts);
      if (lbl) lbl.textContent = list.length ? (list[list.length - 1] + suffix) : ('--' + suffix);
    };
    setSpark('sparkCpuWrap', 'sparkCpuVal', sp.cpu, '%', { min: 0, max: 100, color: 'var(--status-safe)' });
    setSpark('sparkRamWrap', 'sparkRamVal', sp.ram, '%', { min: 0, max: 100, color: 'var(--accent-primary)' });
    setSpark('sparkTempWrap', 'sparkTempVal', sp.temp, ' C', { min: 20, max: 95, color: 'var(--status-danger)' });
    setSpark('sparkLatWrap', 'sparkLatVal', sp.latency, ' ms', { min: 0, color: 'var(--status-warn)' });
  }
  updateSparklines(INIT_SPARKS);

  /* =========================================================================
     THEME SWITCHER (SYNCED DAYLIGHT SLATE LIGHT <-> OBSIDIAN GRAPHITE DARK)
     ========================================================================= */
  const themeBtn = document.getElementById('themeToggleBtn');
  const themeBtnText = document.getElementById('themeToggleText');

  function applyTheme(t) {
    const mode = t === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', mode);
    localStorage.setItem('lumi_admin_theme', mode);
    if (themeBtnText) {
      themeBtnText.textContent = mode === 'dark' ? 'Chuyển nền Sáng' : 'Chuyển nền Tối';
    }
  }
  applyTheme(localStorage.getItem('lumi_admin_theme') || 'light');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      applyTheme(next);
    });
  }

  /* =========================================================================
     SIDEBAR NAVIGATION & SECTION STATE
     ========================================================================= */
  const navBtns = Array.from(document.querySelectorAll('.nav-btn[data-section]'));
  const panels = Array.from(document.querySelectorAll('section[data-panel]'));
  const heading = document.getElementById('activeSectionHeading');
  const titles = {
    overview: 'Tổng quan vận hành & Đội Robot',
    knowledge: 'Quản trị Kho tri thức HPC',
    training: 'Huấn luyện Biên & Đồng bộ Outbox',
    providers: 'Nhà cung cấp AI & API Vault',
    control: 'Điều khiển Robot 3D, MQTT & E-Stop'
  };
  let edgeProbedOnce = false;

  function showSection(name) {
    const key = titles[name] ? name : 'overview';
    navBtns.forEach(function (b) {
      b.classList.toggle('is-active', b.getAttribute('data-section') === key);
    });
    panels.forEach(function (p) {
      p.hidden = p.getAttribute('data-panel') !== key;
    });
    if (heading) heading.textContent = titles[key];
    sessionStorage.setItem('lumi_admin_section', key);
    if ((key === 'training' || key === 'providers') && !edgeProbedOnce) {
      edgeProbedOnce = true;
      probeEdgeStatus();
    }
  }

  navBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      showSection(btn.getAttribute('data-section'));
    });
  });
  showSection(sessionStorage.getItem('lumi_admin_section') || 'overview');

  /* =========================================================================
     MULTI-ROBOT TARGET SELECTOR & JUMP CONTROLS
     ========================================================================= */
  const sel = document.getElementById('robotSelector');
  const activeRobotLbl = document.getElementById('activeRobotLabel');
  const mqttForms = ['modeForm', 'sayForm', 'estopForm', 'releaseEstopForm', 'expressionForm', 'smartModeForm', 'navGoalForm']
    .map(function (id) { return document.getElementById(id); })
    .filter(Boolean);

  function selectTargetRobot(robotId) {
    if (!robotId) return;
    if (sel) sel.value = robotId;
    if (activeRobotLbl) activeRobotLbl.textContent = robotId;
    const rid = encodeURIComponent(robotId);
    mqttForms.forEach(function (f) {
      const tpl = f.getAttribute('data-action-template');
      if (tpl) f.action = tpl.replace('__ROBOT__', rid);
    });
  }

  if (sel) {
    sel.addEventListener('change', function () { selectTargetRobot(sel.value); });
  }

  document.addEventListener('click', function (ev) {
    const btn = ev.target.closest('.jump-control-btn');
    if (!btn) return;
    const rid = btn.getAttribute('data-robot-id');
    selectTargetRobot(rid);
    showSection('control');
  });

  /* =========================================================================
     LIVE AJAX SNAPSHOT REFRESH (NO JARRING PAGE RELOAD)
     ========================================================================= */
  const turnSearchInput = document.getElementById('turnSearchInput');
  const turnModeFilter = document.getElementById('turnModeFilter');
  const syncClock = document.getElementById('lastSyncClock');

  async function refreshSnapshot() {
    try {
      const q = turnSearchInput ? turnSearchInput.value.trim() : '';
      const mode = turnModeFilter ? turnModeFilter.value : '';
      const url = SNAPSHOT_URL + '?q=' + encodeURIComponent(q) + '&mode=' + encodeURIComponent(mode);
      const resp = await fetch(url, { headers: { 'Accept': 'application/json' } });
      if (!resp.ok) return;
      const d = await resp.json();
      if (!d || !d.ok) return;

      // Broker badge
      const mqttTag = document.getElementById('mqttStatusTag');
      if (mqttTag) {
        const cls = d.broker_online ? 'safe' : 'danger';
        mqttTag.className = 'status-tag ' + cls;
        mqttTag.innerHTML = '<span class="dot ' + cls + '"></span>MQTT ' + (d.broker_online ? 'ONLINE' : 'OFFLINE') + ' (' + escHtml(d.mqtt_host) + ':' + escHtml(d.mqtt_port) + ')';
      }

      // KPIs
      const k = d.kpis || {};
      const setTxt = function (id, txt) { const el = document.getElementById(id); if (el) el.textContent = txt; };
      setTxt('kpiOnlineVal', (k.online_robots || 0) + ' / ' + (k.total_robots || 1));
      setTxt('navOnlineBadge', (k.online_robots || 0) + '/' + (k.total_robots || 1));
      setTxt('kpiTurnsVal', Number(k.total_turns || 0).toLocaleString());
      setTxt('kpiOutboxVal', Number(k.outbox_sync_count || 0).toLocaleString());
      setTxt('navSyncBadge', String(k.outbox_sync_count || 0));
      setTxt('kpiKbVal', Number(k.active_kb || 0).toLocaleString() + ' / ' + Number(k.total_kb || 0).toLocaleString());
      setTxt('navKbBadge', String(k.active_kb || 0));
      setTxt('kpiLatencyVal', k.median_latency_ms != null ? (k.median_latency_ms + ' ms') : 'N/A');
      const latSub = document.getElementById('kpiLatencySub');
      if (latSub) {
        latSub.innerHTML = 'P95: <span class="mono">' + (k.p95_latency_ms != null ? (k.p95_latency_ms + ' ms') : 'N/A') + '</span> (Mục tiêu AC-04 &lt; 5,000 ms)';
      }

      // Sparklines
      updateSparklines(d.sparklines);

      // Fleet grid
      const fleetGrid = document.getElementById('fleetGrid');
      if (fleetGrid && Array.isArray(d.robots) && d.robots.length) {
        setTxt('fleetCountTag', d.robots.length + ' thiết bị');
        fleetGrid.innerHTML = d.robots.map(function (r) {
          const stCls = r.online ? 'safe' : 'warn';
          return '<div class="fleet-card">' +
            '<div class="fleet-card-top"><span class="fleet-id">' + escHtml(r.robot_id) + '</span>' +
            '<span class="status-tag ' + stCls + '"><span class="dot ' + stCls + '"></span>' + (r.online ? 'ONLINE' : 'OFFLINE') + '</span></div>' +
            '<div style="font-weight:600;font-size:13px;">' + escHtml(r.name) + '</div>' +
            '<div class="fleet-meta">Vị trí: ' + escHtml(r.location) + '</div>' +
            '<div class="fleet-meta">Trạng thái FSM: <span class="mono">' + escHtml(r.last_state) + '</span></div>' +
            '<div class="fleet-meta">Tín hiệu cuối: <span class="mono">' + escHtml(r.last_seen_at) + '</span></div>' +
            '<div style="margin-top:4px;"><button type="button" class="btn btn-sm jump-control-btn" data-robot-id="' + escHtml(r.robot_id) + '">Điều khiển Robot này</button></div>' +
            '</div>';
        }).join('');
      }

      // Turns table
      const turnsBody = document.getElementById('turnsTableBody');
      if (turnsBody && Array.isArray(d.turns)) {
        setTxt('turnsCountTag', d.turns.length + ' lượt');
        turnsBody.innerHTML = d.turns.length ? d.turns.map(function (t) {
          return '<tr>' +
            '<td class="mono">' + escHtml(t.turn_uid) + '</td>' +
            '<td><span class="status-tag">' + escHtml(t.mode) + '</span></td>' +
            '<td>' + escHtml(t.text_in) + ' <span class="mono">[' + escHtml(t.lang_in) + ']</span></td>' +
            '<td>' + escHtml(t.text_out) + ' <span class="mono">[' + escHtml(t.lang_out) + ']</span></td>' +
            '<td class="mono">' + (t.latency_total != null ? (escHtml(t.latency_total) + ' ms') : '--') + '</td>' +
            '</tr>';
        }).join('') : '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:18px;">Không tìm thấy lượt hội thoại phù hợp.</td></tr>';
      }

      // Telemetry table
      const telBody = document.getElementById('telemetryTableBody');
      if (telBody && Array.isArray(d.telemetry)) {
        setTxt('telCountTag', d.telemetry.length + ' mẫu');
        telBody.innerHTML = d.telemetry.length ? d.telemetry.map(function (tel) {
          return '<tr>' +
            '<td class="mono">' + escHtml(tel.robot_id) + '</td>' +
            '<td class="mono">' + (tel.cpu_temp_c != null ? (escHtml(tel.cpu_temp_c) + ' C') : '--') + '</td>' +
            '<td class="mono">' + (tel.cpu_pct != null ? escHtml(tel.cpu_pct) : '--') + '% / ' + (tel.ram_pct != null ? escHtml(tel.ram_pct) : '--') + '%</td>' +
            '<td class="mono">' + (tel.wifi_dbm != null ? (escHtml(tel.wifi_dbm) + ' dBm') : '--') + '</td>' +
            '<td class="mono">' + (tel.uptime_s != null ? (escHtml(tel.uptime_s) + 's') : '--') + '</td>' +
            '</tr>';
        }).join('') : '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);padding:14px;">Chưa nhận gói telemetry MQTT.</td></tr>';
      }

      // Events table
      const evBody = document.getElementById('eventsTableBody');
      if (evBody && Array.isArray(d.events)) {
        setTxt('eventsCountTag', d.events.length + ' sự kiện');
        evBody.innerHTML = d.events.length ? d.events.map(function (ev) {
          const lvl = String(ev.level || '').toLowerCase();
          const cls = (lvl === 'error' || lvl === 'crit' || lvl === 'fatal') ? 'danger' : (lvl === 'warn' ? 'warn' : 'safe');
          return '<tr>' +
            '<td><span class="status-tag ' + cls + '">' + escHtml(ev.level) + '</span></td>' +
            '<td class="mono">' + escHtml(ev.code) + '</td>' +
            '<td>' + escHtml(ev.detail) + '</td>' +
            '<td class="mono">' + escHtml(ev.created_at) + '</td>' +
            '</tr>';
        }).join('') : '<tr><td colspan="4" style="text-align:center;color:var(--text-muted);padding:14px;">Chưa có sự kiện an toàn nào.</td></tr>';
      }

      if (syncClock) {
        const now = new Date();
        syncClock.textContent = 'Đồng bộ: ' + now.toLocaleTimeString('vi-VN');
      }
    } catch (_e) {}
  }

  let searchDebounce = null;
  if (turnSearchInput) {
    turnSearchInput.addEventListener('input', function () {
      clearTimeout(searchDebounce);
      searchDebounce = setTimeout(refreshSnapshot, 320);
    });
  }
  if (turnModeFilter) {
    turnModeFilter.addEventListener('change', refreshSnapshot);
  }
  const manualRefreshBtn = document.getElementById('manualRefreshBtn');
  if (manualRefreshBtn) {
    manualRefreshBtn.addEventListener('click', function () {
      refreshSnapshot();
      probeEdgeStatus();
    });
  }

  const autoRefreshSel = document.getElementById('autoRefreshSelect');
  let refreshTimer = null;
  if (autoRefreshSel) {
    autoRefreshSel.value = sessionStorage.getItem('lumi_admin_refresh_sec') || '0';
    const syncRefreshTimer = function () {
      if (refreshTimer) clearInterval(refreshTimer);
      const sec = Number(autoRefreshSel.value) || 0;
      sessionStorage.setItem('lumi_admin_refresh_sec', String(sec));
      if (sec > 0) {
        refreshTimer = setInterval(refreshSnapshot, sec * 1000);
      }
    };
    autoRefreshSel.addEventListener('change', syncRefreshTimer);
    syncRefreshTimer();
  }

  /* =========================================================================
     LIVE EDGE STATION PROBE (:8085) FOR TRAINING & PROVIDERS SECTIONS
     ========================================================================= */
  async function probeEdgeStatus() {
    const badge = document.getElementById('edgeConnBadge');
    const capsVal = document.getElementById('edgeCapsVal');
    const hwVal = document.getElementById('edgeHwVal');
    const modelTag = document.getElementById('edgeActiveModelTag');
    const capsBody = document.getElementById('edgeCapabilitiesBody');
    const outboxBody = document.getElementById('outboxEventsBody');

    try {
      const resp = await fetch(EDGE_STATUS_URL, { headers: { 'Accept': 'application/json' } });
      if (!resp.ok) return;
      const d = await resp.json();

      if (badge) {
        const cls = d.online ? 'safe' : 'warn';
        badge.className = 'status-tag ' + cls;
        badge.innerHTML = '<span class="dot ' + cls + '"></span>' + (d.online ? ('TRẠM BIÊN ONLINE (' + Math.round(d.uptime_s || 0) + 's)') : 'TRẠM BIÊN ĐANG NGOẠI TUYẾN');
      }
      if (capsVal) capsVal.textContent = (d.capabilities_active || 0) + ' / ' + (d.capabilities_total || 9);
      if (hwVal) hwVal.textContent = 'CPU ' + (d.cpu_pct != null ? d.cpu_pct : '--') + '% / RAM ' + (d.ram_pct != null ? d.ram_pct : '--') + '%';
      if (modelTag) {
        modelTag.textContent = 'Mô hình AI đang hoạt động: ' + (d.active_model || (d.online ? 'Đang cấu hình tại :8085' : 'Chưa kết nối Trạm Biên'));
      }

      if (capsBody) {
        const caps = Array.isArray(d.capabilities) ? d.capabilities : [];
        if (caps.length) {
          capsBody.innerHTML = caps.map(function (c) {
            const st = String(c.status || '').toUpperCase();
            const cls = st === 'ACTIVE' ? 'safe' : (st === 'DEGRADED' ? 'warn' : 'danger');
            return '<tr>' +
              '<td class="mono" style="font-weight:600;">' + escHtml(c.key) + '</td>' +
              '<td><span class="status-tag ' + cls + '">' + escHtml(st) + '</span></td>' +
              '<td>' + escHtml(c.detail) + '</td>' +
              '</tr>';
          }).join('');
        } else {
          capsBody.innerHTML = '<tr><td colspan="3" style="text-align:center;color:var(--text-muted);padding:16px;">Trạm Biên (:8085) hiện không phản hồi. Hãy khởi chạy <code>python main.py</code> để đồng bộ trực tuyến.</td></tr>';
        }
      }

      if (outboxBody) {
        const evs = Array.isArray(d.outbox_events) ? d.outbox_events : [];
        outboxBody.innerHTML = evs.length ? evs.map(function (ev) {
          return '<tr>' +
            '<td class="mono">' + escHtml(ev.robot_id) + '</td>' +
            '<td><span class="status-tag safe">' + escHtml(ev.level) + '</span></td>' +
            '<td class="mono">' + escHtml(ev.detail) + '</td>' +
            '<td class="mono">' + escHtml(ev.created_at) + '</td>' +
            '</tr>';
        }).join('') : '<tr><td colspan="4" style="text-align:center;color:var(--text-muted);padding:16px;">Chưa có sự kiện đồng bộ Outbox nào được ghi nhận qua /api/v1/sync.</td></tr>';
      }
    } catch (_e) {}
  }

  const probeEdgeBtn = document.getElementById('probeEdgeBtn');
  if (probeEdgeBtn) probeEdgeBtn.addEventListener('click', probeEdgeStatus);

  /* =========================================================================
     KNOWLEDGE BASE FILTERS + EDIT MODAL + SAFE DELETE MODAL
     ========================================================================= */
  const kbFilter = document.getElementById('kbFilterInput');
  const kbLangFilter = document.getElementById('kbLangFilter');
  const kbStateFilter = document.getElementById('kbStateFilter');
  const kbTable = document.getElementById('kbTable');

  function filterKbTable() {
    if (!kbTable) return;
    const q = kbFilter ? kbFilter.value.trim().toLowerCase() : '';
    const lang = kbLangFilter ? kbLangFilter.value : '';
    const st = kbStateFilter ? kbStateFilter.value : '';
    kbTable.querySelectorAll('tbody tr').forEach(function (tr) {
      if (!tr.hasAttribute('data-kb-lang')) return;
      const okQ = !q || tr.textContent.toLowerCase().includes(q);
      const okLang = !lang || tr.getAttribute('data-kb-lang') === lang;
      const okSt = !st || tr.getAttribute('data-kb-state') === st;
      tr.style.display = (okQ && okLang && okSt) ? '' : 'none';
    });
  }
  if (kbFilter) kbFilter.addEventListener('input', filterKbTable);
  if (kbLangFilter) kbLangFilter.addEventListener('change', filterKbTable);
  if (kbStateFilter) kbStateFilter.addEventListener('change', filterKbTable);

  // Edit Modal
  const editModal = document.getElementById('kbEditModal');
  const editForm = document.getElementById('kbEditForm');
  const closeEditModal = function () { if (editModal) editModal.hidden = true; };
  const closeEditBtn = document.getElementById('closeKbEditModalBtn');
  const cancelEditBtn = document.getElementById('cancelKbEditBtn');
  if (closeEditBtn) closeEditBtn.addEventListener('click', closeEditModal);
  if (cancelEditBtn) cancelEditBtn.addEventListener('click', closeEditModal);
  if (editModal) {
    editModal.addEventListener('click', function (e) { if (e.target === editModal) closeEditModal(); });
  }

  document.querySelectorAll('.kb-edit-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!editForm || !editModal) return;
      editForm.action = btn.getAttribute('data-update-url');
      document.getElementById('editKbCategory').value = btn.getAttribute('data-category') || '';
      document.getElementById('editKbLang').value = btn.getAttribute('data-lang') || 'vi';
      document.getElementById('editKbTitle').value = btn.getAttribute('data-title') || '';
      document.getElementById('editKbContent').value = btn.getAttribute('data-content') || '';
      document.getElementById('editKbKeywords').value = btn.getAttribute('data-keywords') || '';
      document.getElementById('editKbActive').checked = btn.getAttribute('data-active') === '1';
      editModal.hidden = false;
    });
  });

  // Shared Safe Confirmation Modal (Delete KB & E-Stop Interlock)
  const confirmModal = document.getElementById('confirmModal');
  const confirmTitle = document.getElementById('confirmModalTitle');
  const confirmMsg = document.getElementById('confirmModalMessage');
  const proceedBtn = document.getElementById('proceedConfirmBtn');
  const deleteForm = document.getElementById('kbDeleteHiddenForm');
  let pendingConfirmAction = null;

  function openConfirm(title, message, onConfirm) {
    if (!confirmModal) return;
    if (confirmTitle) confirmTitle.textContent = title;
    if (confirmMsg) confirmMsg.textContent = message;
    pendingConfirmAction = onConfirm;
    confirmModal.hidden = false;
  }
  function closeConfirm() {
    if (confirmModal) confirmModal.hidden = true;
    pendingConfirmAction = null;
  }
  const closeConfirmBtn = document.getElementById('closeConfirmModalBtn');
  const cancelConfirmBtn = document.getElementById('cancelConfirmBtn');
  if (closeConfirmBtn) closeConfirmBtn.addEventListener('click', closeConfirm);
  if (cancelConfirmBtn) cancelConfirmBtn.addEventListener('click', closeConfirm);
  if (confirmModal) {
    confirmModal.addEventListener('click', function (e) { if (e.target === confirmModal) closeConfirm(); });
  }
  if (proceedBtn) {
    proceedBtn.addEventListener('click', function () {
      const fn = pendingConfirmAction;
      closeConfirm();
      if (typeof fn === 'function') fn();
    });
  }

  document.querySelectorAll('.kb-delete-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const url = btn.getAttribute('data-delete-url');
      const title = btn.getAttribute('data-title') || '';
      openConfirm(
        'Xác nhận xóa mục tri thức',
        'Bạn có chắc muốn xóa vĩnh viễn mục tri thức "' + title + '" khỏi cơ sở dữ liệu HPC?',
        function () {
          if (deleteForm && url) {
            deleteForm.action = url;
            deleteForm.submit();
          }
        }
      );
    });
  });

  const openEstopBtn = document.getElementById('openEstopConfirmBtn');
  const estopForm = document.getElementById('estopForm');
  if (openEstopBtn && estopForm) {
    openEstopBtn.addEventListener('click', function () {
      const rid = sel ? sel.value : 'lumi-01';
      openConfirm(
        'Xác nhận DỪNG KHẨN CẤP (E-STOP)',
        'Kích hoạt phanh dừng khẩn cấp E-STOP cho robot ' + rid + '? Toàn bộ động cơ và âm thanh sẽ ngắt tức thì.',
        function () { estopForm.submit(); }
      );
    });
  }

  /* =========================================================================
     3D EXPRESSIONS, SMART MODES & WAYPOINT PRESETS
     ========================================================================= */
  const exprForm = document.getElementById('expressionForm');
  const exprInput = document.getElementById('exprInputVal');
  document.querySelectorAll('.expr-trigger-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!exprForm || !exprInput) return;
      exprInput.value = btn.getAttribute('data-expr') || 'GREETING';
      exprForm.submit();
    });
  });

  const smForm = document.getElementById('smartModeForm');
  const smInput = document.getElementById('smartModeInputVal');
  document.querySelectorAll('.smart-mode-trigger-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (!smForm || !smInput) return;
      smInput.value = btn.getAttribute('data-smart-mode') || 'CONCIERGE_GREET';
      smForm.submit();
    });
  });

  document.querySelectorAll('.wp-preset-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.getElementById('navNameInput').value = btn.getAttribute('data-name') || '';
      document.getElementById('navXInput').value = btn.getAttribute('data-x') || '0';
      document.getElementById('navYInput').value = btn.getAttribute('data-y') || '0';
    });
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      closeEditModal();
      closeConfirm();
    }
  });
})();
</script>
</body>
</html>
