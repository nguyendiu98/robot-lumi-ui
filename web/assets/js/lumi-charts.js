/**
 * web/assets/js/lumi-charts.js
 * Pure Inline SVG Real-Time Robotics Visualizations for Robot LUMI OS v10.0.
 * Zero HTML5 Canvas, Zero External Libraries, 100% Deterministic & Unit-Testable in Node.js:
 *  - renderLidarRadarSvg(telemetry, opts): 360° Polar LiDAR Radar + Detected Objects
 *  - renderStationMapSvg(telemetry, stations, opts): 2D World Waypoint & Robot Pose Map
 *  - renderSparklineSvg(values, opts): Live CPU / RAM / Latency Telemetry Sparkline
 *  - renderLedRingSvg(expression, fsmState, opts): 12-LED ReSpeaker & Expression Ring
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LumiCharts = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  function _esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function _clamp(val, lo, hi) {
    const n = Number(val);
    if (!Number.isFinite(n)) return lo;
    return Math.max(lo, Math.min(hi, n));
  }

  function _distColorVar(distM) {
    const d = Number(distM);
    if (!Number.isFinite(d)) return 'var(--text-muted)';
    if (d < 0.65) return 'var(--status-danger)';
    if (d < 1.35) return 'var(--status-warn)';
    return 'var(--status-safe)';
  }

  function _arcPath(cx, cy, r, startDeg, endDeg) {
    const s = (startDeg - 90) * Math.PI / 180;
    const e = (endDeg - 90) * Math.PI / 180;
    const x1 = cx + r * Math.cos(s);
    const y1 = cy + r * Math.sin(s);
    const x2 = cx + r * Math.cos(e);
    const y2 = cy + r * Math.sin(e);
    const large = Math.abs(endDeg - startDeg) > 180 ? 1 : 0;
    return 'M ' + x1.toFixed(1) + ' ' + y1.toFixed(1) + ' A ' + r.toFixed(1) + ' ' + r.toFixed(1) + ' 0 ' + large + ' 1 ' + x2.toFixed(1) + ' ' + y2.toFixed(1);
  }

  /**
   * 360-degree Polar LiDAR Radar (SVG).
   * Renders true 36-bin scan polygon when `lidar_bins_36` is available,
   * otherwise renders exact 5-sector distance arcs + plotted detected objects.
   */
  function renderLidarRadarSvg(telemetry, opts) {
    const cfg = opts || {};
    const size = Number(cfg.size || 240);
    const maxRange = Number(cfg.maxRange || 5.0);
    const cx = size / 2;
    const cy = size / 2;
    const maxR = (size / 2) - 20;
    const tel = (telemetry && typeof telemetry === 'object') ? telemetry : null;
    const isLive = Boolean(tel && (tel.scan_received !== false));

    const parts = [];
    parts.push(
      '<svg class="lumi-radar-svg" viewBox="0 0 ' + size + ' ' + size + '" width="' + size + '" height="' + size + '" role="img" aria-label="Bản đồ cảm biến LiDAR 360 độ">'
    );

    // Crisp radar dish face & concentric range rings (1m, 2.5m, 5m)
    parts.push('<circle cx="' + cx + '" cy="' + cy + '" r="' + maxR.toFixed(1) + '" fill="var(--bg-canvas)" stroke="var(--border-strong)" stroke-opacity="0.48" stroke-width="1"/>');
    const rings = [0.28, 0.56, 0.84];
    for (let i = 0; i < rings.length; i++) {
      const r = (maxR * rings[i]).toFixed(1);
      parts.push('<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="var(--border-strong)" stroke-opacity="0.34" stroke-width="0.9" stroke-dasharray="' + (i === 0 ? '2.5 2.5' : 'none') + '"/>');
    }
    // Crosshairs
    parts.push('<line x1="' + cx + '" y1="' + (cy - maxR) + '" x2="' + cx + '" y2="' + (cy + maxR) + '" stroke="var(--border-strong)" stroke-opacity="0.32" stroke-width="0.9"/>');
    parts.push('<line x1="' + (cx - maxR) + '" y1="' + cy + '" x2="' + (cx + maxR) + '" y2="' + cy + '" stroke="var(--border-strong)" stroke-opacity="0.32" stroke-width="0.9"/>');
    // Forward FOV wedge (-35..+35 deg)
    const fovL = (-35 - 90) * Math.PI / 180;
    const fovR = (35 - 90) * Math.PI / 180;
    parts.push(
      '<path d="M ' + cx + ' ' + cy +
      ' L ' + (cx + maxR * Math.cos(fovL)).toFixed(1) + ' ' + (cy + maxR * Math.sin(fovL)).toFixed(1) +
      ' A ' + maxR.toFixed(1) + ' ' + maxR.toFixed(1) + ' 0 0 1 ' + (cx + maxR * Math.cos(fovR)).toFixed(1) + ' ' + (cy + maxR * Math.sin(fovR)).toFixed(1) +
      ' Z" fill="var(--accent-primary)" opacity="0.12"/>'
    );

    // Real 36-bin LiDAR contour polygon (when emitted by Gazebo controller)
    if (tel && Array.isArray(tel.lidar_bins_36) && tel.lidar_bins_36.length >= 12) {
      const bins = tel.lidar_bins_36;
      const pts = [];
      for (let i = 0; i < bins.length; i++) {
        // Angle convention: bin 0 = front (0 deg), counter-clockwise positive (ROS convention)
        const rosDeg = (i * (360 / bins.length));
        const screenRad = (-rosDeg - 90) * Math.PI / 180;
        const d = _clamp(bins[i], 0.15, maxRange);
        const r = (d / maxRange) * maxR;
        pts.push((cx + r * Math.cos(screenRad)).toFixed(1) + ',' + (cy + r * Math.sin(screenRad)).toFixed(1));
      }
      parts.push('<polygon points="' + pts.join(' ') + '" fill="var(--status-safe)" fill-opacity="0.16" stroke="var(--status-safe)" stroke-width="1.8"/>');
    } else if (tel) {
      // 5-sector distance arcs (ROS: positive angle = left, negative = right)
      const sectors = [
        { val: tel.front_min, a0: -22, a1: 22 },
        { val: tel.front_left_min, a0: -60, a1: -24 },
        { val: tel.front_right_min, a0: 24, a1: 60 },
        { val: tel.left_min, a0: -115, a1: -64 },
        { val: tel.right_min, a0: 64, a1: 115 }
      ];
      for (let s = 0; s < sectors.length; s++) {
        const sec = sectors[s];
        if (sec.val == null || !Number.isFinite(Number(sec.val))) continue;
        const d = _clamp(sec.val, 0.25, maxRange);
        const r = (d / maxRange) * maxR;
        parts.push('<path d="' + _arcPath(cx, cy, r, sec.a0, sec.a1) + '" fill="none" stroke="' + _distColorVar(d) + '" stroke-width="4" stroke-linecap="round"/>');
      }
    }

    // Detected semantic objects plotted at their true bearing & distance
    const objs = (tel && Array.isArray(tel.detected_objects)) ? tel.detected_objects.slice(0, 6) : [];
    for (let j = 0; j < objs.length; j++) {
      const o = objs[j];
      if (!o || typeof o !== 'object') continue;
      const dist = _clamp(o.distance_m, 0.3, maxRange);
      const rawAng = Number(o.angle_deg);
      const safeAng = Number.isFinite(rawAng) ? rawAng : 0;
      // ROS angle_deg > 0 is LEFT -> screen angle = -angle_deg - 90
      const angRad = (-safeAng - 90) * Math.PI / 180;
      const rr = (dist / maxRange) * maxR;
      const ox = cx + rr * Math.cos(angRad);
      const oy = cy + rr * Math.sin(angRad);
      const col = o.category === 'PERSON' ? 'var(--status-warn)' : _distColorVar(dist);
      parts.push('<circle cx="' + ox.toFixed(1) + '" cy="' + oy.toFixed(1) + '" r="4.2" fill="' + col + '" stroke="var(--bg-surface)" stroke-width="1.4"/>');
      if (j < 3) {
        const rawDist = Number(o.distance_m);
        const tag = _esc(Number.isFinite(rawDist) ? rawDist.toFixed(1) + 'm' : '');
        parts.push('<text x="' + (ox + 6).toFixed(1) + '" y="' + (oy + 3).toFixed(1) + '" fill="var(--text-secondary)" font-size="9" font-family="var(--font-mono)">' + tag + '</text>');
      }
    }

    // Robot center marker & heading triangle
    parts.push('<polygon points="' + cx + ',' + (cy - 9) + ' ' + (cx - 6) + ',' + (cy + 6) + ' ' + (cx + 6) + ',' + (cy + 6) + '" fill="' + (isLive ? 'var(--accent-primary)' : 'var(--text-muted)') + '"/>');

    // Cardinal labels
    parts.push('<text x="' + cx + '" y="12" text-anchor="middle" fill="var(--text-secondary)" font-size="9.5" font-weight="600" font-family="var(--font-mono)">TRƯỚC (' + maxRange.toFixed(0) + 'm)</text>');
    parts.push('<text x="10" y="' + (cy + 3) + '" text-anchor="start" fill="var(--text-secondary)" font-size="9" font-weight="600" font-family="var(--font-mono)">T</text>');
    parts.push('<text x="' + (size - 10) + '" y="' + (cy + 3) + '" text-anchor="end" fill="var(--text-secondary)" font-size="9" font-weight="600" font-family="var(--font-mono)">P</text>');

    parts.push('</svg>');
    return parts.join('');
  }

  /**
   * 2D World Waypoint & Robot Pose Map (SVG).
   */
  function renderStationMapSvg(telemetry, stations, opts) {
    const cfg = opts || {};
    const w = Number(cfg.width || 300);
    const h = Number(cfg.height || 220);
    const span = Number(cfg.worldSpan || 12.0); // -6m .. +6m
    const pad = 22;
    const innerW = w - pad * 2;
    const innerH = h - pad * 2;

    function mapX(wx) { return pad + ((_clamp(wx, -span / 2, span / 2) + span / 2) / span) * innerW; }
    function mapY(wy) { return pad + ((span / 2 - _clamp(wy, -span / 2, span / 2)) / span) * innerH; }

    const tel = (telemetry && typeof telemetry === 'object') ? telemetry : null;
    const list = Array.isArray(stations) ? stations : [];
    const parts = [];
    parts.push('<svg class="lumi-map-svg" viewBox="0 0 ' + w + ' ' + h + '" width="100%" height="' + h + '" role="img" aria-label="Bản đồ vị trí và điểm dừng 2D">');

    // Crisp map surface & 4x4 grid
    parts.push('<rect x="' + pad + '" y="' + pad + '" width="' + innerW + '" height="' + innerH + '" rx="6" fill="var(--bg-subtle)" stroke="var(--border-strong)" stroke-opacity="0.45" stroke-width="1"/>');
    for (let g = 1; g < 4; g++) {
      const gx = (pad + (innerW * g / 4)).toFixed(1);
      const gy = (pad + (innerH * g / 4)).toFixed(1);
      parts.push('<line x1="' + gx + '" y1="' + pad + '" x2="' + gx + '" y2="' + (h - pad) + '" stroke="var(--border-strong)" stroke-width="0.8" stroke-opacity="0.32"/>');
      parts.push('<line x1="' + pad + '" y1="' + gy + '" x2="' + (w - pad) + '" y2="' + gy + '" stroke="var(--border-strong)" stroke-width="0.8" stroke-opacity="0.32"/>');
    }

    // Trajectory trail if provided
    if (tel && Array.isArray(tel.trajectory) && tel.trajectory.length >= 2) {
      const validPts = tel.trajectory.filter(function (pt) {
        return Array.isArray(pt) && pt.length >= 2 && Number.isFinite(Number(pt[0])) && Number.isFinite(Number(pt[1]));
      });
      if (validPts.length >= 2) {
        const pts = validPts.map(function (pt) {
          return mapX(pt[0]).toFixed(1) + ',' + mapY(pt[1]).toFixed(1);
        }).join(' ');
        parts.push('<polyline points="' + pts + '" fill="none" stroke="var(--accent-primary)" stroke-width="1.8" stroke-dasharray="3 2" opacity="0.88"/>');
      }
    }

    // Station markers
    for (let i = 0; i < list.length; i++) {
      const st = list[i];
      const sx = mapX(st.x);
      const sy = mapY(st.y);
      const shortName = String(st.name || st.id || '').split('-')[0].trim().slice(0, 14);
      parts.push('<circle cx="' + sx.toFixed(1) + '" cy="' + sy.toFixed(1) + '" r="4.5" fill="var(--bg-surface)" stroke="var(--accent-primary)" stroke-width="2"/>');
      parts.push('<text x="' + sx.toFixed(1) + '" y="' + (sy - 7).toFixed(1) + '" text-anchor="middle" fill="var(--text-primary)" font-size="8.5" font-weight="600" font-family="var(--font-sans)">' + _esc(shortName) + '</text>');
    }

    // Active goal crosshair
    if (tel && tel.active_goal && tel.active_goal.x != null && tel.active_goal.y != null) {
      const gx = mapX(tel.active_goal.x);
      const gy = mapY(tel.active_goal.y);
      parts.push('<circle cx="' + gx.toFixed(1) + '" cy="' + gy.toFixed(1) + '" r="8" fill="none" stroke="var(--status-warn)" stroke-width="1.5" stroke-dasharray="2 2"/>');
    }

    // Robot pose arrow
    const rx = mapX(tel ? (tel.x || 0) : 0);
    const ry = mapY(tel ? (tel.y || 0) : 0);
    const rawTheta = tel ? Number(tel.theta_deg) : 0;
    const headingDeg = Number.isFinite(rawTheta) ? (90 - rawTheta) : 0;
    parts.push(
      '<g transform="translate(' + rx.toFixed(1) + ',' + ry.toFixed(1) + ') rotate(' + headingDeg.toFixed(1) + ')">' +
      '<polygon points="0,-7 -5,5 5,5" fill="var(--status-safe)" stroke="var(--bg-surface)" stroke-width="1.2"/>' +
      '</g>'
    );

    parts.push('</svg>');
    return parts.join('');
  }

  /**
   * Compact Live Telemetry Sparkline (SVG).
   */
  function renderSparklineSvg(values, opts) {
    const cfg = opts || {};
    const w = Number(cfg.width || 160);
    const h = Number(cfg.height || 40);
    const color = cfg.color || 'var(--accent-primary)';
    const nums = (Array.isArray(values) ? values : []).map(Number).filter(Number.isFinite);
    const padX = 2;
    const padY = 4;

    if (nums.length < 2) {
      const midY = (h / 2).toFixed(1);
      return (
        '<svg class="lumi-spark-svg" viewBox="0 0 ' + w + ' ' + h + '" width="100%" height="' + h + '" aria-hidden="true">' +
        '<line x1="' + padX + '" y1="' + midY + '" x2="' + (w - padX) + '" y2="' + midY + '" stroke="var(--border-strong)" stroke-opacity="0.55" stroke-width="1.3" stroke-dasharray="3 3"/>' +
        '</svg>'
      );
    }

    const rawMin = cfg.min != null ? Number(cfg.min) : NaN;
    const rawMax = cfg.max != null ? Number(cfg.max) : NaN;
    const minV = Number.isFinite(rawMin) ? rawMin : Math.min.apply(null, nums);
    const maxV = Number.isFinite(rawMax) ? rawMax : Math.max.apply(null, nums);
    const range = Math.max(1e-6, maxV - minV);
    const innerW = w - padX * 2;
    const innerH = h - padY * 2;

    const coords = nums.map(function (v, idx) {
      const x = padX + (idx / (nums.length - 1)) * innerW;
      const y = padY + (1 - ((v - minV) / range)) * innerH;
      return [x.toFixed(1), y.toFixed(1)];
    });
    const linePts = coords.map(function (c) { return c[0] + ',' + c[1]; }).join(' ');
    const areaPts = padX + ',' + (h - padY) + ' ' + linePts + ' ' + (w - padX) + ',' + (h - padY);
    const last = coords[coords.length - 1];

    return (
      '<svg class="lumi-spark-svg" viewBox="0 0 ' + w + ' ' + h + '" width="100%" height="' + h + '" aria-hidden="true">' +
      '<line x1="' + padX + '" y1="' + (h - padY) + '" x2="' + (w - padX) + '" y2="' + (h - padY) + '" stroke="var(--border-hairline)" stroke-width="1"/>' +
      '<polygon points="' + areaPts + '" fill="' + color + '" opacity="0.14"/>' +
      '<polyline points="' + linePts + '" fill="none" stroke="' + color + '" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"/>' +
      '<circle cx="' + last[0] + '" cy="' + last[1] + '" r="5.2" fill="' + color + '" opacity="0.20"/>' +
      '<circle cx="' + last[0] + '" cy="' + last[1] + '" r="2.6" fill="' + color + '"/>' +
      '</svg>'
    );
  }

  /**
   * 12-LED ReSpeaker & Robot Expression Telemetry Ring (SVG).
   */
  function renderLedRingSvg(expression, fsmState, opts) {
    const cfg = opts || {};
    const size = Number(cfg.size || 88);
    const cx = size / 2;
    const cy = size / 2;
    const ringR = (size / 2) - 10;
    const st = String(fsmState || 'IDLE').toUpperCase();
    const expr = String(expression || 'NEUTRAL').toUpperCase();

    let colorVar = 'var(--accent-primary)';
    let activeCount = 12;
    if (st === 'ESTOP_LOCKED' || expr === 'ALERT' || expr === 'ANGRY') {
      colorVar = 'var(--status-danger)';
    } else if (st === 'LISTENING' || st === 'DEBOUNCING' || expr === 'HAPPY' || expr === 'GREETING') {
      colorVar = 'var(--status-safe)';
    } else if (st === 'PROCESSING' || expr === 'THINKING' || expr === 'CURIOUS') {
      colorVar = 'var(--status-warn)';
      activeCount = 8;
    } else if (st === 'PAUSED_MANUAL' || expr === 'SLEEPY') {
      colorVar = 'var(--text-muted)';
      activeCount = 4;
    }

    const parts = [];
    parts.push('<svg class="lumi-led-svg" viewBox="0 0 ' + size + ' ' + size + '" width="' + size + '" height="' + size + '" role="img" aria-label="Vòng 12 LED trạng thái ' + _esc(expr) + '">');
    parts.push('<circle cx="' + cx + '" cy="' + cy + '" r="' + (ringR - 8).toFixed(1) + '" fill="var(--bg-surface)" stroke="var(--border-strong)" stroke-opacity="0.55" stroke-width="1.1"/>');
    for (let i = 0; i < 12; i++) {
      const ang = ((i * 30) - 90) * Math.PI / 180;
      const lx = cx + ringR * Math.cos(ang);
      const ly = cy + ringR * Math.sin(ang);
      const lit = i < activeCount;
      parts.push('<circle cx="' + lx.toFixed(1) + '" cy="' + ly.toFixed(1) + '" r="3.2" fill="' + (lit ? colorVar : 'var(--bar-track)') + '" stroke="' + (lit ? 'none' : 'var(--border-strong)') + '" stroke-opacity="0.5" stroke-width="0.6"/>');
    }
    parts.push('<text x="' + cx + '" y="' + (cy + 3) + '" text-anchor="middle" fill="var(--text-primary)" font-size="8.5" font-weight="700" font-family="var(--font-mono)">' + _esc(expr.slice(0, 8)) + '</text>');
    parts.push('</svg>');
    return parts.join('');
  }

  return {
    renderLidarRadarSvg: renderLidarRadarSvg,
    renderStationMapSvg: renderStationMapSvg,
    renderSparklineSvg: renderSparklineSvg,
    renderLedRingSvg: renderLedRingSvg
  };
}));
