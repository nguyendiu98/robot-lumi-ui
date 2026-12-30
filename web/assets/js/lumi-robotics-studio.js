/**
 * web/assets/js/lumi-robotics-studio.js
 * Modular Robotics 3D Command Center, Real-Time SSE Telemetry Binder & Command Palette (v10.0).
 * Integrates LumiIcons, LumiCharts (SVG LiDAR Radar, 2D Map, Sparklines, 12-LED Ring) & LumiSSEModule.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory(root);
  } else {
    root.LumiRoboticsStudio = factory(root);
  }
}(typeof self !== 'undefined' ? self : this, function (root) {
  'use strict';

  const EXPRESSIONS_LIST = [
    ['NEUTRAL', 'Bình thường'], ['HAPPY', 'Vui vẻ'], ['EXCITED', 'Hào hứng'],
    ['GREETING', 'Vẫy tay'], ['LISTENING', 'Lắng nghe'], ['THINKING', 'Suy nghĩ'],
    ['SPEAKING', 'Đang nói'], ['SURPRISED', 'Ngạc nhiên'], ['CURIOUS', 'Tò mò'],
    ['WINK', 'Nháy mắt'], ['LOVE', 'Thân thiện'], ['SHY', 'Ngại ngùng'],
    ['SAD', 'Đồng cảm'], ['ANGRY', 'Nghiêm nghị'], ['SLEEPY', 'Tiết kiệm'],
    ['ALERT', 'Cảnh báo'], ['PROUD', 'Tự hào'], ['DANCING', 'Nhảy múa']
  ];

  const SMART_MODES_LIST = [
    ['CONCIERGE_GREET', 'Lễ tân Thông minh', 'Tự xoay nhìn và vẫy chào khách tiến gần < 2.5m'],
    ['SMART_EXPLORE', 'Thám hiểm Tự hành', 'Di chuyển khám phá sảnh, né vật cản bằng LiDAR 5 vùng'],
    ['GUIDED_TOUR', 'Hướng dẫn viên Toàn cảnh', 'Dẫn đoàn lần lượt đi qua tất cả điểm mốc trong thế giới 3D'],
    ['FOLLOW_PERSON', 'Bám theo & Hộ tống', 'Giữ khoảng cách lịch sự 1.25m bám theo khách phía trước'],
    ['SECURITY_PATROL', 'Tuần tra An ninh', 'Giám sát liên tục, phát hiện vật cản lạ chắn lối đi'],
    ['OBSTACLE_SHIELD', 'Khiên Tránh va chạm', 'Tốc độ êm, phanh sớm 0.90m cho khu vực đông người'],
    ['ECO_STANDBY', 'Tiết kiệm Pin', 'Nghỉ tĩnh lim dim, thức dậy ngay khi có giọng nói'],
    ['SHOWCASE_DEMO', 'Trình diễn Biểu cảm', 'Biểu diễn tuần tự bộ biểu cảm 3D phục vụ hội đồng']
  ];

  function escHtml(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function createStudio(ctx) {
    const apiJson = ctx.apiJson;
    const showToast = ctx.showToast || function () {};
    const setActiveWorkspaceView = ctx.setActiveWorkspaceView || function () {};
    const openConfigModal = ctx.openConfigModal || function () {};
    const openDrawer = ctx.openDrawer || function () {};
    const triggerEstop = ctx.triggerEstop || function () {};
    const applyThemeAndContrast = ctx.applyThemeAndContrast || function () {};
    const sceneManager = ctx.sceneManager || null;
    const submitManualText = ctx.submitManualText || function () {};
    const switchLang = ctx.switchLang || function () {};
    const onSystemStats = ctx.onSystemStats || function () {};
    const onActivityItem = ctx.onActivityItem || function () {};
    const onActivityInit = ctx.onActivityInit || function () {};
    const onReminderDue = ctx.onReminderDue || function () {};
    const getFsmState = ctx.getFsmState || function () { return 'LISTENING'; };

    const Icons = root.LumiIcons || { svg: function () { return ''; }, hydrateIcons: function () {} };
    const Charts = root.LumiCharts || null;
    const SSE = root.LumiSSEModule || null;

    let lastSim3d = null;
    let lastSparkHistory = [];
    let currentWorld = (sceneManager && sceneManager.getActiveScene && sceneManager.getActiveScene().id) || 'vietnam';
    let currentWorldName = (sceneManager && sceneManager.getActiveScene && sceneManager.getActiveScene().name) || '';
    let currentStations = [];
    let currentExpression = 'GREETING';
    let currentSmartMode = 'CONCIERGE_GREET';
    let driveDistanceM = 1.5;
    let keyboardDriveEnabled = false;
    let sseClient = null;
    let camRefreshTimer = null;
    let hwPollTimer = null;
    let cmdSelectedIndex = 0;
    let cmdFilteredItems = [];

    function renderOverviewSparklines(history) {
      if (!Charts) return;
      const list = Array.isArray(history) ? history : lastSparkHistory;
      if (list && list.length) lastSparkHistory = list.slice(-40);
      let cpuVals = lastSparkHistory.map(function (s) { return s.cpu; }).filter(function (v) { return typeof v === 'number'; });
      let ramVals = lastSparkHistory.map(function (s) { return s.ram; }).filter(function (v) { return typeof v === 'number'; });
      let latVals = lastSparkHistory.map(function (s) { return s.latency_ms; }).filter(function (v) { return typeof v === 'number'; });
      if (cpuVals.length === 1) cpuVals = [cpuVals[0], cpuVals[0]];
      if (ramVals.length === 1) ramVals = [ramVals[0], ramVals[0]];
      if (latVals.length === 1) latVals = [latVals[0], latVals[0]];

      const elCpu = document.getElementById('ovSparkCpu');
      const elRam = document.getElementById('ovSparkRam');
      const elLat = document.getElementById('ovSparkLatency');
      if (elCpu) elCpu.innerHTML = Charts.renderSparklineSvg(cpuVals, { width: 150, height: 34, min: 0, max: 100, color: 'var(--status-safe)' });
      if (elRam) elRam.innerHTML = Charts.renderSparklineSvg(ramVals, { width: 150, height: 34, min: 0, max: 100, color: 'var(--accent-primary)' });
      if (elLat) elLat.innerHTML = Charts.renderSparklineSvg(latVals, { width: 150, height: 34, min: 0, color: 'var(--status-warn)' });

      const latLabel = document.getElementById('ovLatencyLatestVal');
      if (latLabel) {
        latLabel.textContent = latVals.length ? (Math.round(latVals[latVals.length - 1]) + ' ms') : '-- ms';
      }
    }

    function renderOverviewMiniRadar(simSnap) {
      if (!Charts) return;
      const tel = (simSnap && simSnap.telemetry) || null;
      const miniRadarEl = document.getElementById('ovMiniRadarWrap');
      const miniLedEl = document.getElementById('ovMiniLedWrap');
      const miniMetaEl = document.getElementById('ovMiniRadarMeta');
      if (miniRadarEl) {
        miniRadarEl.innerHTML = Charts.renderLidarRadarSvg(tel, { size: 176, maxRange: 5.0 });
      }
      if (miniLedEl) {
        const expr = (tel && tel.expression) || currentExpression;
        miniLedEl.innerHTML = Charts.renderLedRingSvg(expr, getFsmState(), { size: 84 });
      }
      if (miniMetaEl) {
        if (simSnap && simSnap.running && tel) {
          const fm = tel.front_min != null ? Number(tel.front_min).toFixed(2) + 'm' : '--';
          const objs = Array.isArray(tel.detected_objects) ? tel.detected_objects.length : 0;
          miniMetaEl.textContent = 'Trực tuyến · Trước ' + fm + ' · ' + objs + ' vật thể · (' + Number(tel.x || 0).toFixed(1) + ', ' + Number(tel.y || 0).toFixed(1) + ')';
        } else {
          miniMetaEl.textContent = 'Chế độ chờ · Nhấn Mở trung tâm 3D để kết nối Gazebo Fortress';
        }
      }
    }

    function renderRoboticsStudioPanels(simSnap) {
      if (simSnap) {
        lastSim3d = simSnap;
        if (simSnap.world) currentWorld = simSnap.world;
        if (simSnap.world_name) currentWorldName = simSnap.world_name;
        if (Array.isArray(simSnap.stations) && simSnap.stations.length) currentStations = simSnap.stations;
        if (simSnap.telemetry && simSnap.telemetry.expression) currentExpression = simSnap.telemetry.expression;
        if (simSnap.telemetry && simSnap.telemetry.smart_mode) currentSmartMode = simSnap.telemetry.smart_mode;
      }

      const snap = lastSim3d || { running: false, telemetry: null, stations: currentStations, world: currentWorld };
      const tel = snap.telemetry || null;
      renderOverviewMiniRadar(snap);

      // Update world buttons active state & synced 3D scenic world label
      document.querySelectorAll('[data-studio-world]').forEach(function (btn) {
        btn.classList.toggle('is-active', btn.getAttribute('data-studio-world') === currentWorld);
      });
      const syncedPill = document.getElementById('studioSyncedScenePill');
      if (syncedPill) {
        const scObj = (root.LumiScenes && typeof root.LumiScenes.getScene === 'function')
          ? root.LumiScenes.SCENES.find(function (x) { return x.id === currentWorld; })
          : null;
        const label = currentWorldName || (scObj && scObj.name) || (currentWorld === 'hpc' ? 'Sảnh Trường HPC' : 'Di sản Việt Nam (Văn Miếu)');
        syncedPill.textContent = 'Cảnh 3D: ' + label;
        syncedPill.setAttribute('data-live', scObj ? 'true' : 'false');
      }

      // Live Status Strip & Standardized Bridge Endpoints
      const badge = document.getElementById('studioConnBadge');
      if (badge) {
        badge.setAttribute('data-live', snap.running ? 'true' : 'false');
        badge.textContent = snap.running
          ? 'Đang chạy 3D'
          : (snap.ros2_bridge_active ? 'Cầu nối 3D sẵn sàng' : 'Chờ mô phỏng 3D');
      }
      const bridgeBadge = document.getElementById('studioBridgeBadge');
      if (bridgeBadge) {
        const bOk = Boolean(snap.ros2_bridge_active);
        bridgeBadge.setAttribute('data-live', bOk ? 'true' : 'false');
        bridgeBadge.textContent = bOk ? 'Cầu nối 3D: Kết nối' : 'Cầu nối 3D: Chờ';
        bridgeBadge.title = snap.bridge_endpoint || 'ws://127.0.0.1:9090';
      }
      const fgBadge = document.getElementById('studioFoxgloveBadge');
      if (fgBadge) {
        const fOk = Boolean(snap.foxglove_bridge_active);
        fgBadge.setAttribute('data-live', fOk ? 'true' : 'false');
        fgBadge.textContent = fOk ? 'Trực quan 3D: Kết nối' : 'Trực quan 3D: Chờ';
        fgBadge.title = snap.foxglove_endpoint || 'ws://127.0.0.1:8765';
      }

      // Pose & LiDAR Metrics
      const setTxt = function (id, val) {
        const el = document.getElementById(id);
        if (el) el.textContent = val;
      };
      const alertLabels = {
        SAFE: 'An toàn',
        WARN: 'Cảnh báo',
        DANGER: 'Nguy hiểm',
        STOP: 'Dừng khẩn',
        STANDBY: 'Sẵn sàng'
      };
      if (tel) {
        setTxt('studioPoseVal', 'x ' + Number(tel.x || 0).toFixed(2) + 'm · y ' + Number(tel.y || 0).toFixed(2) + 'm · ' + Math.round(Number(tel.theta_deg || 0)) + '°');
        setTxt('studioVelVal', Number(tel.vx || 0).toFixed(2) + ' m/s · ' + Number(tel.wz || 0).toFixed(2) + ' rad/s');
        setTxt('studioFrontVal', tel.front_min != null ? Number(tel.front_min).toFixed(2) + ' m' : '--');
        setTxt('studioLeftVal', tel.left_min != null ? Number(tel.left_min).toFixed(2) + ' m' : '--');
        setTxt('studioRightVal', tel.right_min != null ? Number(tel.right_min).toFixed(2) + ' m' : '--');
        const alKey = String(tel.obstacle_alert || 'SAFE').toUpperCase();
        setTxt('studioAlertVal', alertLabels[alKey] || alKey);
        setTxt('studioSummaryVal', String(tel.front_summary || 'Lối đi phía trước thông thoáng.'));
      } else {
        setTxt('studioPoseVal', 'Chờ định vị');
        setTxt('studioVelVal', '0.00 m/s');
        setTxt('studioFrontVal', '--');
        setTxt('studioLeftVal', '--');
        setTxt('studioRightVal', '--');
        setTxt('studioAlertVal', 'Sẵn sàng');
        setTxt('studioSummaryVal', 'Nhấn Khởi chạy Gazebo 3D để đọc cảm biến LiDAR & Camera trực tiếp.');
      }

      // Radar, 2D Map & 12-LED Ring SVG Visualizations
      if (Charts) {
        const radarWrap = document.getElementById('studioRadarSvg');
        if (radarWrap) radarWrap.innerHTML = Charts.renderLidarRadarSvg(tel, { size: 256, maxRange: 5.0 });

        const mapWrap = document.getElementById('studioMapSvg');
        if (mapWrap) mapWrap.innerHTML = Charts.renderStationMapSvg(tel, currentStations, { width: 320, height: 224 });

        const ledWrap = document.getElementById('studioLedRingSvg');
        if (ledWrap) ledWrap.innerHTML = Charts.renderLedRingSvg(currentExpression, getFsmState(), { size: 96 });
      }

      // Waypoint Quick-Navigate Chips
      const wpWrap = document.getElementById('studioStationList');
      if (wpWrap && currentStations.length) {
        wpWrap.innerHTML = currentStations.map(function (st) {
          return (
            '<button type="button" class="lumi-station-pill" data-nav-id="' + escHtml(st.id) + '" ' +
            'data-nav-name="' + escHtml(st.name) + '" data-nav-x="' + st.x + '" data-nav-y="' + st.y + '">' +
            '<span>' + escHtml(st.name) + '</span>' +
            '<span class="lumi-mono lumi-text-muted">(' + Number(st.x).toFixed(1) + ', ' + Number(st.y).toFixed(1) + ')</span>' +
            '</button>'
          );
        }).join('');
        wpWrap.querySelectorAll('.lumi-station-pill').forEach(function (btn) {
          btn.addEventListener('click', async function () {
            const payload = {
              action: 'nav_goal',
              id: btn.getAttribute('data-nav-id'),
              name: btn.getAttribute('data-nav-name'),
              x: Number(btn.getAttribute('data-nav-x')),
              y: Number(btn.getAttribute('data-nav-y'))
            };
            const r = await apiJson('/api/robot/move', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify(payload)
            });
            showToast((r.data && r.data.active_tour && r.data.active_tour.message) || ('Đã gửi mục tiêu: ' + payload.name));
          });
        });
      }

      // Detected Objects Table
      const objBody = document.getElementById('studioObjectsBody');
      if (objBody) {
        const objs = (tel && Array.isArray(tel.detected_objects)) ? tel.detected_objects : [];
        if (!objs.length) {
          objBody.innerHTML = '<tr><td colspan="4" class="lumi-text-muted">Chưa phát hiện vật thể gần trong vùng quét cảm biến.</td></tr>';
        } else {
          objBody.innerHTML = objs.slice(0, 6).map(function (o) {
            const cls = o.danger === 'DANGER' ? 'is-danger' : (o.danger === 'CAUTION' ? 'is-warn' : 'is-safe');
            return (
              '<tr>' +
                '<td><strong>' + escHtml(o.name_vi || o.id) + '</strong></td>' +
                '<td class="lumi-mono">' + escHtml(o.category || 'OBJECT') + '</td>' +
                '<td class="lumi-mono">' + Number(o.distance_m || 0).toFixed(2) + ' m</td>' +
                '<td><span class="lumi-inline-status"><span class="lumi-status-dot ' + cls + '"></span>' + escHtml(o.direction_vi || o.danger || 'SAFE') + '</span></td>' +
              '</tr>'
            );
          }).join('');
        }
      }

      // Active highlight on Expression & Smart Mode pills
      document.querySelectorAll('[data-studio-expr]').forEach(function (btn) {
        btn.classList.toggle('is-active', btn.getAttribute('data-studio-expr') === currentExpression);
      });
      document.querySelectorAll('[data-studio-mode]').forEach(function (btn) {
        btn.classList.toggle('is-active', btn.getAttribute('data-studio-mode') === currentSmartMode);
      });

      // Live Camera Frame (only refresh if camera_available and robotics view is open)
      const camImg = document.getElementById('studioCamImg');
      const camEmpty = document.getElementById('studioCamEmpty');
      if (camImg && camEmpty) {
        if (snap.running && snap.camera_available) {
          camImg.onerror = function () {
            camImg.hidden = true;
            camEmpty.hidden = false;
          };
          camImg.hidden = false;
          camEmpty.hidden = true;
          camImg.src = '/api/robot/sim3d/camera.jpg?t=' + Date.now();
        } else {
          camImg.hidden = true;
          camEmpty.hidden = false;
        }
      }

      renderOverviewMiniRadar(snap);
    }

    async function sendMove(action) {
      const r = await apiJson('/api/robot/move', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: action, distance_m: driveDistanceM, duration_s: 2.5 })
      });
      if (r.ok) {
        showToast((r.data && r.data.message) || ('Đã gửi lệnh ' + action));
      } else {
        showToast((r.data && r.data.error && r.data.error.message) || 'Không thể gửi lệnh di chuyển.');
      }
    }

    function populateStaticGrids() {
      const exprGrid = document.getElementById('studioExprGrid');
      if (exprGrid && !exprGrid.children.length) {
        exprGrid.innerHTML = EXPRESSIONS_LIST.map(function (pair) {
          return '<button type="button" class="lumi-chip-btn" data-studio-expr="' + pair[0] + '">' + escHtml(pair[1]) + '</button>';
        }).join('');
        exprGrid.querySelectorAll('[data-studio-expr]').forEach(function (btn) {
          btn.addEventListener('click', async function () {
            const expr = btn.getAttribute('data-studio-expr');
            currentExpression = expr;
            renderRoboticsStudioPanels(null);
            const r = await apiJson('/api/robot/expression', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ expression: expr, duration_s: 8.0 })
            });
            showToast((r.data && r.data.message) || ('Biểu cảm: ' + expr));
          });
        });
      }

      const modeGrid = document.getElementById('studioSmartModeGrid');
      if (modeGrid && !modeGrid.children.length) {
        modeGrid.innerHTML = SMART_MODES_LIST.map(function (item) {
          return (
            '<button type="button" class="lumi-mode-card-btn" data-studio-mode="' + item[0] + '">' +
              '<span class="lumi-mode-card-title">' + escHtml(item[1]) + '</span>' +
              '<span class="lumi-mode-card-desc">' + escHtml(item[2]) + '</span>' +
            '</button>'
          );
        }).join('');
        modeGrid.querySelectorAll('[data-studio-mode]').forEach(function (btn) {
          btn.addEventListener('click', async function () {
            const modeId = btn.getAttribute('data-studio-mode');
            currentSmartMode = modeId;
            renderRoboticsStudioPanels(null);
            const r = await apiJson('/api/robot/mode', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ mode: modeId })
            });
            showToast((r.data && r.data.message) || ('Chế độ: ' + modeId));
          });
        });
      }
    }

    function wireRoboticsStudioControls() {
      populateStaticGrids();

      document.querySelectorAll('[data-studio-move]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          sendMove(btn.getAttribute('data-studio-move'));
        });
      });

      document.querySelectorAll('[data-studio-dist]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          driveDistanceM = Number(btn.getAttribute('data-studio-dist')) || 1.5;
          document.querySelectorAll('[data-studio-dist]').forEach(function (b) {
            b.classList.toggle('is-active', b === btn);
          });
        });
      });

      document.querySelectorAll('[data-studio-world]').forEach(function (btn) {
        btn.addEventListener('click', async function () {
          const w = btn.getAttribute('data-studio-world');
          const r = await apiJson('/api/robot/sim3d/world', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ world: w, relaunch: Boolean(lastSim3d && lastSim3d.running) })
          });
          if (r.ok && r.data) {
            currentWorld = r.data.world || w;
            if (r.data.world_name) currentWorldName = r.data.world_name;
            if (Array.isArray(r.data.stations)) currentStations = r.data.stations;
            renderRoboticsStudioPanels(null);
            showToast(r.data.message || ('Đã chọn thế giới 3D: ' + (currentWorldName || w)));
          }
        });
      });

      const bindId = function (id, fn) {
        const el = document.getElementById(id);
        if (el) el.addEventListener('click', fn);
      };

      bindId('studioLaunchGazeboBtn', async function () {
        const r = await apiJson('/api/robot/sim3d/launch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ engine: 'gazebo', world: currentWorld })
        });
        showToast((r.data && r.data.message) || 'Đang khởi chạy Gazebo Fortress 3D...');
        setTimeout(refreshSim3dNow, 3000);
      });

      bindId('studioGuidedTourBtn', async function () {
        const r = await apiJson('/api/robot/nav_tour', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ world: currentWorld })
        });
        if (r.ok) {
          showToast('Đã khởi động Guided Tour (' + currentWorld.toUpperCase() + ').');
        } else {
          showToast((r.data && r.data.error && r.data.error.message) || 'Không thể chạy Guided Tour.');
        }
      });

      bindId('studioWasdToggleBtn', function () {
        keyboardDriveEnabled = !keyboardDriveEnabled;
        const btn = document.getElementById('studioWasdToggleBtn');
        if (btn) {
          btn.setAttribute('aria-pressed', keyboardDriveEnabled ? 'true' : 'false');
          btn.textContent = keyboardDriveEnabled ? 'Lái WASD: Đang bật' : 'Bật lái WASD';
        }
        showToast(keyboardDriveEnabled ? 'Đã bật điều khiển bàn phím W/A/S/D + Space.' : 'Đã tắt điều khiển bàn phím WASD.');
      });

      bindId('studioEstopBtn', triggerEstop);
      wireRealRos2HardwarePanel();

      // Keyboard WASD teleop listener (only when enabled & not typing in an input)
      document.addEventListener('keydown', function (e) {
        if (!keyboardDriveEnabled) return;
        const tag = (document.activeElement && document.activeElement.tagName || '').toLowerCase();
        if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
        if (document.documentElement.getAttribute('data-view') !== 'robotics') return;
        const k = String(e.key || '').toLowerCase();
        if (k === 'w' || k === 'arrowup') { e.preventDefault(); sendMove('forward'); }
        else if (k === 's' || k === 'arrowdown') { e.preventDefault(); sendMove('backward'); }
        else if (k === 'a' || k === 'arrowleft') { e.preventDefault(); sendMove('left'); }
        else if (k === 'd' || k === 'arrowright') { e.preventDefault(); sendMove('right'); }
        else if (k === ' ') { e.preventDefault(); sendMove('stop'); }
      });
    }

    /* ========================================================================
       COMMAND PALETTE (Ctrl+K / Cmd+K)
       ======================================================================== */
    function buildCommandItems() {
      const items = [
        { id: 'v_overview', group: 'Điều hướng', title: 'Bảng điều khiển Tổng quan', hint: 'Chỉ số trực tiếp, Trạng thái Robot, Nhiệm vụ & Thuật toán', icon: 'overview', run: function () { setActiveWorkspaceView('overview'); } },
        { id: 'v_dialogue', group: 'Điều hướng', title: 'Hội thoại AI Trực tiếp', hint: 'Giọng nói 5 ngôn ngữ & Trò chuyện trực tuyến', icon: 'dialogue', run: function () { setActiveWorkspaceView('dialogue'); } },
        { id: 'v_robotics', group: 'Điều hướng', title: 'Điều khiển Gazebo Fortress 3D', hint: 'LiDAR 360°, Bản đồ 2D, Lái WASD, 18 Biểu cảm', icon: 'robot', run: function () { setActiveWorkspaceView('robotics'); } },
        { id: 'v_sensors', group: 'Điều hướng', title: 'Trung tâm Cảm biến & Dữ liệu', hint: 'LiDAR 5 vùng, Phổ âm thanh Micro, CPU/RAM & Kho tri thức', icon: 'radar', run: function () { setActiveWorkspaceView('sensors'); } },
        { id: 'v_activity', group: 'Điều hướng', title: 'Trung tâm Nhật ký Hoạt động', hint: 'Sự kiện trực tiếp, tốc độ phản hồi & phiên đã lưu', icon: 'activity', run: function () { setActiveWorkspaceView('activity'); } },
        { id: 'v_scenes', group: 'Điều hướng', title: 'Studio 10 Phong cảnh Sáng & Tối', hint: 'Trung thu ban đêm, Đêm Hội An, Cực quang, Bình minh Hồ Tây...', icon: 'scene', run: function () { setActiveWorkspaceView('scenes'); } },
        { id: 'a_providers', group: 'Quản trị AI', title: 'Cấu hình Model AI & Kết nối', hint: 'Gemini, OpenAI, AI Cục bộ & Chuyển đổi dự phòng', icon: 'ai', run: function () { openConfigModal('providers'); } },
        { id: 'a_training', group: 'Quản trị AI', title: 'Huấn luyện tri thức & Duyệt lỗi', hint: 'Kho tri thức HPC, Hàng đợi duyệt & Đánh giá chất lượng', icon: 'settings', run: function () { openConfigModal('training'); } },
        { id: 'a_tuning', group: 'Hệ thống', title: 'Tinh chỉnh thông số vận hành', hint: 'Lệnh gọi dậy, Lọc nhạc nền & Chống vọng âm', icon: 'settings', run: function () { openConfigModal('tuning'); } },
        { id: 'a_audio', group: 'Hệ thống', title: 'Giọng đọc 5 ngôn ngữ & Micro', hint: 'Chọn giọng nói, tốc độ, âm lượng & lọc nhạc nền', icon: 'wave', run: function () { openConfigModal('audio'); } },
        { id: 'a_mic_toggle', group: 'Âm thanh', title: 'Bật / Tắt Micro nhận giọng nói', hint: 'Khởi động lại hoặc tạm dừng Micro ngay lập tức', icon: 'mic', run: function () { const b = document.getElementById('composerMicToggleBtn'); if (b) b.click(); } },
        { id: 'a_diag', group: 'Hệ thống', title: 'Chẩn đoán hệ thống & Sao lưu', hint: 'Kiểm tra sức khỏe toàn hệ thống & tạo bản sao lưu dữ liệu', icon: 'shield', run: function () { openConfigModal('diagnostics'); } },
        {
          id: 'a_auto_qa',
          group: 'Hệ thống',
          title: 'Chạy Tự kiểm thử Backend (Auto-QA 35 bộ)',
          hint: 'Kiểm định toàn diện 35 bộ: Cầu nối Phần cứng ROS 2 thật, 5 Ngôn ngữ, PID Digital Twin, Hộp đen SHA-256, A*, Hybrid RAG, WER/CER & Stress',
          icon: 'shield',
          run: function () {
            showToast('Đang chạy tự kiểm thử 35 bộ kiểm định Backend...');
            apiJson('/api/diagnostics/self_test', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }).then(function (r) {
              if (r && r.ok && r.data) {
                const d = r.data;
                const tag = d.all_ok ? 'ĐẠT 100%' : 'CÓ CẢNH BÁO';
                showToast('Auto-QA ' + tag + ': ' + d.suites_passed + '/' + d.suites_total + ' bộ (' + d.checks_passed + '/' + d.checks_total + ' tiêu chí, ' + Math.round(d.duration_ms || 0) + ' ms)');
              } else {
                showToast('Không thể chạy Auto-QA lúc này.');
              }
            }).catch(function () { showToast('Lỗi kết nối khi chạy Auto-QA.'); });
          }
        },
        {
          id: 'r_real_hw',
          group: 'Robot 3D',
          title: 'Kết nối Phần cứng Robot ROS 2 thật',
          hint: 'Mở bảng kết nối IP rosbridge (:9090), xem /odom, /scan, /battery_state & phát /cmd_vel',
          icon: 'robot',
          run: function () {
            setActiveWorkspaceView('robotics');
            const hwTab = document.querySelector('[data-subtab-group="robotics"] [data-subtab="hardware"]');
            if (hwTab) hwTab.click();
          }
        },
        {
          id: 'sig_panel',
          group: 'Siêu năng lực LUMI',
          title: 'Mở Trung tâm Siêu năng lực LUMI Hyper-Core',
          hint: 'Cộng hưởng EQ, Nhiệm vụ Đa bước, Kịch bản Giọng nói, Cầu nối 2 Chiều & Tự học',
          icon: 'ai',
          run: function () {
            setActiveWorkspaceView('overview');
            const tabBtn = document.querySelector('[data-subtab-group="overview"] [data-subtab="signature"]');
            if (tabBtn) tabBtn.click();
          }
        },
        { id: 'sig_mission_vip', group: 'Siêu năng lực LUMI', title: 'Lập nhiệm vụ: Đón đoàn khách Nhật VIP', hint: 'Đồng bộ Dải Ngân Hà Vàng + Tiếng Nhật + Sảnh HPC + Hội trường A', icon: 'robot', run: function () { submitManualText('Lên kế hoạch đón đoàn khách Nhật VIP'); } },
        { id: 'sig_bridge_ko', group: 'Siêu năng lực LUMI', title: 'Bật Cầu nối Phiên dịch 2 Chiều Việt - Hàn', hint: 'Hai bên nói tự nhiên, Lumi tự nhận diện ngôn ngữ và xuất biên bản', icon: 'globe', run: function () { submitManualText('Bật cầu nối phiên dịch 2 chiều Việt - Hàn'); } },
        { id: 'sig_routine_focus', group: 'Siêu năng lực LUMI', title: 'Dạy Kịch bản Giọng nói: Chế độ Tập trung', hint: 'Tắt nhạc + Pomodoro 25 phút + Rừng Trúc Sương + Biểu cảm Tập trung', icon: 'activity', run: function () { submitManualText("Tạo lệnh 'chế độ tập trung': tắt nhạc, bật Pomodoro 25 phút, đổi cảnh Rừng Trúc Sương, biểu cảm Tập trung"); } },
        {
          id: 'res_lab_panel',
          group: 'Thuật toán & Thực nghiệm',
          title: 'Mở Phòng Lab Thuật toán A*, Hybrid RAG & Thực nghiệm',
          hint: 'Bản đồ vật cản động A*, RAG BM25+TF-IDF, Chấm WER/CER & Ma trận 5x5',
          icon: 'radar',
          run: function () {
            setActiveWorkspaceView('overview');
            const tabBtn = document.querySelector('[data-subtab-group="overview"] [data-subtab="research"]');
            if (tabBtn) tabBtn.click();
          }
        },
        { id: 'res_astar_voice', group: 'Thuật toán & Thực nghiệm', title: 'Lập quỹ đạo A*: Sảnh chính -> Thư viện HPC', hint: 'Tính đường tối ưu Octile 8 hướng + làm mượt Line-of-Sight + DWA', icon: 'mapPin', run: function () { submitManualText('Tìm đường A* từ sảnh chính tới thư viện'); } },
        { id: 'res_pid_voice', group: 'Thuật toán & Thực nghiệm', title: 'Mô phỏng PID 20Hz: Sảnh chính -> Thư viện', hint: 'Đo sai số bám đường CTE, RPM hai bánh và tiêu thụ pin Wh', icon: 'activity', run: function () { submitManualText('Mô phỏng PID đường đi từ sảnh chính tới thư viện'); } },
        { id: 'res_flight_verify', group: 'Thuật toán & Thực nghiệm', title: 'Xác minh Toàn vẹn Hộp Đen SHA-256', hint: 'Kiểm tra chuỗi băm mật mã chống chỉnh sửa nhật ký an toàn Robot', icon: 'shield', run: function () { submitManualText('Kiểm tra toàn vẹn hộp đen robot'); } },
        { id: 'u_stem_chem', group: 'Khoa học & Kỹ thuật', title: 'Tính Phân tử khối Hóa học (118 Nguyên tố)', hint: 'Hỗ trợ ngoặc lồng & muối ngậm nước (vd: Al2(SO4)3, CuSO4.5H2O)', icon: 'ai', run: function () { submitManualText('Tính phân tử khối của H2SO4'); } },
        { id: 'u_stem_kin', group: 'Khoa học & Kỹ thuật', title: 'Động học Robot Vi sai (vL / vR / RPM)', hint: 'Tính tốc độ 2 bánh xe từ vận tốc dài v và góc ω', icon: 'radar', run: function () { submitManualText('Động học robot vi sai v=0.2 w=0.5'); } },
        { id: 'u_stem_res', group: 'Khoa học & Kỹ thuật', title: 'Giải mã Mã màu Điện trở & Điện trở LED', hint: 'Giải mã vạch màu điện trở và tính điện trở chuẩn E24', icon: 'activity', run: function () { submitManualText('Mã màu điện trở nâu đen đỏ vàng kim'); } },
        { id: 'u_grammar', group: 'Trợ lý Thông minh', title: 'Sửa lỗi Ngữ pháp Tiếng Anh thông minh', hint: 'Phân tích & sửa lỗi phổ biến kèm giải thích quy tắc', icon: 'dialogue', run: function () { submitManualText('Sửa lỗi ngữ pháp: I am agree and I very like listen music'); } },
        { id: 'u_exam_plan', group: 'Trợ lý Thông minh', title: 'Lập kế hoạch Ôn thi 7 ngày (Feynman + Leitner)', hint: 'Tạo lộ trình ôn tập phân giai đoạn khoa học', icon: 'activity', run: function () { submitManualText('Lập kế hoạch ôn thi 7 ngày môn Giải tích'); } },
        { id: 'u_phrasebook', group: 'Trợ lý Thông minh', title: 'Dịch nhanh 5 Ngôn ngữ ngoại tuyến', hint: 'Tra cứu & phiên âm cụm câu giao tiếp VI/EN/ZH/KO/JA', icon: 'globe', run: function () { submitManualText('Dịch "Thư viện ở đâu" sang tiếng Nhật'); } },
        { id: 'u_briefing', group: 'Trợ lý Thông minh', title: 'Bản tin Tóm tắt Hôm nay (Daily Briefing)', hint: 'Xem ngày giờ, lịch hẹn giờ, việc cần làm & chuỗi học tập', icon: 'dialogue', run: function () { submitManualText('Tóm tắt hôm nay giúp mình'); } },
        { id: 'u_tasks', group: 'Trợ lý Thông minh', title: 'Xem Danh sách Việc cần làm (Smart Todo)', hint: 'Hiển thị các đầu việc đang mở theo mức ưu tiên', icon: 'activity', run: function () { submitManualText('Xem danh sách việc cần làm'); } },
        { id: 'u_flashcards', group: 'Trợ lý Thông minh', title: 'Ôn Thẻ học Cá nhân (Spaced-Repetition)', hint: 'Ôn luyện bộ flashcard tự tạo theo hộp Leitner 1-5', icon: 'globe', run: function () { submitManualText('Ôn thẻ học của tôi'); } },
        { id: 'u_study_stats', group: 'Trợ lý Thông minh', title: 'Xem Thống kê & Chuỗi Học tập Hôm nay', hint: 'Tổng phút tập trung Pomodoro, số việc hoàn thành & streak', icon: 'activity', run: function () { submitManualText('Thống kê học tập hôm nay'); } },
        { id: 'u_reminders', group: 'Trợ lý Thông minh', title: 'Xem Hẹn giờ & Nhắc nhở đang chạy', hint: 'Liệt kê các hẹn giờ và đếm ngược đang hoạt động', icon: 'activity', run: function () { submitManualText('Xem các hẹn giờ đang chạy'); } },
        { id: 'u_pomodoro', group: 'Trợ lý Thông minh', title: 'Bật phiên tập trung Pomodoro 25 phút', hint: 'Đếm ngược tập trung 25 phút tự động báo nghỉ', icon: 'activity', run: function () { submitManualText('Bật Pomodoro 25 phút'); } },
        { id: 'u_memory', group: 'Trợ lý Thông minh', title: 'Xem Bộ nhớ Cá nhân đã lưu', hint: 'Nhắc lại tên, chuyên ngành & sở thích đã ghi nhớ', icon: 'ai', run: function () { submitManualText('Bạn nhớ gì về tôi?'); } },
        { id: 'u_quiz', group: 'Trợ lý Thông minh', title: 'Bắt đầu Đố vui CNTT & Từ vựng 5 ngôn ngữ', hint: 'Khởi động phiên đố vui kiến thức tương tác ngay', icon: 'globe', run: function () { submitManualText('Chơi đố vui CNTT'); } },
        { id: 'r_tour', group: 'Robot 3D', title: 'Chạy Guided Tour toàn cảnh', hint: 'Tự hành đi qua toàn bộ điểm mốc 3D', icon: 'mapPin', run: function () { setActiveWorkspaceView('robotics'); const b = document.getElementById('studioGuidedTourBtn'); if (b) b.click(); } },
        { id: 'r_vn', group: 'Robot 3D', title: 'Chuyển bản đồ Di sản Việt Nam', hint: 'Văn Miếu, Chùa Một Cột, Hồ Gươm, Hội An', icon: 'radar', run: function () { apiJson('/api/robot/sim3d/world', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ world: 'vietnam' }) }).then(function () { currentWorld = 'vietnam'; refreshSim3dNow(); showToast('Đã chọn thế giới Di sản Việt Nam.'); }); } },
        { id: 'r_hpc', group: 'Robot 3D', title: 'Chuyển bản đồ Khuôn viên HPC', hint: 'Đào tạo A2-102, Thư viện, Hội trường A, KTX', icon: 'radar', run: function () { apiJson('/api/robot/sim3d/world', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ world: 'hpc' }) }).then(function () { currentWorld = 'hpc'; refreshSim3dNow(); showToast('Đã chọn thế giới Sảnh Trường HPC.'); }); } },
        { id: 't_dark', group: 'Giao diện', title: 'Chuyển giao diện Nền Tối', hint: 'Dịu mắt, độ tương phản rõ nét ban đêm', icon: 'theme', run: function () { applyThemeAndContrast('dark', 'standard'); } },
        { id: 't_light', group: 'Giao diện', title: 'Chuyển giao diện Nền Sáng', hint: 'Thanh thoát, rõ nét cho không gian sáng', icon: 'theme', run: function () { applyThemeAndContrast('light', 'standard'); } },
        { id: 't_sun', group: 'Giao diện', title: 'Bật chế độ Chống chói Sảnh lớn', hint: 'Tương phản cao tối đa', icon: 'theme', run: function () { applyThemeAndContrast('light', 'sunlight'); } },
        { id: 'l_vi', group: 'Ngôn ngữ', title: 'Ngôn ngữ: Tiếng Việt (VI)', hint: 'Chuyển giao diện & hội thoại tiếng Việt', icon: 'globe', run: function () { switchLang('vi'); } },
        { id: 'l_en', group: 'Ngôn ngữ', title: 'Language: English (EN)', hint: 'Switch interface & voice to English', icon: 'globe', run: function () { switchLang('en'); } },
        { id: 'l_zh', group: 'Ngôn ngữ', title: '语言: 中文 (ZH)', hint: '切换中文界面与语音', icon: 'globe', run: function () { switchLang('zh'); } },
        { id: 'l_ko', group: 'Ngôn ngữ', title: '언어: 한국어 (KO)', hint: '한국어 인터페이스 및 음성', icon: 'globe', run: function () { switchLang('ko'); } },
        { id: 'l_ja', group: 'Ngôn ngữ', title: '言語: 日本語 (JA)', hint: '日本語インターフェースと音声', icon: 'globe', run: function () { switchLang('ja'); } },
        { id: 's_estop', group: 'An toàn', title: 'Kích hoạt Dừng khẩn cấp', hint: 'Ngắt động cơ và micro ngay lập tức', icon: 'estop', run: triggerEstop }
      ];
      if (root.LumiScenes && Array.isArray(root.LumiScenes.SCENES) && sceneManager) {
        root.LumiScenes.SCENES.forEach(function (sc) {
          items.push({
            id: 'sc_' + sc.id,
            group: sc.mode === 'dark' ? 'Phong cảnh Tối' : 'Phong cảnh Sáng',
            title: 'Phong cảnh: ' + sc.name,
            hint: sc.tagline,
            icon: sc.mode === 'dark' ? 'moon' : 'sun',
            run: function () { sceneManager.selectScene(sc.id, { saveServer: true }); }
          });
        });
      }
      return items;
    }

    function openCommandPalette() {
      const backdrop = document.getElementById('cmdPaletteBackdrop');
      const input = document.getElementById('cmdPaletteInput');
      if (!backdrop || !input) return;
      backdrop.hidden = false;
      input.value = '';
      cmdSelectedIndex = 0;
      renderCommandList('');
      setTimeout(function () { input.focus(); }, 20);
    }

    function closeCommandPalette() {
      const backdrop = document.getElementById('cmdPaletteBackdrop');
      if (backdrop) backdrop.hidden = true;
    }

    function renderCommandList(query) {
      const listEl = document.getElementById('cmdPaletteList');
      if (!listEl) return;
      const q = String(query || '').trim().toLowerCase();
      const all = buildCommandItems();
      cmdFilteredItems = q ? all.filter(function (it) {
        return (it.title + ' ' + it.hint + ' ' + it.group).toLowerCase().indexOf(q) !== -1;
      }) : all;
      if (cmdSelectedIndex >= cmdFilteredItems.length) cmdSelectedIndex = 0;
      if (!cmdFilteredItems.length) {
        listEl.innerHTML = '<div class="lumi-cmd-empty">Không tìm thấy lệnh phù hợp.</div>';
        return;
      }
      listEl.innerHTML = cmdFilteredItems.map(function (it, idx) {
        return (
          '<button type="button" class="lumi-cmd-item' + (idx === cmdSelectedIndex ? ' is-selected' : '') + '" data-cmd-idx="' + idx + '">' +
            '<span class="lumi-cmd-main">' +
              '<span class="lumi-cmd-title">' + escHtml(it.title) + '</span>' +
              '<span class="lumi-cmd-hint">' + escHtml(it.hint) + '</span>' +
            '</span>' +
            '<span class="lumi-cmd-group">' + escHtml(it.group) + '</span>' +
          '</button>'
        );
      }).join('');
      listEl.querySelectorAll('[data-cmd-idx]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          const i = Number(btn.getAttribute('data-cmd-idx'));
          const target = cmdFilteredItems[i];
          closeCommandPalette();
          if (target && typeof target.run === 'function') target.run();
        });
      });
    }

    function wireCommandPalette() {
      const backdrop = document.getElementById('cmdPaletteBackdrop');
      const input = document.getElementById('cmdPaletteInput');
      const triggerBtn = document.getElementById('openCmdPaletteBtn');
      const closeBtn = document.getElementById('closeCmdPaletteBtn');
      if (triggerBtn) triggerBtn.addEventListener('click', openCommandPalette);
      if (closeBtn) closeBtn.addEventListener('click', closeCommandPalette);
      if (backdrop) {
        backdrop.addEventListener('click', function (e) {
          if (e.target === backdrop) closeCommandPalette();
        });
      }
      if (input) {
        input.addEventListener('input', function () {
          cmdSelectedIndex = 0;
          renderCommandList(input.value);
        });
        input.addEventListener('keydown', function (e) {
          if (e.key === 'Escape') { e.preventDefault(); closeCommandPalette(); }
          else if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (cmdFilteredItems.length) {
              cmdSelectedIndex = (cmdSelectedIndex + 1) % cmdFilteredItems.length;
              renderCommandList(input.value);
            }
          } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (cmdFilteredItems.length) {
              cmdSelectedIndex = (cmdSelectedIndex - 1 + cmdFilteredItems.length) % cmdFilteredItems.length;
              renderCommandList(input.value);
            }
          } else if (e.key === 'Enter') {
            e.preventDefault();
            const target = cmdFilteredItems[cmdSelectedIndex];
            closeCommandPalette();
            if (target && typeof target.run === 'function') target.run();
          }
        });
      }
      document.addEventListener('keydown', function (e) {
        if ((e.ctrlKey || e.metaKey) && String(e.key || '').toLowerCase() === 'k') {
          e.preventDefault();
          if (backdrop && !backdrop.hidden) closeCommandPalette();
          else openCommandPalette();
        }
      });
    }

    function renderRealRos2Hardware(st) {
      if (!st || typeof st !== 'object') return;
      const connected = Boolean(st.connected);
      const badge = document.getElementById('hwRosConnBadge');
      if (badge) {
        badge.setAttribute('data-live', connected ? 'true' : 'false');
        badge.textContent = connected ? ('Đã kết nối (' + Math.round(st.uptime_s || 0) + 's)') : 'Chưa kết nối';
      }
      const metaEl = document.getElementById('hwRosMetaLine');
      if (metaEl) {
        metaEl.textContent = 'Đích: ' + (st.endpoint || 'ws://127.0.0.1:9090') +
          ' | Gửi: ' + Number(st.tx_count || 0) + ' | Nhận: ' + Number(st.rx_count || 0);
      }
      const topics = Array.isArray(st.discovered_topics) ? st.discovered_topics : [];
      const tBadge = document.getElementById('hwRosTopicsBadge');
      if (tBadge) {
        tBadge.setAttribute('data-live', topics.length > 0 ? 'true' : 'false');
        tBadge.textContent = topics.length + ' topic';
      }
      const tList = document.getElementById('hwRosTopicsList');
      if (tList) {
        if (topics.length) {
          tList.innerHTML = topics.slice(0, 24).map(function (tp) {
            return '<span class="lumi-tag lumi-mono">' + escHtml(tp) + '</span>';
          }).join('');
        } else {
          tList.innerHTML = '<span class="lumi-sig-muted">' + (
            connected
              ? 'Đã mở WebSocket tới robot. Bấm Quét Topic để lấy danh sách từ /rosapi/topics.'
              : 'Chưa có topic — chạy bash scripts/start_real_ros2_robot.sh trên Raspberry Pi / Jetson rồi nhập IP vào ô trên.'
          ) + '</span>';
        }
      }
      const odomEl = document.getElementById('hwRosOdomVal');
      if (odomEl) {
        if (st.odom && st.odom.measured) {
          odomEl.textContent = 'x=' + Number(st.odom.x).toFixed(2) + 'm, y=' + Number(st.odom.y).toFixed(2) +
            'm, yaw=' + Number(st.odom.yaw_deg).toFixed(1) + '°, v=' + Number(st.odom.vx).toFixed(2) + 'm/s';
        } else {
          odomEl.textContent = '--';
        }
      }
      const lidarEl = document.getElementById('hwRosLidarVal');
      if (lidarEl) {
        if (st.lidar && st.lidar.measured) {
          const fm = st.lidar.front_min != null ? Number(st.lidar.front_min).toFixed(2) + 'm' : '--';
          const lm = st.lidar.left_min != null ? Number(st.lidar.left_min).toFixed(2) + 'm' : '--';
          const rm = st.lidar.right_min != null ? Number(st.lidar.right_min).toFixed(2) + 'm' : '--';
          lidarEl.textContent = 'Trước ' + fm + ' | Trái ' + lm + ' | Phải ' + rm;
        } else {
          lidarEl.textContent = '--';
        }
      }
      const batEl = document.getElementById('hwRosBatteryVal');
      if (batEl) {
        if (st.battery && st.battery.measured) {
          const vv = st.battery.voltage_v != null ? Number(st.battery.voltage_v).toFixed(2) + 'V' : '--';
          const pp = st.battery.percentage != null ? Number(st.battery.percentage).toFixed(0) + '%' : '--';
          batEl.textContent = vv + ' (' + pp + ')';
        } else {
          batEl.textContent = '--';
        }
      }
      const halEl = document.getElementById('hwRosHalVal');
      if (halEl) {
        if (st.hardware_status && st.hardware_status.measured) {
          const hs = st.hardware_status;
          const tempStr = hs.cpu_temp_c != null ? (Number(hs.cpu_temp_c).toFixed(1) + '°C') : '--';
          halEl.textContent = 'GPIO: ' + (hs.gpio_driver || '--') + ' | CPU: ' + tempStr + (hs.estop_triggered ? ' | E-STOP' : '');
        } else {
          halEl.textContent = '--';
        }
      }
      const errEl = document.getElementById('hwRosErrorNote');
      if (errEl) {
        if (st.last_error) {
          errEl.textContent = 'Ghi chú kết nối: ' + st.last_error;
        } else if (connected) {
          errEl.textContent = 'Đang nhận telemetry trực tiếp từ robot ROS 2 qua RFC-6455 WebSocket.';
        } else {
          errEl.textContent = 'Chế độ chờ: không tự tạo số liệu giả khi chưa kết nối robot thật.';
        }
      }
    }

    async function refreshRealRos2Hardware(refreshTopics) {
      try {
        const url = refreshTopics ? '/api/ros2/hardware/status?refresh_topics=1' : '/api/ros2/hardware/status';
        const r = await apiJson(url);
        if (r && r.ok && r.data) {
          renderRealRos2Hardware(r.data);
        }
      } catch (_e) {}
    }

    function wireRealRos2HardwarePanel() {
      const bindClick = function (id, fn) {
        const el = document.getElementById(id);
        if (el) el.addEventListener('click', fn);
      };
      bindClick('hwRosConnectBtn', async function () {
        const hostEl = document.getElementById('hwRosHostInput');
        const portEl = document.getElementById('hwRosPortInput');
        const host = String((hostEl && hostEl.value) || '127.0.0.1').trim() || '127.0.0.1';
        const port = Number((portEl && portEl.value) || 9090) || 9090;
        showToast('Đang kết nối tới Robot ROS 2 thật tại ws://' + host + ':' + port + '...');
        const r = await apiJson('/api/ros2/hardware/connect', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ host: host, port: port })
        });
        if (r && r.data) {
          renderRealRos2Hardware(r.data);
          if (r.data.connected) {
            showToast('Đã kết nối thành công tới Robot ROS 2 tại ws://' + host + ':' + port + '.');
            setTimeout(function () { refreshRealRos2Hardware(true); }, 350);
          } else {
            showToast('Không thể kết nối ws://' + host + ':' + port + ' (' + (r.data.last_error || 'Kiểm tra IP và rosbridge_websocket') + ').');
          }
        }
      });

      bindClick('hwRosDisconnectBtn', async function () {
        const r = await apiJson('/api/ros2/hardware/disconnect', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: '{}'
        });
        if (r && r.data) renderRealRos2Hardware(r.data);
        showToast('Đã gửi lệnh dừng (0 m/s) và ngắt kết nối phần cứng ROS 2.');
      });

      bindClick('hwRosRefreshBtn', function () {
        refreshRealRos2Hardware(true);
      });

      const velMap = {
        forward: { linear_x: 0.18, angular_z: 0.0, duration_s: 0.8 },
        backward: { linear_x: -0.15, angular_z: 0.0, duration_s: 0.8 },
        left: { linear_x: 0.0, angular_z: 0.55, duration_s: 0.8 },
        right: { linear_x: 0.0, angular_z: -0.55, duration_s: 0.8 },
        stop: { linear_x: 0.0, angular_z: 0.0, duration_s: 0.0 }
      };
      document.querySelectorAll('[data-hw-vel]').forEach(function (btn) {
        btn.addEventListener('click', async function () {
          const act = btn.getAttribute('data-hw-vel');
          const cfg = velMap[act] || velMap.stop;
          const r = await apiJson('/api/ros2/hardware/cmd_vel', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(cfg)
          });
          if (r && r.ok && r.data && r.data.dispatched) {
            showToast('Đã phát /cmd_vel (' + act + ') tới robot ROS 2 thật.');
          } else {
            const msg = (r && r.data && r.data.error && r.data.error.message) || (r && r.data && r.data.message) || 'Chưa kết nối Robot ROS 2 thật.';
            showToast(msg);
          }
        });
      });

      bindClick('hwNavSendBtn', async function () {
        const xVal = Number((document.getElementById('hwNavXInput') || {}).value || 0);
        const yVal = Number((document.getElementById('hwNavYInput') || {}).value || 0);
        const r = await apiJson('/api/ros2/hardware/nav2_goal', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ x: xVal, y: yVal, yaw: 0.0, frame_id: 'map' })
        });
        if (r && r.ok && r.data && r.data.dispatched) {
          showToast('Đã gửi mục tiêu Nav2 /goal_pose (' + xVal.toFixed(1) + ', ' + yVal.toFixed(1) + ').');
        } else {
          showToast((r && r.data && r.data.error && r.data.error.message) || 'Chưa kết nối Robot ROS 2 thật.');
        }
      });

      bindClick('hwEstopBtn', triggerEstop);

      const panInput = document.getElementById('hwServoPanRange');
      const tiltInput = document.getElementById('hwServoTiltRange');
      const updateServoLabels = function () {
        const p = Number((panInput && panInput.value) || 90);
        const t = Number((tiltInput && tiltInput.value) || 90);
        const pLbl = document.getElementById('hwServoPanLbl');
        const tLbl = document.getElementById('hwServoTiltLbl');
        const badge = document.getElementById('hwServoAnglesVal');
        if (pLbl) pLbl.textContent = p + '°';
        if (tLbl) tLbl.textContent = t + '°';
        if (badge) badge.textContent = 'Pan ' + p + '° | Tilt ' + t + '°';
      };
      if (panInput) panInput.addEventListener('input', updateServoLabels);
      if (tiltInput) tiltInput.addEventListener('input', updateServoLabels);

      const sendServo = async function (panVal, tiltVal) {
        const r = await apiJson('/api/ros2/hardware/servo', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ pan: panVal, tilt: tiltVal })
        });
        if (r && r.ok && r.data && r.data.dispatched) {
          showToast('Đã gửi góc Servo Pan ' + panVal + '° / Tilt ' + tiltVal + '°.');
        } else {
          showToast('Chưa kết nối Robot ROS 2 thật để gửi lệnh Servo.');
        }
      };

      bindClick('hwServoSendBtn', function () {
        sendServo(Number((panInput && panInput.value) || 90), Number((tiltInput && tiltInput.value) || 90));
      });
      bindClick('hwServoCenterBtn', function () {
        if (panInput) panInput.value = '90';
        if (tiltInput) tiltInput.value = '90';
        updateServoLabels();
        sendServo(90, 90);
      });

      const hwTabBtn = document.querySelector('[data-subtab-group="robotics"] [data-subtab="hardware"]');
      if (hwTabBtn) {
        hwTabBtn.addEventListener('click', function () {
          refreshRealRos2Hardware(false);
        });
      }
    }

    async function refreshSim3dNow() {
      try {
        const res = await apiJson('/api/robot/sim3d/status');
        if (res.ok && res.data) {
          renderRoboticsStudioPanels(res.data);
        }
      } catch (_e) {}
    }

    function startRealtimeSse() {
      if (!SSE || !SSE.LumiRealtimeClient) return;
      const sseBadge = document.getElementById('ovSseStatusText');
      const sseDot = document.getElementById('ovSseStatusDot');
      sseClient = new SSE.LumiRealtimeClient({
        url: '/api/events/stream',
        onConnectionChange: function (ok) {
          if (sseBadge) sseBadge.textContent = ok ? 'Kết nối trực tiếp' : 'Đang kết nối lại';
          if (sseDot) sseDot.className = 'lumi-status-dot ' + (ok ? 'is-safe' : 'is-warn');
          const fsmEl = document.getElementById('fsmBadge');
          if (fsmEl) {
            fsmEl.setAttribute('data-sse', ok ? 'live' : 'reconnecting');
            fsmEl.title = (ok ? 'Luồng thời gian thực: Kết nối trực tiếp' : 'Luồng thời gian thực: Đang kết nối lại') + ' — Nhấn để bật hoặc tạm dừng Micro';
          }
        },
        onSystem: function (sys) {
          onSystemStats(sys);
          if (Array.isArray(sys && sys.telemetry_history)) {
            renderOverviewSparklines(sys.telemetry_history);
          }
        },
        onSim3d: function (sim) {
          renderRoboticsStudioPanels(sim);
        },
        onSparkline: function (payload) {
          if (payload && Array.isArray(payload.history)) {
            renderOverviewSparklines(payload.history);
          }
        },
        onActivityInit: function (payload) {
          if (payload && Array.isArray(payload.items)) {
            onActivityInit(payload.items);
          }
        },
        onActivity: function (entry) {
          if (entry) onActivityItem(entry);
        },
        onReminderDue: function (rem) {
          if (rem) onReminderDue(rem);
        }
      });
      sseClient.start();
    }

    function start() {
      Icons.hydrateIcons(document);
      wireRoboticsStudioControls();
      wireCommandPalette();
      refreshSim3dNow();
      startRealtimeSse();
      renderOverviewSparklines([]);
      if (!camRefreshTimer) {
        camRefreshTimer = setInterval(function () {
          if (document.documentElement.getAttribute('data-view') === 'robotics' && lastSim3d && lastSim3d.running && lastSim3d.camera_available) {
            const camImg = document.getElementById('studioCamImg');
            if (camImg) camImg.src = '/api/robot/sim3d/camera.jpg?t=' + Date.now();
          }
        }, 1200);
      }
      if (!hwPollTimer) {
        hwPollTimer = setInterval(function () {
          if (document.documentElement.getAttribute('data-view') !== 'robotics') return;
          const hwPane = document.querySelector('[data-subpane-group="robotics"] [data-subpane="hardware"]');
          if (hwPane && !hwPane.hidden) {
            refreshRealRos2Hardware(false);
          }
        }, 1500);
      }
    }

    function destroy() {
      if (sseClient) sseClient.stop();
      if (camRefreshTimer) { clearInterval(camRefreshTimer); camRefreshTimer = null; }
      if (hwPollTimer) { clearInterval(hwPollTimer); hwPollTimer = null; }
    }

    return {
      start: start,
      destroy: destroy,
      refreshSim3dNow: refreshSim3dNow,
      renderRoboticsStudioPanels: renderRoboticsStudioPanels,
      renderOverviewSparklines: renderOverviewSparklines,
      openCommandPalette: openCommandPalette,
      closeCommandPalette: closeCommandPalette
    };
  }

  return {
    EXPRESSIONS_LIST: EXPRESSIONS_LIST,
    SMART_MODES_LIST: SMART_MODES_LIST,
    createStudio: createStudio
  };
}));
