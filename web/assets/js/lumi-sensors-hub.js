/**
 * web/assets/js/lumi-sensors-hub.js
 * Full-Canvas Sensors & Data Center, Activity Center & Campus Directory Controller (LUMI OS v10.1).
 * 100% Vector SVG (Zero Canvas, Zero Emoji, Zero External CDN, XSS-safe).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory(root);
  } else {
    root.LumiSensorsHub = factory(root);
  }
}(typeof self !== 'undefined' ? self : this, function (root) {
  'use strict';

  function escHtml(str) {
    return String(str === undefined || str === null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function downloadJsonFile(filename, dataObj) {
    try {
      const blob = new Blob([JSON.stringify(dataObj, null, 2)], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    } catch (_e) {}
  }

  function renderAudioSpectrumSvg(bands, activeClass) {
    const vals = Array.isArray(bands) && bands.length ? bands : new Array(16).fill(6);
    const n = vals.length;
    const w = 480;
    const h = 110;
    const padLeft = 36;
    const padRight = 8;
    const plotW = w - padLeft - padRight;
    const plotBottom = 86;
    const plotTop = 10;
    const plotH = plotBottom - plotTop;
    const gap = 5;
    const barW = Math.max(8, Math.floor((plotW - gap * (n + 1)) / n));
    let fillColor = 'var(--accent-primary)';
    if (activeClass === 'HUMAN_VOICE') fillColor = 'var(--status-safe)';
    else if (activeClass === 'LAPTOP_MUSIC') fillColor = 'var(--status-warn)';

    const gridLines = [
      { y: plotTop, lbl: '-12dB' },
      { y: Math.round(plotTop + plotH * 0.45), lbl: '-24dB' },
      { y: plotBottom, lbl: '-48dB' }
    ];
    let gridSvg = '';
    for (let g = 0; g < gridLines.length; g++) {
      const gl = gridLines[g];
      gridSvg += '<line x1="' + padLeft + '" y1="' + gl.y + '" x2="' + (w - padRight) + '" y2="' + gl.y + '" stroke="var(--border-hairline)" stroke-width="1"' + (g < 2 ? ' stroke-dasharray="3 3"' : '') + '/>';
      gridSvg += '<text x="' + (padLeft - 5) + '" y="' + (gl.y + 3) + '" text-anchor="end" font-size="9" font-family="var(--font-mono)" fill="var(--text-muted)">' + gl.lbl + '</text>';
    }

    let bars = '';
    for (let i = 0; i < n; i++) {
      const rawV = Number(vals[i]);
      const pct = Math.max(8, Math.min(100, Number.isFinite(rawV) ? rawV : 8));
      const bh = Math.round((pct / 100) * (plotH - 4));
      const x = padLeft + gap + i * (barW + gap);
      const y = plotBottom - bh;
      bars += '<rect x="' + x + '" y="' + y + '" width="' + barW + '" height="' + bh + '" rx="2.5" fill="' + fillColor + '" fill-opacity="0.86"/>';
    }

    const freqTicks = [
      { idx: 0, lbl: '60Hz' },
      { idx: 3, lbl: '250Hz' },
      { idx: 7, lbl: '1kHz' },
      { idx: 11, lbl: '4kHz' },
      { idx: 15, lbl: '12kHz' }
    ];
    let xLabels = '';
    for (let t = 0; t < freqTicks.length; t++) {
      const ft = freqTicks[t];
      const cx = padLeft + gap + ft.idx * (barW + gap) + Math.round(barW / 2);
      xLabels += '<text x="' + cx + '" y="' + (h - 6) + '" text-anchor="middle" font-size="9" font-family="var(--font-mono)" fill="var(--text-muted)">' + ft.lbl + '</text>';
    }

    return (
      '<svg class="lumi-spectrum-svg" viewBox="0 0 ' + w + ' ' + h + '" width="100%" height="110" role="img" aria-label="Phổ tần âm thanh micro 16 dải">' +
        gridSvg +
        bars +
        xLabels +
      '</svg>'
    );
  }

  function renderFaceTrackerSvg(panDeg, tiltDeg, detected, enabled) {
    const rawPan = Number(panDeg === undefined || panDeg === null ? 90 : panDeg);
    const rawTilt = Number(tiltDeg === undefined || tiltDeg === null ? 85 : tiltDeg);
    const pan = Number.isFinite(rawPan) ? rawPan : 90;
    const tilt = Number.isFinite(rawTilt) ? rawTilt : 85;
    const cx = Math.max(18, Math.min(122, 70 + ((pan - 90) / 90) * 48));
    const cy = Math.max(18, Math.min(122, 70 - ((tilt - 85) / 60) * 44));
    const dotColor = detected ? 'var(--status-safe)' : (enabled ? 'var(--accent-primary)' : 'var(--text-muted)');
    return (
      '<svg class="lumi-tracker-svg" viewBox="0 0 140 140" width="128" height="128" role="img" aria-label="Tâm bám khuôn mặt Pan Tilt">' +
        '<rect x="6" y="6" width="128" height="128" rx="10" fill="var(--bg-surface)" stroke="var(--border-hairline)" stroke-width="1.2"/>' +
        '<line x1="70" y1="12" x2="70" y2="128" stroke="var(--border-hairline)" stroke-dasharray="3 3"/>' +
        '<line x1="12" y1="70" x2="128" y2="70" stroke="var(--border-hairline)" stroke-dasharray="3 3"/>' +
        '<circle cx="70" cy="70" r="34" fill="none" stroke="var(--border-hairline)" stroke-width="1"/>' +
        '<circle cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" r="8" fill="' + dotColor + '" fill-opacity="0.22" stroke="' + dotColor + '" stroke-width="2"/>' +
        '<circle cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" r="3" fill="' + dotColor + '"/>' +
      '</svg>'
    );
  }

  function classifyDirectoryCategory(dest) {
    const id = String((dest && dest.id) || '').toLowerCase();
    if (['academic', 'student_affairs', 'president', 'hall'].indexOf(id) !== -1) return 'admin';
    if (['library', 'lab_ai'].indexOf(id) !== -1) return 'academic';
    return 'service';
  }

  function createSensorsHub(deps) {
    const apiJson = deps.apiJson;
    const showToast = deps.showToast || function () {};
    const setActiveWorkspaceView = deps.setActiveWorkspaceView || function () {};
    const submitManualText = deps.submitManualText || function () {};
    const loadSessionHistory = deps.loadSessionHistory || function () { return []; };
    const restoreSessionItem = deps.restoreSessionItem || function () {};
    const clearSavedSessions = deps.clearSavedSessions || function () {};
    const getFsm = deps.getFsm || function () { return null; };
    const getActiveLang = deps.getActiveLang || function () { return 'vi'; };
    const Charts = (root && (root.LumiCharts || root.LumiChartsModule)) || {};

    let activeView = 'overview';
    let pollTimer = null;
    let spectrumTimer = null;
    let lastSnapshot = null;
    let lastActivities = [];
    let activityCatFilter = '';
    let activitySearchQuery = '';
    let dirDestinations = [];
    let dirCatFilter = 'all';
    let dirSearchQuery = '';
    let testCamStream = null;
    let faceTrackerOn = false;

    const CAP_LABELS = {
      microphone: 'Cảm biến Micro',
      camera: 'Cảm biến Thị giác Camera',
      cloud_llm: 'Mô hình AI Đám mây',
      local_llm: 'Mô hình AI Cục bộ',
      stt_server: 'Bộ nhận dạng Giọng nói',
      ros2_bridge: 'Cầu nối Mô phỏng 3D',
      mqtt_broker: 'Đồng bộ Dữ liệu Thời gian thực',
      offline_kb: 'Kho Tri thức Ngoại tuyến',
      offline_audio: 'Âm thanh dự phòng 5 ngôn ngữ'
    };

    const SOURCE_FRIENDLY = {
      campus_kb: 'Tri thức HPC',
      campus_directory: 'Danh bạ HPC',
      offline_rules: 'Trợ lý Lumi',
      local_rules: 'Trợ lý Lumi',
      offline_persona: 'Trí tuệ Cục bộ',
      cognitive_persona_engine: 'Trí tuệ Cục bộ',
      offline_fallback: 'Trí tuệ Cục bộ',
      cognitive_skills_engine: 'Trí tuệ Đa chiều',
      polyglot_tutor_engine: 'Gia sư 5 Ngôn ngữ',
      translator_coach_engine: 'Dịch & Ngữ pháp',
      stem_robotics_engine: 'Khoa học STEM',
      live_llm: 'AI Trực tuyến',
      cloud_llm: 'AI Trực tuyến',
      local_llm: 'AI Cục bộ',
      gemini: 'AI Trực tuyến'
    };

    function formatTurnSource(rawSrc) {
      if (!rawSrc) return 'Trợ lý Lumi';
      const k = String(rawSrc).toLowerCase().trim();
      if (SOURCE_FRIENDLY[k]) return SOURCE_FRIENDLY[k];
      if (k.indexOf('media') !== -1) return 'Nhạc MP3';
      if (k.indexOf('motion') !== -1 || k.indexOf('nav') !== -1) return 'Điều khiển 3D';
      if (k.indexOf('vision') !== -1 || k.indexOf('lidar') !== -1) return 'Thị giác Robot';
      if (k.indexOf('kb') !== -1 || k.indexOf('campus') !== -1) return 'Tri thức HPC';
      if (k.indexOf('llm') !== -1 || k.indexOf('ai') !== -1) return 'AI Trực tuyến';
      return 'Trợ lý Lumi';
    }

    const ACOUSTIC_LABELS = {
      SILENCE: 'Yên tĩnh',
      HUMAN_VOICE: 'Giọng nói người',
      LAPTOP_MUSIC: 'Nhạc nền (Đang lọc)',
      AMBIENT_NOISE: 'Tạp âm nhẹ'
    };

    const CAT_LABELS = {
      dialogue: 'Hội thoại AI',
      robotics: 'Robotics 3D',
      sensors: 'Cảm biến',
      system: 'Hệ thống',
      audio: 'Âm thanh'
    };

    function setSectorBar(valId, barId, distM, stopDist, safeDist) {
      const valEl = document.getElementById(valId);
      const barEl = document.getElementById(barId);
      if (distM === null || distM === undefined || Number.isNaN(Number(distM))) {
        if (valEl) valEl.textContent = '-- m';
        if (barEl) {
          barEl.style.width = '0%';
          barEl.className = 'lumi-prog-fill';
        }
        return;
      }
      const d = Math.max(0, Number(distM));
      if (valEl) valEl.textContent = d.toFixed(2) + ' m';
      if (barEl) {
        const pct = Math.max(5, Math.min(100, (d / 5.0) * 100));
        barEl.style.width = pct.toFixed(1) + '%';
        const cls = d <= stopDist ? 'is-danger' : (d <= safeDist ? 'is-warn' : 'is-safe');
        barEl.className = 'lumi-prog-fill ' + cls;
      }
    }

    function renderSnapshot(snap) {
      if (!snap || !snap.success) return;
      lastSnapshot = snap;
      const host = snap.host || {};
      const lidar = snap.lidar || {};
      const arbiter = snap.arbiter || {};
      const bridge = snap.bridge || {};
      const vision = snap.vision || {};
      const caps = snap.capabilities || {};
      const ds = snap.data_store || {};

      const capEntries = Object.entries(caps);
      const readyCaps = capEntries.filter(function (kv) { return kv[1] && kv[1].ready; }).length;
      const totalCaps = capEntries.length || 9;

      const sbBadge = document.getElementById('sidebarSensorsBadge');
      if (sbBadge) sbBadge.textContent = readyCaps + '/' + totalCaps;

      const updTime = document.getElementById('sensLastUpdatedTime');
      if (updTime) {
        const tsStr = String(snap.timestamp || '');
        updTime.setAttribute('datetime', tsStr.replace(' ', 'T'));
        updTime.textContent = 'Cập nhật ' + (tsStr.slice(11) || 'trực tiếp');
      }

      const kpiCap = document.getElementById('sensKpiCap');
      const kpiCapSub = document.getElementById('sensKpiCapSub');
      if (kpiCap) kpiCap.textContent = readyCaps + ' / ' + totalCaps;
      if (kpiCapSub) {
        kpiCapSub.textContent = bridge.ros2_bridge_active
          ? 'Mô phỏng 3D trực tuyến'
          : 'Đang giám sát phần cứng cục bộ';
        kpiCapSub.title = bridge.bridge_endpoint || '';
      }

      const kpiLidar = document.getElementById('sensKpiLidar');
      const kpiLidarSub = document.getElementById('sensKpiLidarSub');
      const alertLabelMap = { SAFE: 'An toàn', WARN: 'Cảnh báo', DANGER: 'Nguy hiểm', STOP: 'Dừng khẩn', STANDBY: 'Chờ tín hiệu' };
      if (kpiLidar) {
        kpiLidar.textContent = (lidar.min_m !== null && lidar.min_m !== undefined)
          ? (Number(lidar.min_m).toFixed(2) + ' m')
          : '-- m';
      }
      if (kpiLidarSub) {
        const lidAl = String(lidar.alert || 'SAFE').toUpperCase();
        kpiLidarSub.textContent = lidar.running
          ? ('Gazebo 3D · ' + (alertLabelMap[lidAl] || lidAl))
          : 'Chờ khởi chạy mô phỏng 3D';
      }

      const kpiData = document.getElementById('sensKpiData');
      const kpiDataSub = document.getElementById('sensKpiDataSub');
      if (kpiData) kpiData.textContent = String((ds.kb_csv_count || 0) + (ds.learned_count || 0)) + ' mục';
      if (kpiDataSub) {
        kpiDataSub.textContent = 'Dung lượng ' + (ds.db_size_kb || 0) + ' KB · ' + (ds.audio_wav_count || 0) + ' mẫu âm thanh';
      }

      // LiDAR 5-zone bars + SVG Polar Radar
      const safeD = Number(arbiter.safe_distance || 0.65);
      const stopD = Number(arbiter.stop_distance || 0.35);
      setSectorBar('sensDistFront', 'sensBarFront', lidar.front_m, stopD, safeD);
      setSectorBar('sensDistFrontLeft', 'sensBarFrontLeft', lidar.front_left_m, stopD, safeD);
      setSectorBar('sensDistLeft', 'sensBarLeft', lidar.left_m, stopD, safeD);
      setSectorBar('sensDistFrontRight', 'sensBarFrontRight', lidar.front_right_m, stopD, safeD);
      setSectorBar('sensDistRight', 'sensBarRight', lidar.right_m, stopD, safeD);

      const alertBadge = document.getElementById('sensLidarAlertBadge');
      if (alertBadge) {
        const rawAl = lidar.running ? String(lidar.alert || 'SAFE').toUpperCase() : 'STANDBY';
        alertBadge.textContent = alertLabelMap[rawAl] || rawAl;
        alertBadge.setAttribute('data-live', lidar.running ? 'true' : 'false');
      }

      const radarBox = document.getElementById('sensRadarSvg');
      if (radarBox && typeof Charts.renderLidarRadarSvg === 'function') {
        radarBox.innerHTML = Charts.renderLidarRadarSvg({
          front_min: lidar.front_m,
          front_left_min: lidar.front_left_m,
          left_min: lidar.left_m,
          front_right_min: lidar.front_right_m,
          right_min: lidar.right_m,
          scan_received: lidar.running,
          detected_objects: lidar.objects || []
        }, { size: 176 });
      }

      const poseLine = document.getElementById('sensLidarPoseLine');
      if (poseLine) {
        const p = lidar.pose || {};
        poseLine.textContent = 'Tọa độ: (' + Number(p.x || 0).toFixed(2) + ', ' + Number(p.y || 0).toFixed(2) +
          ') · Hướng ' + Number(p.yaw_deg || 0).toFixed(0) + '° · Kết nối: ' + (bridge.ros2_bridge_active ? 'Trực tuyến' : 'Đang chờ');
        poseLine.title = bridge.bridge_endpoint || 'ws://127.0.0.1:9090';
      }

      const safeSlider = document.getElementById('sensSafeDistInput');
      const safeLabel = document.getElementById('sensSafeDistVal');
      const stopSlider = document.getElementById('sensStopDistInput');
      const stopLabel = document.getElementById('sensStopDistVal');
      if (safeSlider && document.activeElement !== safeSlider) {
        safeSlider.value = safeD.toFixed(2);
        if (safeLabel) safeLabel.textContent = safeD.toFixed(2) + 'm';
      }
      if (stopSlider && document.activeElement !== stopSlider) {
        stopSlider.value = stopD.toFixed(2);
        if (stopLabel) stopLabel.textContent = stopD.toFixed(2) + 'm';
      }

      // Host Hardware Telemetry
      const platEl = document.getElementById('sensHostPlatformVal');
      if (platEl) platEl.textContent = (host.platform || 'Host') + ' · Python ' + (host.python_version || '');

      const cpuPct = typeof host.cpu_pct === 'number' ? host.cpu_pct : null;
      const ramPct = typeof host.ram_pct === 'number' ? host.ram_pct : null;
      const diskPct = typeof host.disk_pct === 'number' ? host.disk_pct : null;

      const setBar = function (vId, bId, txt, pct) {
        const ve = document.getElementById(vId);
        const be = document.getElementById(bId);
        if (ve) ve.textContent = txt;
        if (be && pct !== null) {
          be.style.width = Math.max(3, Math.min(100, pct)).toFixed(1) + '%';
          be.className = 'lumi-prog-fill ' + (pct >= 88 ? 'is-danger' : (pct >= 72 ? 'is-warn' : 'is-safe'));
        }
      };
      setBar('sensHostCpuVal', 'sensHostCpuBar', cpuPct !== null ? (cpuPct.toFixed(1) + '%') : '--%', cpuPct);
      setBar(
        'sensHostRamVal',
        'sensHostRamBar',
        ramPct !== null ? ((host.ram_gb || 0) + ' / ' + (host.ram_total_gb || 0) + ' GB (' + ramPct.toFixed(1) + '%)') : '--',
        ramPct
      );
      setBar(
        'sensHostDiskVal',
        'sensHostDiskBar',
        diskPct !== null ? ((host.disk_used_gb || 0) + ' / ' + (host.disk_total_gb || 0) + ' GB (' + diskPct.toFixed(1) + '%)') : '--',
        diskPct
      );
      const upEl = document.getElementById('sensHostUptimeVal');
      if (upEl) upEl.textContent = (host.uptime || '--') + ' · ' + (host.sse_clients || 0) + ' phiên kết nối';

      const hist = Array.isArray(host.telemetry_history) ? host.telemetry_history : [];
      if (typeof Charts.renderSparklineSvg === 'function') {
        const sc = document.getElementById('sensSparkCpu');
        const sr = document.getElementById('sensSparkRam');
        const sl = document.getElementById('sensSparkLatency');
        if (sc) sc.innerHTML = Charts.renderSparklineSvg(hist.map(function (h) { return h.cpu; }), { width: 145, height: 34, color: 'var(--status-safe)' });
        if (sr) sr.innerHTML = Charts.renderSparklineSvg(hist.map(function (h) { return h.ram; }), { width: 145, height: 34, color: 'var(--accent-primary)' });
        if (sl) sl.innerHTML = Charts.renderSparklineSvg(hist.map(function (h) { return h.latency_ms; }), { width: 145, height: 34, color: 'var(--status-warn)' });
      }
      const latEl = document.getElementById('sensHostLatVal');
      if (latEl) latEl.textContent = Math.round(Number(host.latency_p50_ms || 0)) + ' ms';

      // Vision & Face Tracker
      faceTrackerOn = Boolean(vision.enabled);
      const ftBtn = document.getElementById('sensToggleFaceTrackBtn');
      if (ftBtn) {
        ftBtn.setAttribute('data-live', faceTrackerOn ? 'true' : 'false');
        ftBtn.textContent = faceTrackerOn ? 'Bám khuôn mặt: Bật' : 'Bám khuôn mặt: Tắt';
      }
      const ftSvg = document.getElementById('sensFaceTrackerSvg');
      if (ftSvg) ftSvg.innerHTML = renderFaceTrackerSvg(vision.pan, vision.tilt, vision.face_detected, faceTrackerOn);
      const visMeta = document.getElementById('sensVisionMetaVal');
      if (visMeta && !testCamStream) {
        const stLabel = vision.face_detected ? 'Đã khóa khuôn mặt' : (faceTrackerOn ? 'Đang quét' : 'Chế độ chờ');
        visMeta.innerHTML =
          '<span>Pan ' + Math.round(Number(vision.pan || 90)) + '° · Tilt ' + Math.round(Number(vision.tilt || 85)) + '°</span>' +
          '<span>' + escHtml(stLabel) + '</span>';
      }
      const gzImg = document.getElementById('sensGazeboCamImg');
      const camEmpty = document.getElementById('sensCamEmpty');
      if (!testCamStream && gzImg) {
        if (vision.sim3d_cam_ready) {
          gzImg.onerror = function () {
            gzImg.hidden = true;
            if (camEmpty && !testCamStream) camEmpty.hidden = false;
          };
          gzImg.src = '/api/robot/sim3d/camera.jpg?t=' + Date.now();
          gzImg.hidden = false;
          if (camEmpty) camEmpty.hidden = true;
        } else {
          gzImg.hidden = true;
          if (camEmpty) camEmpty.hidden = false;
        }
      }

      // 9-Subsystem Capability Health Matrix (Balanced 3x3 Enterprise Card Grid)
      const bridgeInfo = document.getElementById('sensBridgeInfoVal');
      if (bridgeInfo) {
        bridgeInfo.textContent = bridge.ros2_bridge_active ? 'Kết nối ổn định' : 'Tự động kết nối';
        bridgeInfo.title = bridge.bridge_endpoint || 'ws://127.0.0.1:9090';
      }
      const capGrid = document.getElementById('sensCapabilitiesGrid');
      if (capGrid) {
        capGrid.innerHTML = capEntries.map(function (kv) {
          const k = kv[0];
          const info = kv[1] || {};
          const ok = Boolean(info.ready);
          return '<article class="lumi-sens-cap-card" role="listitem">' +
            '<div class="lumi-sens-cap-head">' +
              '<span class="lumi-sens-cap-name">' + escHtml(CAP_LABELS[k] || k) + '</span>' +
              '<span class="lumi-inline-status lumi-nowrap"><span class="lumi-status-dot ' +
                (ok ? 'is-safe' : 'is-warn') + '" aria-hidden="true"></span>' + (ok ? 'Sẵn sàng' : 'Chưa kết nối') + '</span>' +
            '</div>' +
            '<div class="lumi-sens-cap-detail">' + escHtml(info.detail || '') + '</div>' +
          '</article>';
        }).join('');
      }

      // Data Store Stats Grid & Recent Turns
      const dbMode = document.getElementById('sensDbModeVal');
      if (dbMode) {
        dbMode.textContent = 'Ổn định · ' + (ds.db_size_kb || 0) + ' KB';
        dbMode.title = 'Chế độ lưu trữ: ' + (ds.sqlite_journal_mode || 'WAL');
      }

      const dataGrid = document.getElementById('sensDataStatsGrid');
      if (dataGrid) {
        const tiles = [
          ['Tri thức cơ sở', String(ds.kb_csv_count || 0) + ' mục'],
          ['Tri thức đã học', String(ds.learned_count || 0) + ' mục'],
          ['Chờ duyệt huấn luyện', String(ds.pending_review_count || 0) + ' mục'],
          ['Tổng lượt hội thoại', String(ds.total_turns || 0) + ' lượt'],
          ['Tốc độ phản hồi TB', Math.round(ds.latency_p50_ms || 0) + ' / ' + Math.round(ds.latency_p95_ms || 0) + ' ms'],
          ['Hàng đợi đồng bộ', String(ds.outbox_pending || 0) + ' bản ghi']
        ];
        dataGrid.innerHTML = tiles.map(function (t) {
          return '<div class="lumi-sens-data-tile"><span class="lumi-sens-data-k">' + escHtml(t[0]) +
            '</span><span class="lumi-sens-data-v lumi-mono">' + escHtml(t[1]) + '</span></div>';
        }).join('');
      }

      const turnsBody = document.getElementById('sensRecentTurnsBody');
      if (turnsBody) {
        const recent = Array.isArray(ds.recent_turns) ? ds.recent_turns.slice().reverse() : [];
        if (!recent.length) {
          turnsBody.innerHTML = '<tr><td colspan="4" class="lumi-text-muted">Chưa có lượt hội thoại đo lường trong phiên này.</td></tr>';
        } else {
          turnsBody.innerHTML = recent.slice(0, 8).map(function (tr) {
            const lat = Number(tr.total_ms || tr.latency_ms || 0);
            return '<tr>' +
              '<td class="lumi-mono lumi-col-nowrap">' + escHtml(String(tr.lang || 'vi').toUpperCase()) + '</td>' +
              '<td class="lumi-col-nowrap">' + escHtml(formatTurnSource(tr.source)) + '</td>' +
              '<td class="lumi-mono lumi-col-nowrap">' + Math.round(lat) + ' ms</td>' +
              '<td class="lumi-col-desc">' + escHtml(String(tr.user_text || tr.question || tr.reply || '--').slice(0, 80)) + '</td>' +
            '</tr>';
          }).join('');
        }
      }
    }

    function pushAcousticTelemetry(info) {
      if (!info) return;
      const rms = Number(info.rms || 0);
      const db = rms > 0.0001 ? Math.max(-60, Math.round(20 * Math.log10(rms))) : -60;
      const cls = info.sourceClass || 'SILENCE';
      const kpiAudio = document.getElementById('sensKpiAudio');
      const kpiSub = document.getElementById('sensKpiAudioSub');
      if (kpiAudio) kpiAudio.textContent = db + ' dB';
      if (kpiSub) kpiSub.textContent = ACOUSTIC_LABELS[cls] || cls;

      const badge = document.getElementById('sensAcousticClassBadge');
      if (badge) {
        badge.setAttribute('data-cls', cls);
        badge.textContent = ACOUSTIC_LABELS[cls] || cls;
      }
      const setTxt = function (id, val) {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      };
      setTxt('sensAudioRmsVal', rms.toFixed(3));
      setTxt('sensAudioVocalVal', Math.round(Number(info.vocalRatio || 0) * 100) + '%');
      setTxt('sensAudioBassVal', Math.round(Number(info.bassRatio || 0) * 100) + '%');
      setTxt('sensAudioSnrVal', Number(info.snrRatio || 1).toFixed(1) + 'x');
      setTxt('sensAudioBlockedVal', String(info.musicBlockedCount || 0));
    }

    function tickAudioSpectrum() {
      if (activeView !== 'sensors') return;
      const box = document.getElementById('sensAudioSpectrumSvg');
      if (!box) return;
      const fsm = getFsm();
      const bands = new Array(16).fill(5);
      let cls = (fsm && fsm.lastAcousticClass) || 'SILENCE';
      if (fsm && fsm._analyser) {
        try {
          const bins = new Uint8Array(fsm._analyser.frequencyBinCount);
          fsm._analyser.getByteFrequencyData(bins);
          const usable = Math.min(bins.length, 256);
          const step = Math.max(1, Math.floor(usable / 16));
          for (let b = 0; b < 16; b++) {
            let sum = 0;
            for (let j = 0; j < step; j++) sum += bins[b * step + j] || 0;
            bands[b] = Math.round(((sum / step) / 255) * 100);
          }
        } catch (_e) {}
      }
      box.innerHTML = renderAudioSpectrumSvg(bands, cls);
    }

    async function refreshMicDevices() {
      const sel = document.getElementById('sensMicSelect');
      const fsm = getFsm();
      if (!sel || !fsm || typeof fsm.listAudioInputDevices !== 'function') return;
      const devs = await fsm.listAudioInputDevices();
      const cur = (fsm.tuning && fsm.tuning.mic_device_id) || '';
      sel.innerHTML = '<option value="">Micro mặc định hệ thống</option>' + devs.map(function (d) {
        const tag = d.isLoopback ? ' [Âm thanh hệ thống]' : '';
        return '<option value="' + escHtml(d.deviceId) + '"' + (d.deviceId === cur ? ' selected' : '') + '>' +
          escHtml(d.label + tag) + '</option>';
      }).join('');
    }

    async function refreshSensorsNow() {
      const res = await apiJson('/api/sensors/snapshot');
      if (res && res.ok && res.data) {
        renderSnapshot(res.data);
      }
    }

    /* ========================================================================
       ACTIVITY & SESSION HISTORY FULL-CANVAS VIEW
       ======================================================================== */
    function renderActivityTable() {
      const body = document.getElementById('actFullTableBody');
      const cntEl = document.getElementById('actFilterCountLabel');
      if (!body) return;
      const q = activitySearchQuery.trim().toLowerCase();
      const filtered = lastActivities.filter(function (it) {
        if (activityCatFilter && String(it.category || '').toLowerCase() !== activityCatFilter) return false;
        if (q) {
          const hay = (String(it.message || '') + ' ' + String(it.category || '') + ' ' + String(it.status || '')).toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
      if (cntEl) cntEl.textContent = filtered.length + ' mục';
      if (!filtered.length) {
        body.innerHTML = '<tr><td colspan="4" class="lumi-text-muted">Không có sự kiện nào khớp bộ lọc hiện tại.</td></tr>';
        return;
      }
      body.innerHTML = filtered.slice(0, 80).map(function (it) {
        const st = it.status === 'danger' ? 'danger' : (it.status === 'warn' ? 'warn' : 'safe');
        const stTxt = st === 'danger' ? 'Cảnh báo cao' : (st === 'warn' ? 'Chú ý' : 'Thành công');
        const catKey = String(it.category || 'system').toLowerCase();
        return '<tr>' +
          '<td class="lumi-mono lumi-col-nowrap">' + escHtml(it.time_str || '--:--:--') + '</td>' +
          '<td class="lumi-col-nowrap">' + escHtml(CAT_LABELS[catKey] || it.category || 'Hệ thống') + '</td>' +
          '<td class="lumi-col-desc">' + escHtml(it.message || '') + '</td>' +
          '<td class="lumi-col-nowrap"><span class="lumi-inline-status"><span class="lumi-status-dot is-' + st + '" aria-hidden="true"></span>' + stTxt + '</span></td>' +
        '</tr>';
      }).join('');
    }

    function renderSavedSessionsList() {
      const wrap = document.getElementById('actSavedSessionsList');
      const kpiSess = document.getElementById('actKpiSessions');
      const list = loadSessionHistory();
      if (kpiSess) kpiSess.textContent = String(list.length);
      if (!wrap) return;
      if (!list.length) {
        wrap.innerHTML = '<div class="lumi-notice">Chưa có phiên hội thoại nào được lưu trên trình duyệt này. Hãy đặt câu hỏi ở tab Hội thoại AI để hệ thống tự động lưu.</div>';
        return;
      }
      wrap.innerHTML = '';
      list.forEach(function (item) {
        const card = document.createElement('div');
        card.className = 'lumi-dir-card';
        card.innerHTML =
          '<div class="lumi-dir-name">' + escHtml(item.title || 'Phiên hội thoại') + '</div>' +
          '<div class="lumi-dir-meta">' + escHtml(String(item.lang || 'vi').toUpperCase()) + ' | ' +
          escHtml(item.turnCount || 0) + ' lượt | ' + escHtml(item.updatedAt || '') + '</div>';
        const acts = document.createElement('div');
        acts.className = 'lumi-dir-actions';
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'lumi-btn lumi-btn-sm';
        btn.textContent = 'Mở lại phiên';
        btn.addEventListener('click', function () {
          restoreSessionItem(item);
        });
        acts.appendChild(btn);
        card.appendChild(acts);
        wrap.appendChild(card);
      });
    }

    async function refreshActivityNow() {
      const [actRes, statRes] = await Promise.all([
        apiJson('/api/activity?limit=120'),
        apiJson('/api/system_stats')
      ]);
      if (actRes && actRes.ok && actRes.data) {
        lastActivities = Array.isArray(actRes.data.items) ? actRes.data.items : [];
      }
      const kpiTot = document.getElementById('actKpiTotal');
      if (kpiTot) kpiTot.textContent = String(lastActivities.length);
      if (statRes && statRes.ok && statRes.data) {
        const d = statRes.data;
        const kt = document.getElementById('actKpiTurns');
        const kl = document.getElementById('actKpiLatency');
        if (kt) kt.textContent = String(d.total_turns || 0);
        if (kl) kl.textContent = Math.round(d.latency_p50_ms || 0) + ' / ' + Math.round(d.latency_p95_ms || 0) + ' ms';
      }
      renderActivityTable();
      renderSavedSessionsList();
    }

    /* ========================================================================
       CAMPUS DIRECTORY & 3D LANDMARKS FULL-CANVAS VIEW
       ======================================================================== */
    function renderDirectoryGrid() {
      const grid = document.getElementById('dirPageGrid');
      const badge = document.getElementById('dirTotalBadge');
      if (!grid) return;
      const lang = getActiveLang();
      const q = dirSearchQuery.trim().toLowerCase();
      const filtered = dirDestinations.filter(function (d) {
        if (dirCatFilter !== 'all' && classifyDirectoryCategory(d) !== dirCatFilter) return false;
        if (q) {
          const hay = (d.name + ' ' + d.building + ' ' + (d.desc || '') + ' ' + (d.aliases || []).join(' ')).toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
      if (badge) badge.textContent = filtered.length + ' địa điểm';
      if (!filtered.length) {
        grid.innerHTML = '<div class="lumi-notice">Không tìm thấy phòng ban hoặc địa điểm phù hợp.</div>';
        return;
      }
      grid.innerHTML = '';
      filtered.forEach(function (d) {
        const card = document.createElement('article');
        card.className = 'lumi-dir-page-card';
        const descText = (d.translations && d.translations[lang]) || d.desc || '';
        card.innerHTML =
          '<div class="lumi-dir-page-head">' +
            '<div class="lumi-dir-page-title">' + escHtml(d.name) + '</div>' +
            '<span class="lumi-dir-page-coord lumi-mono">(' + Number(d.x || 0).toFixed(1) + ', ' + Number(d.y || 0).toFixed(1) + ')</span>' +
          '</div>' +
          '<div class="lumi-dir-page-meta">' + escHtml(d.building || 'Khuôn viên HPC') + ' · ' + escHtml(d.hours || '07:30 - 17:00') + '</div>' +
          '<div class="lumi-dir-page-desc">' + escHtml(descText) + '</div>';

        const acts = document.createElement('div');
        acts.className = 'lumi-dir-page-actions';

        const askBtn = document.createElement('button');
        askBtn.type = 'button';
        askBtn.className = 'lumi-btn lumi-btn-sm';
        askBtn.textContent = 'Hỏi Lumi chi tiết';
        askBtn.addEventListener('click', function () {
          setActiveWorkspaceView('dialogue');
          submitManualText(d.name + ' ở đâu và giờ làm việc thế nào?');
        });

        const navBtn = document.createElement('button');
        navBtn.type = 'button';
        navBtn.className = 'lumi-btn lumi-btn-sm lumi-btn-ghost';
        navBtn.textContent = 'Dẫn đường Gazebo 3D';
        navBtn.addEventListener('click', async function () {
          const res = await apiJson('/api/robot/move', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: 'nav_goal', id: d.id, name: d.name, x: d.x, y: d.y })
          });
          if (res && res.ok) {
            showToast(res.data && res.data.dispatched
              ? ('Đã gửi lệnh dẫn đường Gazebo 3D tới: ' + d.name)
              : ('Đã ghi nhận mục tiêu ' + d.name + ' (hãy mở Gazebo 3D để robot di chuyển).'));
            setActiveWorkspaceView('robotics');
          }
        });

        acts.appendChild(askBtn);
        acts.appendChild(navBtn);
        card.appendChild(acts);
        grid.appendChild(card);
      });
    }

    async function refreshDirectoryNow() {
      const res = await apiJson('/api/robot/nav_destinations?lang=' + encodeURIComponent(getActiveLang()));
      if (res && res.ok && Array.isArray(res.data.destinations)) {
        dirDestinations = res.data.destinations;
      }
      renderDirectoryGrid();
    }

    function stopTestCamera() {
      if (testCamStream) {
        try { testCamStream.getTracks().forEach(function (t) { t.stop(); }); } catch (_e) {}
        testCamStream = null;
      }
      const vid = document.getElementById('sensCamVideo');
      const btn = document.getElementById('sensToggleCamBtn');
      const emp = document.getElementById('sensCamEmpty');
      const resBox = document.getElementById('sensCamResult');
      if (vid) {
        vid.srcObject = null;
        vid.hidden = true;
      }
      if (btn) btn.textContent = 'Mở Camera kiểm tra';
      if (emp) emp.hidden = false;
      if (resBox) {
        resBox.hidden = true;
        resBox.textContent = '';
      }
    }

    async function startTestCamera() {
      if (testCamStream) return true;
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        showToast('Trình duyệt không hỗ trợ truy cập Camera trực tiếp.');
        return false;
      }
      try {
        testCamStream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 360 }, audio: false });
        const vid = document.getElementById('sensCamVideo');
        const gzImg = document.getElementById('sensGazeboCamImg');
        const emp = document.getElementById('sensCamEmpty');
        const btn = document.getElementById('sensToggleCamBtn');
        const visMeta = document.getElementById('sensVisionMetaVal');
        if (gzImg) gzImg.hidden = true;
        if (emp) emp.hidden = true;
        if (vid) {
          vid.srcObject = testCamStream;
          vid.hidden = false;
          try { await vid.play(); } catch (_e) {}
        }
        if (btn) btn.textContent = 'Tắt Camera';
        if (visMeta) {
          visMeta.innerHTML = '<span>Camera trực tiếp: Đang bật</span><span>Sẵn sàng đếm người và hỏi đáp AI</span>';
        }
        showToast('Đã mở Camera kiểm tra thị giác trực tiếp. Bạn có thể hỏi ngay mà không cần chuyển màn hình.');
        return true;
      } catch (_e) {
        showToast('Không thể mở Camera (chưa cấp quyền hoặc chưa gắn webcam).');
        return false;
      }
    }

    function captureTestCameraFrame() {
      const vid = document.getElementById('sensCamVideo');
      if (!vid || vid.hidden || !vid.srcObject || vid.readyState < 2 || !vid.videoWidth) return null;
      const canvas = document.createElement('canvas');
      canvas.width = vid.videoWidth || 640;
      canvas.height = vid.videoHeight || 360;
      const ctx = canvas.getContext('2d');
      if (!ctx) return null;
      ctx.drawImage(vid, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL('image/jpeg', 0.85);
    }

    async function analyzeTestCameraNow(promptText) {
      const resBox = document.getElementById('sensCamResult');
      const askBtn = document.getElementById('sensCamAskBtn');
      const visMeta = document.getElementById('sensVisionMetaVal');
      const started = await startTestCamera();
      if (!started) return;

      const vid = document.getElementById('sensCamVideo');
      let frame = captureTestCameraFrame();
      if (!frame && vid) {
        for (let i = 0; i < 10; i++) {
          await new Promise(function (r) { setTimeout(r, 120); });
          frame = captureTestCameraFrame();
          if (frame) break;
        }
      }
      if (!frame) {
        showToast('Camera đang khởi động khung hình, vui lòng thử lại sau 1 giây.');
        return;
      }

      if (askBtn) {
        askBtn.disabled = true;
        askBtn.textContent = 'Đang phân tích...';
      }
      if (resBox) {
        resBox.hidden = false;
        resBox.textContent = 'Đang thu khung hình Camera và phân tích số người...';
      }
      try {
        const res = await apiJson('/api/vision/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            text: promptText || 'Trong camera hiện có mấy người và vị trí ở đâu?',
            image: frame,
            lang: getActiveLang(),
            session_id: 'sensors_cam_probe'
          })
        });
        const data = (res && res.data) || {};
        const cv = data.cv_telemetry || (data.vision && data.vision.telemetry) || null;
        const reply = data.display_text || data.text || data.error || 'Chưa nhận được phản hồi phân tích thị giác.';
        if (visMeta && cv) {
          const pCount = Number(cv.people_count || cv.entity_count || 0);
          visMeta.innerHTML =
            '<span>Camera trực tiếp · ' + escHtml(String(cv.resolution || '640x360')) + '</span>' +
            '<span>OpenCV: ' + pCount + ' người · ' + escHtml(String(cv.brightness || 0)) + '/255</span>';
        }
        if (resBox) {
          resBox.hidden = false;
          resBox.textContent = reply;
        }
      } catch (_e) {
        if (resBox) {
          resBox.hidden = false;
          resBox.textContent = 'Lỗi kết nối phân tích Camera.';
        }
      } finally {
        if (askBtn) {
          askBtn.disabled = false;
          askBtn.textContent = 'Đếm người (AI)';
        }
      }
    }

    function wireControls() {
      const bind = function (id, evt, fn) {
        const el = document.getElementById(id);
        if (el) el.addEventListener(evt, fn);
      };

      bind('sensBreadHomeBtn', 'click', function () {
        setActiveWorkspaceView('overview');
      });
      bind('sensRefreshBtn', 'click', function () {
        refreshSensorsNow();
        refreshMicDevices();
        showToast('Đã làm mới toàn bộ dữ liệu cảm biến và phần cứng.');
      });
      bind('sensExportJsonBtn', 'click', function () {
        downloadJsonFile('lumi_sensors_telemetry_' + Date.now() + '.json', lastSnapshot || {});
        showToast('Đã xuất tệp JSON dữ liệu cảm biến.');
      });

      bind('sensSafeDistInput', 'input', function (e) {
        const lbl = document.getElementById('sensSafeDistVal');
        if (lbl) lbl.textContent = Number(e.target.value).toFixed(2) + 'm';
      });
      bind('sensStopDistInput', 'input', function (e) {
        const lbl = document.getElementById('sensStopDistVal');
        if (lbl) lbl.textContent = Number(e.target.value).toFixed(2) + 'm';
      });
      bind('sensApplyArbiterBtn', 'click', async function () {
        const safeV = Number((document.getElementById('sensSafeDistInput') || {}).value || 0.65);
        const stopV = Number((document.getElementById('sensStopDistInput') || {}).value || 0.35);
        const res = await apiJson('/api/sensors/arbiter', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ safe_distance: safeV, stop_distance: stopV })
        });
        if (res && res.ok) {
          showToast('Đã áp dụng ngưỡng an toàn LiDAR mới thành công.');
          refreshSensorsNow();
        } else {
          showToast('Không thể cập nhật ngưỡng LiDAR.');
        }
      });

      bind('sensRefreshMicBtn', 'click', function () {
        refreshMicDevices();
        showToast('Đã quét lại danh sách thiết bị Micro.');
      });
      bind('sensMicSelect', 'change', async function (e) {
        const fsm = getFsm();
        if (fsm && typeof fsm.setMicDevice === 'function') {
          await fsm.setMicDevice(e.target.value || '');
          localStorage.setItem('lumi_mic_device_id', e.target.value || '');
          showToast('Đã chuyển thiết bị Micro đầu vào.');
        }
      });
      bind('sensToggleMicTestBtn', 'click', async function () {
        const fsm = getFsm();
        if (!fsm) return;
        const btn = document.getElementById('sensToggleMicTestBtn');
        if (fsm.state === 'LISTENING') {
          fsm.pauseListening();
          if (btn) btn.textContent = 'Bật đo Micro';
          showToast('Đã tạm dừng thu âm kiểm tra Micro.');
        } else {
          const ok = await fsm.resumeListening();
          if (ok) {
            if (btn) btn.textContent = 'Tắt đo Micro';
            refreshMicDevices();
            showToast('Đang thu phổ tần âm thanh trực tiếp từ Micro.');
          }
        }
      });

      bind('sensToggleCamBtn', 'click', async function () {
        if (testCamStream) {
          stopTestCamera();
          return;
        }
        await startTestCamera();
      });

      bind('sensCamAskBtn', 'click', async function () {
        await analyzeTestCameraNow('Trong camera hiện có mấy người và họ đang ở vị trí nào?');
      });

      bind('sensToggleFaceTrackBtn', 'click', async function () {
        const next = !faceTrackerOn;
        const res = await apiJson('/api/robot/face_tracker', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ enabled: next })
        });
        if (res && res.ok) {
          faceTrackerOn = next;
          showToast(next ? 'Đã bật chế độ bám khuôn mặt Face Tracker.' : 'Đã tắt Face Tracker.');
          refreshSensorsNow();
        }
      });

      // Activity Center controls
      bind('actRefreshBtn', 'click', function () {
        refreshActivityNow();
        showToast('Đã làm mới nhật ký hoạt động.');
      });
      bind('actExportJsonBtn', 'click', function () {
        downloadJsonFile('lumi_activity_logs_' + Date.now() + '.json', {
          exported_at: new Date().toISOString(),
          events: lastActivities,
          saved_sessions: loadSessionHistory()
        });
        showToast('Đã xuất tệp JSON nhật ký hoạt động.');
      });
      bind('actSearchInput', 'input', function (e) {
        activitySearchQuery = e.target.value || '';
        renderActivityTable();
      });
      document.querySelectorAll('[data-act-cat]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          activityCatFilter = btn.getAttribute('data-act-cat') || '';
          document.querySelectorAll('[data-act-cat]').forEach(function (b) {
            b.classList.toggle('is-active', b === btn);
          });
          renderActivityTable();
        });
      });
      bind('actClearSessionsBtn', 'click', function () {
        clearSavedSessions();
        renderSavedSessionsList();
        showToast('Đã xóa toàn bộ phiên hội thoại cục bộ.');
      });

      // Directory Center controls
      bind('dirOpenGazeboBtn', 'click', function () { setActiveWorkspaceView('robotics'); });
      bind('dirPageSearchInput', 'input', function (e) {
        dirSearchQuery = e.target.value || '';
        renderDirectoryGrid();
      });
      document.querySelectorAll('[data-dir-cat]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          dirCatFilter = btn.getAttribute('data-dir-cat') || 'all';
          document.querySelectorAll('[data-dir-cat]').forEach(function (b) {
            b.classList.toggle('is-active', b === btn);
          });
          renderDirectoryGrid();
        });
      });
    }

    function onViewChanged(viewName) {
      activeView = viewName || 'overview';
      if (pollTimer) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
      if (spectrumTimer) {
        clearInterval(spectrumTimer);
        spectrumTimer = null;
      }
      if (activeView !== 'sensors') {
        stopTestCamera();
      }
      if (activeView === 'sensors') {
        refreshSensorsNow();
        refreshMicDevices();
        tickAudioSpectrum();
        pollTimer = setInterval(refreshSensorsNow, 2500);
        spectrumTimer = setInterval(tickAudioSpectrum, 160);
      } else if (activeView === 'activity') {
        refreshActivityNow();
        pollTimer = setInterval(refreshActivityNow, 4000);
      } else if (activeView === 'directory') {
        refreshDirectoryNow();
      }
    }

    function start() {
      wireControls();
      // Initial light probe so sidebar badge shows real ready/total sensor count right away
      refreshSensorsNow();
    }

    return {
      start: start,
      onViewChanged: onViewChanged,
      pushAcousticTelemetry: pushAcousticTelemetry,
      refreshSensorsNow: refreshSensorsNow,
      refreshActivityNow: refreshActivityNow,
      refreshDirectoryNow: refreshDirectoryNow
    };
  }

  return {
    createSensorsHub: createSensorsHub,
    renderAudioSpectrumSvg: renderAudioSpectrumSvg,
    renderFaceTrackerSvg: renderFaceTrackerSvg
  };
}));
