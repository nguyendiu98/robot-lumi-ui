/**
 * web/assets/js/lumi-galaxy-webgl.js
 * Autonomous Cinematic Milky Way WebGL Engine (60fps Pure WebGL + 2D Fallback + Shooting Stars).
 * Integrated from Downloads/2.html into Robot LUMI OS v10.0 Scenic Atmosphere Engine.
 * 100% Offline, Zero External CDN, Zero Emoji, Multi-Instance & Auto-Cleanup GPU Lifecycle.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory(root);
  } else {
    root.LumiGalaxyWebGL = factory(root);
  }
}(typeof self !== 'undefined' ? self : this, function (root) {
  'use strict';

  /* ==========================================================================
     1. 4 ASTRONOMICAL STUDIO PALETTES (EXACT GLSL UNIFORMS FROM 2.HTML)
     ========================================================================== */
  const THEMES = {
    classic: {
      id: 'classic',
      name: 'Ngân Hà Cổ Điển',
      swatches: ['#fde68a', '#60a5fa'],
      skyBottom: [0.008, 0.016, 0.043],
      skyTop:    [0.020, 0.036, 0.082],
      coreWarm:  [1.00, 0.85, 0.62],
      bandMid:   [0.44, 0.62, 0.94],
      bandOuter: [0.14, 0.22, 0.46],
      nebulaA:   [0.78, 0.32, 0.48],
      nebulaB:   [0.20, 0.64, 0.84]
    },
    arctic: {
      id: 'arctic',
      name: 'Đêm Bắc Cực',
      swatches: ['#a5f3fc', '#2563eb'],
      skyBottom: [0.006, 0.015, 0.042],
      skyTop:    [0.014, 0.038, 0.085],
      coreWarm:  [0.76, 0.94, 1.00],
      bandMid:   [0.24, 0.62, 0.96],
      bandOuter: [0.08, 0.22, 0.48],
      nebulaA:   [0.16, 0.82, 0.78],
      nebulaB:   [0.28, 0.46, 0.96]
    },
    violet: {
      id: 'violet',
      name: 'Tinh Vân Tím',
      swatches: ['#f0abfc', '#6366f1'],
      skyBottom: [0.014, 0.010, 0.038],
      skyTop:    [0.026, 0.018, 0.068],
      coreWarm:  [0.96, 0.78, 0.88],
      bandMid:   [0.54, 0.38, 0.92],
      bandOuter: [0.18, 0.14, 0.44],
      nebulaA:   [0.86, 0.30, 0.66],
      nebulaB:   [0.32, 0.56, 0.96]
    },
    gold: {
      id: 'gold',
      name: 'Ánh Vàng Vũ Trụ',
      swatches: ['#fcd34d', '#d97706'],
      skyBottom: [0.014, 0.012, 0.028],
      skyTop:    [0.026, 0.022, 0.048],
      coreWarm:  [1.00, 0.82, 0.48],
      bandMid:   [0.84, 0.56, 0.32],
      bandOuter: [0.24, 0.20, 0.38],
      nebulaA:   [0.92, 0.46, 0.24],
      nebulaB:   [0.44, 0.58, 0.86]
    }
  };

  const PALETTE_LIST = [THEMES.classic, THEMES.arctic, THEMES.violet, THEMES.gold];

  /* ==========================================================================
     2. GLSL SHADERS — PASS 1: CONTINUOUSLY FLOWING MILKY WAY BAND
     ========================================================================== */
  const BG_VERT_SRC = [
    'attribute vec2 a_pos;',
    'varying vec2 v_uv;',
    'void main() {',
    '  v_uv = a_pos * 0.5 + 0.5;',
    '  gl_Position = vec4(a_pos, 0.0, 1.0);',
    '}'
  ].join('\n');

  const BG_FRAG_SRC = [
    'precision highp float;',
    'varying vec2 v_uv;',
    'uniform vec2 u_resolution;',
    'uniform float u_time;',
    'uniform vec2 u_camOffset;',
    'uniform float u_angle;',
    'uniform vec3 u_skyBottom;',
    'uniform vec3 u_skyTop;',
    'uniform vec3 u_coreWarm;',
    'uniform vec3 u_bandMid;',
    'uniform vec3 u_bandOuter;',
    'uniform vec3 u_nebulaA;',
    'uniform vec3 u_nebulaB;',
    'float hash(vec2 p) {',
    '  p = fract(p * vec2(123.34, 456.21));',
    '  p += dot(p, p + 45.32);',
    '  return fract(p.x * p.y);',
    '}',
    'float noise(vec2 p) {',
    '  vec2 i = floor(p);',
    '  vec2 f = fract(p);',
    '  vec2 u = f * f * (3.0 - 2.0 * f);',
    '  float a = hash(i);',
    '  float b = hash(i + vec2(1.0, 0.0));',
    '  float c = hash(i + vec2(0.0, 1.0));',
    '  float d = hash(i + vec2(1.0, 1.0));',
    '  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);',
    '}',
    'const mat2 ROT = mat2(0.80, -0.60, 0.60, 0.80);',
    'float fbm(vec2 p) {',
    '  float v = 0.0;',
    '  float a = 0.5;',
    '  for (int i = 0; i < 6; i++) {',
    '    v += a * noise(p);',
    '    p = ROT * p * 2.02 + vec2(17.1, 31.7);',
    '    a *= 0.5;',
    '  }',
    '  return v;',
    '}',
    'float ridgedFbm(vec2 p) {',
    '  float v = 0.0;',
    '  float a = 0.52;',
    '  for (int i = 0; i < 5; i++) {',
    '    float n = 1.0 - abs(noise(p) * 2.0 - 1.0);',
    '    v += a * n * n;',
    '    p = ROT * p * 2.10 + vec2(9.2, 13.4);',
    '    a *= 0.48;',
    '  }',
    '  return v;',
    '}',
    'void main() {',
    '  vec2 uv = (gl_FragCoord.xy - 0.5 * u_resolution.xy) / min(u_resolution.x, u_resolution.y);',
    '  uv -= u_camOffset * 0.055;',
    '  float skyGrad = smoothstep(-0.1, 1.05, v_uv.y);',
    '  vec3 col = mix(u_skyBottom, u_skyTop, skyGrad);',
    '  float c = cos(u_angle);',
    '  float s = sin(u_angle);',
    '  vec2 p = vec2(uv.x * c + uv.y * s, -uv.x * s + uv.y * c);',
    '  float curve = 0.055 * sin(p.x * 2.0 - 0.35 + u_time * 0.04) + 0.024 * cos(p.x * 4.1 + 0.7);',
    '  float y = p.y - curve;',
    '  vec2 flow1 = vec2(u_time * 0.032, -u_time * 0.010);',
    '  vec2 flow2 = vec2(-u_time * 0.018, u_time * 0.014);',
    '  vec2 q = vec2(fbm(p * 1.85 + flow1), fbm(p * 1.85 + vec2(5.2, 1.3) + flow2));',
    '  vec2 warped = p * 2.25 + (q - 0.5) * 0.82;',
    '  float coreShift = sin(u_time * 0.08) * 0.06;',
    '  float coreDist = length(vec2((p.x + 0.14 + coreShift) * 0.88, y * 1.75));',
    '  float coreMask = exp(-coreDist * coreDist * 2.8);',
    '  float bandWidth = 0.18 + 0.10 * coreMask + 0.025 * sin(p.x * 2.8 + u_time * 0.05);',
    '  float wideHalo = exp(-(y * y) / (bandWidth * bandWidth * 2.1));',
    '  float mainBand = exp(-(y * y) / (bandWidth * bandWidth * 0.65));',
    '  float innerSpine = exp(-(y * y) / (bandWidth * bandWidth * 0.16));',
    '  float cloud1 = fbm(warped * 1.3 + flow1 * 1.15);',
    '  float cloud2 = fbm(warped * 3.0 + flow2 * 0.85);',
    '  float starClouds = smoothstep(0.24, 0.86, cloud1 * 0.62 + cloud2 * 0.38);',
    '  vec2 dustCoord = vec2(p.x * 2.15, y * 4.9) + (q - 0.5) * 1.05 + flow1 * 0.9;',
    '  float riftNoise = ridgedFbm(dustCoord);',
    '  float riftDetail = fbm(dustCoord * 2.3 + vec2(3.1, 7.4));',
    '  float riftMask = smoothstep(0.38, 0.80, riftNoise * 0.74 + riftDetail * 0.26);',
    '  float equatorFocus = exp(-(y * y) / (0.010 + 0.011 * coreMask));',
    '  float dustAbsorption = clamp(riftMask * equatorFocus * 1.08, 0.0, 0.93);',
    '  float fineDust = smoothstep(0.56, 0.88, ridgedFbm(warped * 2.7 + vec2(11.4, 2.7))) * mainBand * 0.38;',
    '  float totalDust = clamp(dustAbsorption + fineDust, 0.0, 0.94);',
    '  vec3 bandLight = vec3(0.0);',
    '  bandLight += u_bandOuter * wideHalo * (0.28 + 0.72 * cloud1) * 0.62;',
    '  bandLight += u_bandMid * mainBand * starClouds * 0.86;',
    '  bandLight += u_coreWarm * (coreMask * 0.88 + innerSpine * 0.26) * (0.45 + 0.55 * cloud2);',
    '  float nebA = smoothstep(0.58, 0.86, fbm(warped * 2.5 + vec2(4.2, -2.1) + flow2 * 0.6)) * mainBand * (0.4 + 0.6 * coreMask);',
    '  float nebB = smoothstep(0.60, 0.88, fbm(warped * 2.1 - vec2(6.5, 3.8) + flow1 * 0.5)) * wideHalo * 0.5;',
    '  bandLight += u_nebulaA * nebA * 0.30;',
    '  bandLight += u_nebulaB * nebB * 0.22;',
    '  vec3 dustEdgeGlow = u_coreWarm * dustAbsorption * (1.0 - dustAbsorption) * 0.26 * mainBand;',
    '  col += bandLight * (1.0 - totalDust) + dustEdgeGlow;',
    '  col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);',
    '  float vig = 1.0 - dot(v_uv - 0.5, v_uv - 0.5) * 0.48;',
    '  col *= clamp(vig, 0.68, 1.0);',
    '  col += (hash(gl_FragCoord.xy + fract(u_time)) - 0.5) / 255.0;',
    '  gl_FragColor = vec4(col, 1.0);',
    '}'
  ].join('\n');

  /* ==========================================================================
     3. GLSL SHADERS — PASS 2: 12,500+ CRISP AUTONOMOUSLY DRIFTING STARS
     ========================================================================== */
  const STAR_VERT_SRC = [
    'precision highp float;',
    'attribute vec2 a_pos;',
    'attribute float a_size;',
    'attribute vec3 a_color;',
    'attribute float a_depth;',
    'attribute float a_phase;',
    'attribute float a_hero;',
    'uniform vec2 u_resolution;',
    'uniform float u_dpr;',
    'uniform float u_time;',
    'uniform vec2 u_camOffset;',
    'uniform float u_angle;',
    'uniform float u_brightness;',
    'varying vec3 v_color;',
    'varying float v_alpha;',
    'varying float v_hero;',
    'void main() {',
    '  float driftX = u_time * (0.012 + a_depth * 0.038);',
    '  float driftY = sin(u_time * 0.09 + a_depth * 2.5) * 0.012 * a_depth;',
    '  float spanX = 3.2;',
    '  float gx = mod(a_pos.x - driftX + spanX * 0.5, spanX) - spanX * 0.5;',
    '  float gy = a_pos.y + driftY;',
    '  float c = cos(-u_angle);',
    '  float s = sin(-u_angle);',
    '  vec2 pos = vec2(gx * c - gy * s, gx * s + gy * c);',
    '  pos -= u_camOffset * (0.025 + a_depth * 0.095);',
    '  float minDim = min(u_resolution.x, u_resolution.y);',
    '  vec2 clipPos = pos * (minDim / u_resolution.xy) * 2.0;',
    '  gl_Position = vec4(clipPos, 0.0, 1.0);',
    '  float speed = 1.4 + fract(a_phase * 17.3) * 2.8;',
    '  float twinkle = 0.72 + 0.28 * sin(u_time * speed + a_phase * 6.2831);',
    '  float ptSize = a_size * u_dpr * (a_hero > 0.5 ? 2.6 : 1.0);',
    '  gl_PointSize = clamp(ptSize, 1.0, 22.0 * u_dpr);',
    '  v_color = a_color;',
    '  v_alpha = twinkle * (0.48 + 0.52 * a_depth) * u_brightness;',
    '  v_hero = a_hero;',
    '}'
  ].join('\n');

  const STAR_FRAG_SRC = [
    'precision highp float;',
    'varying vec3 v_color;',
    'varying float v_alpha;',
    'varying float v_hero;',
    'void main() {',
    '  vec2 uv = gl_PointCoord - 0.5;',
    '  float d = length(uv);',
    '  if (d > 0.5) discard;',
    '  if (v_hero > 0.5) {',
    '    float core = exp(-d * d * 95.0);',
    '    float halo = exp(-d * d * 16.0) * 0.30;',
    '    float intensity = core + halo;',
    '    vec3 finalCol = mix(v_color, vec3(1.0), clamp(core * 1.35, 0.0, 1.0));',
    '    gl_FragColor = vec4(finalCol * intensity * v_alpha, intensity * v_alpha);',
    '  } else {',
    '    float core = exp(-d * d * 28.0);',
    '    vec3 finalCol = mix(v_color, vec3(1.0), core * 0.58);',
    '    gl_FragColor = vec4(finalCol * core * v_alpha, core * v_alpha);',
    '  }',
    '}'
  ].join('\n');

  function gaussian() {
    let u = 0;
    let v = 0;
    while (u === 0) u = Math.random();
    while (v === 0) v = Math.random();
    return Math.sqrt(-2.0 * Math.log(u)) * Math.cos(2.0 * Math.PI * v);
  }

  function pickSpectralColor() {
    const r = Math.random();
    if (r < 0.24) return [0.72, 0.85, 1.00];
    if (r < 0.66) return [0.97, 0.98, 1.00];
    if (r < 0.88) return [1.00, 0.91, 0.76];
    return [1.00, 0.78, 0.58];
  }

  function sanitizeOptions(raw) {
    const o = raw || {};
    const pal = String(o.theme || o.palette || 'classic').toLowerCase();
    const spd = Number(o.speed);
    const br = Number(o.starBrightness !== undefined ? o.starBrightness : o.brightness);
    return {
      theme: THEMES[pal] ? pal : 'classic',
      speed: Number.isFinite(spd) ? Math.max(0.2, Math.min(2.5, spd)) : 1.0,
      starBrightness: Number.isFinite(br) ? Math.max(0.4, Math.min(1.6, br)) : 1.0,
      paused: Boolean(o.paused),
      interactiveMeteors: Boolean(o.interactiveMeteors)
    };
  }

  function getPalette(id) {
    return THEMES[String(id || 'classic').toLowerCase()] || THEMES.classic;
  }

  function createGalaxyRenderer(container, initialOpts) {
    if (!container || typeof document === 'undefined') return null;

    const state = sanitizeOptions(initialOpts);
    const reducedMotion = Boolean(
      typeof window !== 'undefined' &&
      window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );

    const host = document.createElement('div');
    host.className = 'lumi-galaxy-host';

    const glLayer = document.createElement('canvas');
    glLayer.className = 'lumi-galaxy-layer lumi-galaxy-gl';
    glLayer.setAttribute('aria-hidden', 'true');

    const meteorLayer = document.createElement('canvas');
    meteorLayer.className = 'lumi-galaxy-layer lumi-galaxy-meteors';
    meteorLayer.setAttribute('aria-hidden', 'true');

    host.appendChild(glLayer);
    host.appendChild(meteorLayer);
    container.innerHTML = '';
    container.appendChild(host);

    const mCtx = meteorLayer.getContext('2d');
    const gl = glLayer.getContext('webgl', {
      alpha: false,
      antialias: false,
      depth: false,
      preserveDrawingBuffer: false,
      powerPreference: 'high-performance'
    });

    const isWebGL = Boolean(gl);
    const fallbackCtx = isWebGL ? null : glLayer.getContext('2d');

    let width = container.clientWidth || window.innerWidth || 1280;
    let height = container.clientHeight || window.innerHeight || 720;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    const mouse = { targetX: 0, targetY: 0, x: 0, y: 0 };
    const meteors = [];
    let nextMeteorTimer = 1.8;
    let rafId = null;
    let destroyed = false;
    let lastTime = 0;
    let simTime = 0;

    let bgProgram = null;
    let starProgram = null;
    let quadBuf = null;
    let starBuf = null;
    let bgLoc = null;
    let starLoc = null;
    const STAR_COUNT = 12500;
    const FLOATS_PER_STAR = 9;
    const fallbackStars = [];

    function spawnMeteor(originX, originY) {
      if (destroyed || width < 40 || height < 40) return;
      const hasOrigin = typeof originX === 'number' && typeof originY === 'number';
      const x = hasOrigin ? originX : width * (0.12 + Math.random() * 0.76);
      const y = hasOrigin ? originY : height * (0.05 + Math.random() * 0.42);
      const dir = Math.random() < 0.5 ? 1 : -1;
      const angle = (0.35 + Math.random() * 0.45) * dir;
      const speed = 760 + Math.random() * 520;
      meteors.push({
        x: x,
        y: y,
        vx: Math.sin(angle) * speed,
        vy: Math.cos(angle) * speed * 0.72 + 210,
        length: 105 + Math.random() * 115,
        life: 0,
        maxLife: 0.52 + Math.random() * 0.42
      });
    }

    function updateAndDrawMeteors(dt, effectivePaused) {
      if (!mCtx) return;
      mCtx.clearRect(0, 0, width, height);
      if (!effectivePaused) {
        nextMeteorTimer -= dt * state.speed;
        if (nextMeteorTimer <= 0) {
          spawnMeteor();
          nextMeteorTimer = 2.5 + Math.random() * 2.5;
        }
      }
      for (let i = meteors.length - 1; i >= 0; i--) {
        const m = meteors[i];
        if (!effectivePaused) {
          m.life += dt;
          m.x += m.vx * dt;
          m.y += m.vy * dt;
        }
        if (m.life >= m.maxLife) {
          meteors.splice(i, 1);
          continue;
        }
        const progress = m.life / m.maxLife;
        const alpha = Math.sin(progress * Math.PI) * 0.85;
        const spd = Math.hypot(m.vx, m.vy) || 1;
        const tx = m.x - (m.vx / spd) * m.length;
        const ty = m.y - (m.vy / spd) * m.length;

        const grad = mCtx.createLinearGradient(m.x, m.y, tx, ty);
        grad.addColorStop(0, 'rgba(255, 255, 255, ' + alpha + ')');
        grad.addColorStop(0.18, 'rgba(198, 226, 255, ' + (alpha * 0.55) + ')');
        grad.addColorStop(1, 'rgba(147, 197, 253, 0)');

        mCtx.strokeStyle = grad;
        mCtx.lineWidth = 1.25;
        mCtx.lineCap = 'round';
        mCtx.beginPath();
        mCtx.moveTo(m.x, m.y);
        mCtx.lineTo(tx, ty);
        mCtx.stroke();
      }
    }

    function initWebGL() {
      function compileShader(type, src) {
        const s = gl.createShader(type);
        gl.shaderSource(s, src);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
          return null;
        }
        return s;
      }
      function createProgram(vsSrc, fsSrc) {
        const vs = compileShader(gl.VERTEX_SHADER, vsSrc);
        const fs = compileShader(gl.FRAGMENT_SHADER, fsSrc);
        if (!vs || !fs) return null;
        const p = gl.createProgram();
        gl.attachShader(p, vs);
        gl.attachShader(p, fs);
        gl.linkProgram(p);
        if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return null;
        return p;
      }

      bgProgram = createProgram(BG_VERT_SRC, BG_FRAG_SRC);
      starProgram = createProgram(STAR_VERT_SRC, STAR_FRAG_SRC);
      if (!bgProgram || !starProgram) return false;

      quadBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([
        -1, -1, 1, -1, -1, 1,
        -1, 1, 1, -1, 1, 1
      ]), gl.STATIC_DRAW);

      const starData = new Float32Array(STAR_COUNT * FLOATS_PER_STAR);
      for (let i = 0; i < STAR_COUNT; i++) {
        const idx = i * FLOATS_PER_STAR;
        const isBandStar = Math.random() < 0.72;
        let x;
        let y;
        if (isBandStar) {
          x = (Math.random() - 0.5) * 3.2;
          const curve = 0.055 * Math.sin(x * 2.0 - 0.35) + 0.024 * Math.cos(x * 4.1 + 0.7);
          const spread = 0.15 + 0.08 * Math.exp(-Math.pow((x + 0.14) * 1.1, 2));
          y = curve + gaussian() * spread;
          if (Math.abs(y - curve) < 0.028 && Math.random() < 0.45) {
            y += (y > curve ? 1 : -1) * (0.04 + Math.random() * 0.08);
          }
        } else {
          x = (Math.random() - 0.5) * 3.2;
          y = (Math.random() - 0.5) * 2.5;
        }
        const isHero = i < 42 ? 1.0 : 0.0;
        const size = isHero > 0.5
          ? (2.4 + Math.random() * 1.8)
          : (1.0 + Math.pow(Math.random(), 4.5) * 2.4);
        const col = pickSpectralColor();
        const depth = isHero > 0.5 ? (0.65 + Math.random() * 0.35) : (0.15 + Math.random() * 0.85);
        const phase = Math.random();

        starData[idx + 0] = x;
        starData[idx + 1] = y;
        starData[idx + 2] = size;
        starData[idx + 3] = col[0];
        starData[idx + 4] = col[1];
        starData[idx + 5] = col[2];
        starData[idx + 6] = depth;
        starData[idx + 7] = phase;
        starData[idx + 8] = isHero;
      }

      starBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, starBuf);
      gl.bufferData(gl.ARRAY_BUFFER, starData, gl.STATIC_DRAW);

      bgLoc = {
        a_pos: gl.getAttribLocation(bgProgram, 'a_pos'),
        u_resolution: gl.getUniformLocation(bgProgram, 'u_resolution'),
        u_time: gl.getUniformLocation(bgProgram, 'u_time'),
        u_camOffset: gl.getUniformLocation(bgProgram, 'u_camOffset'),
        u_angle: gl.getUniformLocation(bgProgram, 'u_angle'),
        u_skyBottom: gl.getUniformLocation(bgProgram, 'u_skyBottom'),
        u_skyTop: gl.getUniformLocation(bgProgram, 'u_skyTop'),
        u_coreWarm: gl.getUniformLocation(bgProgram, 'u_coreWarm'),
        u_bandMid: gl.getUniformLocation(bgProgram, 'u_bandMid'),
        u_bandOuter: gl.getUniformLocation(bgProgram, 'u_bandOuter'),
        u_nebulaA: gl.getUniformLocation(bgProgram, 'u_nebulaA'),
        u_nebulaB: gl.getUniformLocation(bgProgram, 'u_nebulaB')
      };

      starLoc = {
        a_pos: gl.getAttribLocation(starProgram, 'a_pos'),
        a_size: gl.getAttribLocation(starProgram, 'a_size'),
        a_color: gl.getAttribLocation(starProgram, 'a_color'),
        a_depth: gl.getAttribLocation(starProgram, 'a_depth'),
        a_phase: gl.getAttribLocation(starProgram, 'a_phase'),
        a_hero: gl.getAttribLocation(starProgram, 'a_hero'),
        u_resolution: gl.getUniformLocation(starProgram, 'u_resolution'),
        u_dpr: gl.getUniformLocation(starProgram, 'u_dpr'),
        u_time: gl.getUniformLocation(starProgram, 'u_time'),
        u_camOffset: gl.getUniformLocation(starProgram, 'u_camOffset'),
        u_angle: gl.getUniformLocation(starProgram, 'u_angle'),
        u_brightness: gl.getUniformLocation(starProgram, 'u_brightness')
      };
      return true;
    }

    function initFallback2D() {
      for (let i = 0; i < 900; i++) {
        const col = pickSpectralColor();
        fallbackStars.push({
          x: Math.random(),
          y: Math.random(),
          size: 0.6 + Math.pow(Math.random(), 3) * 1.8,
          depth: 0.2 + Math.random() * 0.8,
          phase: Math.random() * Math.PI * 2,
          color: 'rgb(' + Math.round(col[0] * 255) + ',' + Math.round(col[1] * 255) + ',' + Math.round(col[2] * 255) + ')'
        });
      }
    }

    function renderFallback2D() {
      if (!fallbackCtx) return;
      const ctx = fallbackCtx;
      const grad = ctx.createLinearGradient(0, height, 0, 0);
      grad.addColorStop(0, '#02040b');
      grad.addColorStop(1, '#060b18');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, width, height);

      ctx.save();
      ctx.translate(width * 0.5, height * 0.5);
      ctx.rotate(-0.58 + Math.sin(simTime * 0.08) * 0.03);
      const rad = Math.max(width, height) * 0.65;
      const bandGrad = ctx.createRadialGradient(0, 0, 10, 0, 0, rad);
      bandGrad.addColorStop(0, 'rgba(255, 215, 155, 0.24)');
      bandGrad.addColorStop(0.35, 'rgba(110, 155, 240, 0.16)');
      bandGrad.addColorStop(1, 'rgba(2, 4, 11, 0)');
      ctx.scale(1.6, 0.36);
      ctx.fillStyle = bandGrad;
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      for (let i = 0; i < fallbackStars.length; i++) {
        const s = fallbackStars[i];
        const sx = (((s.x - simTime * 0.008 * s.depth) % 1) + 1) % 1 * width;
        const sy = (((s.y + simTime * 0.004 * s.depth) % 1) + 1) % 1 * height;
        const alpha = (0.45 + 0.55 * Math.sin(simTime * 2.0 + s.phase)) * state.starBrightness;
        ctx.globalAlpha = Math.min(1, alpha);
        ctx.fillStyle = s.color;
        ctx.beginPath();
        ctx.arc(sx, sy, s.size, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }

    function resize() {
      if (destroyed) return;
      width = container.clientWidth || window.innerWidth || 1280;
      height = container.clientHeight || window.innerHeight || 720;
      dpr = Math.min(window.devicePixelRatio || 1, 2);

      glLayer.width = Math.max(1, Math.floor(width * dpr));
      glLayer.height = Math.max(1, Math.floor(height * dpr));
      if (isWebGL && gl) {
        gl.viewport(0, 0, glLayer.width, glLayer.height);
      } else if (fallbackCtx) {
        fallbackCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }

      meteorLayer.width = Math.max(1, Math.floor(width * dpr));
      meteorLayer.height = Math.max(1, Math.floor(height * dpr));
      if (mCtx) {
        mCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
    }

    const webglReady = isWebGL ? initWebGL() : false;
    if (!webglReady) {
      initFallback2D();
    }

    function drawFrame(now) {
      if (destroyed) return;
      rafId = requestAnimationFrame(drawFrame);
      if (document.visibilityState === 'hidden') {
        lastTime = 0;
        return;
      }

      if (!lastTime) lastTime = now;
      const dt = Math.min((now - lastTime) / 1000, 0.05);
      lastTime = now;

      const effectivePaused = state.paused || reducedMotion;
      if (!effectivePaused) {
        simTime += dt * state.speed;
      }

      mouse.x += (mouse.targetX - mouse.x) * 0.04;
      mouse.y += (mouse.targetY - mouse.y) * 0.04;

      const autoCamX = Math.sin(simTime * 0.13) * 0.32 + Math.cos(simTime * 0.07) * 0.16;
      const autoCamY = Math.cos(simTime * 0.11) * 0.24 + Math.sin(simTime * 0.06) * 0.12;
      const camX = autoCamX + mouse.x * 0.45;
      const camY = autoCamY + mouse.y * 0.45;
      const bandAngle = (35.0 * Math.PI) / 180 + Math.sin(simTime * 0.065) * 0.035;

      if (webglReady && gl && !gl.isContextLost()) {
        const theme = getPalette(state.theme);

        gl.disable(gl.BLEND);
        gl.useProgram(bgProgram);
        gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
        gl.enableVertexAttribArray(bgLoc.a_pos);
        gl.vertexAttribPointer(bgLoc.a_pos, 2, gl.FLOAT, false, 0, 0);

        gl.uniform2f(bgLoc.u_resolution, glLayer.width, glLayer.height);
        gl.uniform1f(bgLoc.u_time, simTime);
        gl.uniform2f(bgLoc.u_camOffset, camX, camY);
        gl.uniform1f(bgLoc.u_angle, bandAngle);

        gl.uniform3fv(bgLoc.u_skyBottom, theme.skyBottom);
        gl.uniform3fv(bgLoc.u_skyTop, theme.skyTop);
        gl.uniform3fv(bgLoc.u_coreWarm, theme.coreWarm);
        gl.uniform3fv(bgLoc.u_bandMid, theme.bandMid);
        gl.uniform3fv(bgLoc.u_bandOuter, theme.bandOuter);
        gl.uniform3fv(bgLoc.u_nebulaA, theme.nebulaA);
        gl.uniform3fv(bgLoc.u_nebulaB, theme.nebulaB);
        gl.drawArrays(gl.TRIANGLES, 0, 6);

        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
        gl.useProgram(starProgram);
        gl.bindBuffer(gl.ARRAY_BUFFER, starBuf);
        const strideBytes = FLOATS_PER_STAR * 4;

        gl.enableVertexAttribArray(starLoc.a_pos);
        gl.vertexAttribPointer(starLoc.a_pos, 2, gl.FLOAT, false, strideBytes, 0);
        gl.enableVertexAttribArray(starLoc.a_size);
        gl.vertexAttribPointer(starLoc.a_size, 1, gl.FLOAT, false, strideBytes, 8);
        gl.enableVertexAttribArray(starLoc.a_color);
        gl.vertexAttribPointer(starLoc.a_color, 3, gl.FLOAT, false, strideBytes, 12);
        gl.enableVertexAttribArray(starLoc.a_depth);
        gl.vertexAttribPointer(starLoc.a_depth, 1, gl.FLOAT, false, strideBytes, 24);
        gl.enableVertexAttribArray(starLoc.a_phase);
        gl.vertexAttribPointer(starLoc.a_phase, 1, gl.FLOAT, false, strideBytes, 28);
        gl.enableVertexAttribArray(starLoc.a_hero);
        gl.vertexAttribPointer(starLoc.a_hero, 1, gl.FLOAT, false, strideBytes, 32);

        gl.uniform2f(starLoc.u_resolution, glLayer.width, glLayer.height);
        gl.uniform1f(starLoc.u_dpr, dpr);
        gl.uniform1f(starLoc.u_time, simTime);
        gl.uniform2f(starLoc.u_camOffset, camX, camY);
        gl.uniform1f(starLoc.u_angle, bandAngle);
        gl.uniform1f(starLoc.u_brightness, state.starBrightness);
        gl.drawArrays(gl.POINTS, 0, STAR_COUNT);
      } else {
        renderFallback2D();
      }

      updateAndDrawMeteors(dt, effectivePaused);
    }

    function onMouseMove(e) {
      if (width <= 0 || height <= 0) return;
      mouse.targetX = (e.clientX / width - 0.5) * 2.0;
      mouse.targetY = -(e.clientY / height - 0.5) * 2.0;
    }

    function onMouseLeave() {
      mouse.targetX = 0;
      mouse.targetY = 0;
    }

    function onPointerDown(e) {
      if (!state.interactiveMeteors) return;
      const rect = host.getBoundingClientRect();
      spawnMeteor(e.clientX - rect.left, e.clientY - rect.top);
    }

    function onContextLost(e) {
      e.preventDefault();
    }

    window.addEventListener('resize', resize);
    window.addEventListener('mousemove', onMouseMove, { passive: true });
    document.addEventListener('mouseleave', onMouseLeave);
    if (state.interactiveMeteors) {
      host.addEventListener('pointerdown', onPointerDown);
    }
    glLayer.addEventListener('webglcontextlost', onContextLost, false);

    resize();
    rafId = requestAnimationFrame(drawFrame);

    return {
      update: function (nextOpts) {
        if (destroyed) return;
        const clean = sanitizeOptions(Object.assign({}, state, nextOpts || {}));
        state.theme = clean.theme;
        state.speed = clean.speed;
        state.starBrightness = clean.starBrightness;
        state.paused = clean.paused;
      },
      resize: resize,
      spawnMeteor: spawnMeteor,
      destroy: function () {
        if (destroyed) return;
        destroyed = true;
        if (rafId !== null) {
          cancelAnimationFrame(rafId);
          rafId = null;
        }
        window.removeEventListener('resize', resize);
        window.removeEventListener('mousemove', onMouseMove);
        document.removeEventListener('mouseleave', onMouseLeave);
        host.removeEventListener('pointerdown', onPointerDown);
        glLayer.removeEventListener('webglcontextlost', onContextLost);
        if (gl && !gl.isContextLost()) {
          try {
            if (quadBuf) gl.deleteBuffer(quadBuf);
            if (starBuf) gl.deleteBuffer(starBuf);
            if (bgProgram) gl.deleteProgram(bgProgram);
            if (starProgram) gl.deleteProgram(starProgram);
          } catch (_e) {}
        }
        if (host.parentNode) {
          host.parentNode.removeChild(host);
        }
      }
    };
  }

  return {
    THEMES: THEMES,
    PALETTE_LIST: PALETTE_LIST,
    getPalette: getPalette,
    sanitizeOptions: sanitizeOptions,
    createGalaxyRenderer: createGalaxyRenderer
  };
}));
