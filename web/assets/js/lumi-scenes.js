/**
 * web/assets/js/lumi-scenes.js
 * 10 Museum-Grade Light & Dark Scenic Atmosphere Themes & Procedural Vector Artwork Studio (v10.3).
 * 100% Offline, Pure Safe Inline SVG Vector Art (0 Emoji, 0 External CDN, WCAG 2.2 AAA).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory(root);
  } else {
    root.LumiScenes = factory(root);
  }
}(typeof self !== 'undefined' ? self : this, function (root) {
  'use strict';

  const STORAGE_KEY = 'lumi_scene_config_v2';

  const DEFAULT_CONFIG = {
    scene_id: 'daylight-slate',
    intensity: 'off',
    surface_style: 'solid',
    motion: false,
    auto_schedule: false,
    day_scene_id: 'daylight-slate',
    night_scene_id: 'obsidian-core',
    day_start_hour: 6,
    night_start_hour: 18,
    contrast: 'standard',
    sync_kiosk: true,
    galaxy_palette: 'classic',
    galaxy_speed: 1.0,
    galaxy_brightness: 1.0
  };

  const VALID_GALAXY_PALETTES = {
    classic: true,
    arctic: true,
    violet: true,
    gold: true
  };

  const SCENES = [
    {
      id: 'daylight-slate',
      name: 'Sáng Tinh khiết Google',
      shortName: 'Sáng Tinh khiết',
      mode: 'light',
      category: 'Chuẩn Google',
      tagline: 'Nền trắng #FFFFFF · Thẻ Tonal #F0F4F9 & Google Blue',
      description: 'Không gian sáng tinh khiết chuẩn Google & Gemini với bề mặt sắc độ êm #F0F4F9 trên nền trắng #FFFFFF, tập trung tối đa cho công việc và đọc dữ liệu.',
      themeColor: '#FFFFFF',
      swatches: ['#FFFFFF', '#0842A0', '#D3E3FD'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'hanoi-sunrise',
      name: 'Bình minh Hồ Tây',
      shortName: 'Bình minh Hồ Tây',
      mode: 'light',
      category: 'Cảnh sắc Hà Nội',
      tagline: 'Chùa Trấn Quốc 11 tầng · Cầu Nhật Tân & Sen Hồ Tây',
      description: 'Tia nắng rạng đông rẽ mây trên mặt Hồ Tây, bóng tháp cổ Chùa Trấn Quốc, cầu dây văng Nhật Tân, cành liễu rủ và đầm sen nở sớm.',
      themeColor: '#FFF7EE',
      swatches: ['#FFF7EE', '#7C2D12', '#F59E0B'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'spring-blossom',
      name: 'Xuân Hoa Đào Hà Nội',
      shortName: 'Xuân Hoa Đào',
      mode: 'light',
      category: 'Mùa lễ hội',
      tagline: 'Cành đào cổ thụ · Khánh lụa đỏ & Chim én mùa xuân',
      description: 'Cành đào cổ thụ nở rộ với từng cánh hoa khía tinh xảo, nhụy vàng, khánh lụa đỏ đung đưa và đàn chim én lượn trong sương xuân.',
      themeColor: '#FDF4F7',
      swatches: ['#FDF4F7', '#831843', '#F472B6'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'bamboo-mist',
      name: 'Rừng Trúc Sương Sớm',
      shortName: 'Rừng Trúc Sương',
      mode: 'light',
      category: 'Thiên nhiên Dịu mắt',
      tagline: 'Thủy mặc Yên Tử · Cầu đá cong & Đàn hạc trong sương',
      description: 'Rừng trúc nhiều tầng lá mảnh rì rào, cầu đá cổ và lầu vọng nguyệt ẩn hiện giữa dãy núi thủy mặc cùng đàn hạc trắng bay ngang.',
      themeColor: '#EFF7F3',
      swatches: ['#EFF7F3', '#0D5037', '#34D399'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'halong-breeze',
      name: 'Biển Xanh Hạ Long',
      shortName: 'Biển Hạ Long',
      mode: 'light',
      category: 'Di sản Biển đảo',
      tagline: 'Hòn Trống Mái · Thuyền buồm cánh dơi & Sóng thủy ba',
      description: 'Kỳ quan đá vôi Hòn Trống Mái nổi bật trên vịnh xanh, thuyền buồm cánh dơi truyền thống và hoa văn sóng nước thủy ba lấp lánh.',
      themeColor: '#EEF7FC',
      swatches: ['#EEF7FC', '#0B4A6F', '#38BDF8'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'obsidian-core',
      name: 'Tối Dịu Gemini',
      shortName: 'Tối Gemini',
      mode: 'dark',
      category: 'Chuẩn Gemini',
      tagline: 'Nền than dịu #131314 · Bề mặt #1E1F20 & Xanh #A8C7FA',
      description: 'Giao diện tối chuẩn Gemini với độ tương phản êm mắt #131314 / #1E1F20, phù hợp làm việc ban đêm và phòng điều khiển ánh sáng yếu.',
      themeColor: '#131314',
      swatches: ['#131314', '#A8C7FA', '#6DD58C'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'mid-autumn-night',
      name: 'Trung thu Đêm Hội Vàng Cam',
      shortName: 'Trung thu Hội',
      mode: 'dark',
      category: 'Lễ hội Việt Nam',
      tagline: 'Trời vàng cam rực rỡ · Đèn lồng đỏ, múa lân & Sông hoa đăng',
      description: 'Đêm hội Trung thu rực sáng sắc vàng cam lễ hội với trăng rằm cây đa, đèn lồng đỏ, đèn ông sao, pháo hoa vàng, bến múa lân, cầu cong và dòng sông dày đặc hoa đăng.',
      themeColor: '#1A0A07',
      swatches: ['#1A0A07', '#FFD166', '#DC2626'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'hoian-lanterns',
      name: 'Phố cổ Hội An Chạng vạng',
      shortName: 'Phố Hội An',
      mode: 'dark',
      category: 'Di sản Phố cổ',
      tagline: 'Góc phố 3D · Giờ xanh chạng vạng, tường vàng cửa chớp xanh & hoa giấy',
      description: 'Góc nhìn chiều sâu con phố đi bộ Hội An giờ xanh chạng vạng với hai dãy nhà cổ tường vàng cửa chớp xanh ngọc, giàn hoa giấy rủ, tán đèn lồng đa sắc và mặt đá lát phản quang.',
      themeColor: '#0A131E',
      swatches: ['#0A131E', '#F7C968', '#EC4899'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'aurora-borealis',
      name: 'Đêm Cực quang Bắc cực',
      shortName: 'Đêm Cực quang',
      mode: 'dark',
      category: 'Kỳ quan Thiên nhiên',
      tagline: '5 tầng rèm cực quang · Làng gỗ vịnh băng & Núi tuyết pha lê',
      description: 'Năm tầng rèm cực quang lục – lam – tím với 70 tia sáng dọc lấp lánh soi bóng vịnh băng, núi tuyết đa diện, băng trôi và ngôi làng gỗ ấm áp Bắc cực.',
      themeColor: '#060F16',
      swatches: ['#060F16', '#67E8D8', '#C084FC'],
      contrastBadge: 'Chuẩn rõ nét'
    },
    {
      id: 'milky-galaxy',
      name: 'Dải Ngân hà WebGL',
      shortName: 'Dải Ngân hà',
      mode: 'dark',
      category: 'Không gian Vũ trụ',
      tagline: 'Chuyển động 60fps · 12.500+ vì sao, 4 bảng màu thiên văn & sao băng',
      description: 'Nền Dải Ngân Hà WebGL tự động chuyển động mượt mà ở 60fps với dải tinh vân FBM, 12.500+ ngôi sao 3D đa lớp, rãnh bụi thiên hà, sao băng tự động và 4 bảng màu thiên văn.',
      themeColor: '#0A0816',
      swatches: ['#02040B', '#FDE68A', '#60A5FA'],
      contrastBadge: 'Chuẩn rõ nét'
    }
  ];

  const SCENE_BY_ID = {};
  SCENES.forEach(function (sc) { SCENE_BY_ID[sc.id] = sc; });

  function escHtml(v) {
    return String(v === undefined || v === null ? '' : v)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function getScene(id) {
    return SCENE_BY_ID[String(id || '').trim().toLowerCase()] || SCENE_BY_ID['obsidian-core'];
  }

  function getScenesByMode(mode) {
    if (mode !== 'light' && mode !== 'dark') return SCENES.slice();
    return SCENES.filter(function (s) { return s.mode === mode; });
  }

  function sanitizeConfig(raw) {
    const out = Object.assign({}, DEFAULT_CONFIG);
    if (!raw || typeof raw !== 'object') return out;
    if (raw.scene_id && SCENE_BY_ID[String(raw.scene_id).toLowerCase()]) {
      out.scene_id = String(raw.scene_id).toLowerCase();
    }
    if (raw.intensity === 'off' || raw.intensity === 'subtle' || raw.intensity === 'vivid') {
      out.intensity = raw.intensity;
    }
    if (raw.surface_style === 'solid' || raw.surface_style === 'glass') {
      out.surface_style = raw.surface_style;
    }
    if (typeof raw.motion === 'boolean') out.motion = raw.motion;
    if (typeof raw.auto_schedule === 'boolean') out.auto_schedule = raw.auto_schedule;
    if (raw.day_scene_id && SCENE_BY_ID[String(raw.day_scene_id).toLowerCase()] &&
        SCENE_BY_ID[String(raw.day_scene_id).toLowerCase()].mode === 'light') {
      out.day_scene_id = String(raw.day_scene_id).toLowerCase();
    }
    if (raw.night_scene_id && SCENE_BY_ID[String(raw.night_scene_id).toLowerCase()] &&
        SCENE_BY_ID[String(raw.night_scene_id).toLowerCase()].mode === 'dark') {
      out.night_scene_id = String(raw.night_scene_id).toLowerCase();
    }
    if (raw.day_start_hour !== undefined) {
      const dh = parseInt(raw.day_start_hour, 10);
      if (!isNaN(dh)) out.day_start_hour = Math.max(4, Math.min(11, dh));
    }
    if (raw.night_start_hour !== undefined) {
      const nh = parseInt(raw.night_start_hour, 10);
      if (!isNaN(nh)) out.night_start_hour = Math.max(16, Math.min(22, nh));
    }
    if (raw.contrast === 'standard' || raw.contrast === 'sunlight') {
      out.contrast = raw.contrast;
    }
    if (typeof raw.sync_kiosk === 'boolean') out.sync_kiosk = raw.sync_kiosk;
    if (raw.galaxy_palette && VALID_GALAXY_PALETTES[String(raw.galaxy_palette).toLowerCase()]) {
      out.galaxy_palette = String(raw.galaxy_palette).toLowerCase();
    }
    if (raw.galaxy_speed !== undefined) {
      const gs = Number(raw.galaxy_speed);
      if (Number.isFinite(gs)) out.galaxy_speed = Math.round(Math.max(0.2, Math.min(2.5, gs)) * 10) / 10;
    }
    if (raw.galaxy_brightness !== undefined) {
      const gb = Number(raw.galaxy_brightness);
      if (Number.isFinite(gb)) out.galaxy_brightness = Math.round(Math.max(0.4, Math.min(1.6, gb)) * 100) / 100;
    }
    return out;
  }

  function resolveEffectiveSceneId(cfg, nowDate) {
    const c = sanitizeConfig(cfg);
    if (!c.auto_schedule) return c.scene_id;
    const hr = (nowDate instanceof Date ? nowDate : new Date()).getHours();
    const isDay = hr >= c.day_start_hour && hr < c.night_start_hour;
    return isDay ? c.day_scene_id : c.night_scene_id;
  }

  /* ==========================================================================
     PROCEDURAL ARTISAN VECTOR HELPERS (ZERO EXTERNAL ASSETS, ZERO UNSAFE SVG)
     ========================================================================== */
  function drawCornerFiligree(color, opacity, kind) {
    const k = kind || 'heritage';
    const cornerPath = k === 'tech'
      ? (
        '<path d="M18 82 L18 18 L82 18 M28 56 L28 28 L56 28 M18 42 L10 42 M42 18 L42 10" fill="none" stroke="' + color + '" stroke-width="1.4"/>' +
        '<circle cx="28" cy="28" r="2.6" fill="' + color + '"/>' +
        '<circle cx="82" cy="18" r="1.8" fill="' + color + '"/>' +
        '<circle cx="18" cy="82" r="1.8" fill="' + color + '"/>'
      )
      : (
        '<path d="M16 96 L16 26 Q16 16 26 16 L96 16" fill="none" stroke="' + color + '" stroke-width="1.6"/>' +
        '<path d="M24 76 L24 32 Q24 24 32 24 L76 24" fill="none" stroke="' + color + '" stroke-width="1.1"/>' +
        '<path d="M32 54 L32 38 Q32 32 38 32 L54 32 Q46 32 46 40 Q46 46 40 46 Q35 46 35 41" fill="none" stroke="' + color + '" stroke-width="1.2"/>' +
        '<path d="M62 24 Q68 16 76 20 Q82 24 76 30" fill="none" stroke="' + color + '" stroke-width="1.1"/>' +
        '<path d="M24 62 Q16 68 20 76 Q24 82 30 76" fill="none" stroke="' + color + '" stroke-width="1.1"/>' +
        '<circle cx="24" cy="24" r="2.2" fill="' + color + '"/>'
      );
    return (
      '<g opacity="' + opacity + '">' +
        '<g>' + cornerPath + '</g>' +
        '<g transform="translate(1600,0) scale(-1,1)">' + cornerPath + '</g>' +
        '<g transform="translate(0,900) scale(1,-1)">' + cornerPath + '</g>' +
        '<g transform="translate(1600,900) scale(-1,-1)">' + cornerPath + '</g>' +
      '</g>'
    );
  }

  function drawSparkleStar(cx, cy, r, color, opacity, cls) {
    const inner = (r * 0.22).toFixed(2);
    const d = 'M' + cx + ',' + (cy - r) +
      ' Q' + cx + ',' + cy + ' ' + (cx + r) + ',' + cy +
      ' Q' + cx + ',' + cy + ' ' + cx + ',' + (cy + r) +
      ' Q' + cx + ',' + cy + ' ' + (cx - r) + ',' + cy +
      ' Q' + cx + ',' + cy + ' ' + cx + ',' + (cy - r) + ' Z';
    return (
      '<g class="' + (cls || 'lumi-sc-twinkle-a') + '" opacity="' + (opacity || 0.9) + '">' +
        '<path d="' + d + '" fill="' + color + '"/>' +
        '<circle cx="' + cx + '" cy="' + cy + '" r="' + inner + '" fill="#FFFFFF"/>' +
      '</g>'
    );
  }

  function renderStarField(stars, fillColor) {
    return stars.map(function (st, idx) {
      const cls = idx % 3 === 0 ? 'lumi-sc-twinkle-a' : (idx % 3 === 1 ? 'lumi-sc-twinkle-b' : 'lumi-sc-twinkle-c');
      const col = st[3] || fillColor;
      const op = st[4] || 0.85;
      if (st[2] >= 2.0) {
        return drawSparkleStar(st[0], st[1], st[2] * 3.8, col, op, cls);
      }
      return '<circle class="' + cls + '" cx="' + st[0] + '" cy="' + st[1] + '" r="' + st[2] + '" fill="' + col + '" fill-opacity="' + op + '"/>';
    }).join('');
  }

  function drawCloudScroll(x, y, s, fill, stroke, opacity) {
    return (
      '<g transform="translate(' + x + ',' + y + ') scale(' + s + ')" opacity="' + opacity + '">' +
        '<path d="M-110,12 C-96,-14 -64,-18 -46,-2 C-32,-26 8,-30 28,-8 C48,-24 84,-16 96,4 C114,6 122,22 104,28 C74,34 32,26 0,30 C-38,34 -88,32 -110,12 Z" fill="' + fill + '" stroke="' + stroke + '" stroke-width="1.4" stroke-opacity="0.45"/>' +
        '<path d="M-76,12 Q-56,-4 -36,8 Q-12,-14 18,4 Q46,-8 72,10" fill="none" stroke="' + stroke + '" stroke-width="1.2" stroke-opacity="0.55" stroke-linecap="round"/>' +
        '<path d="M-92,18 Q-78,24 -66,16 M64,20 Q78,26 92,17" fill="none" stroke="' + stroke + '" stroke-width="1.1" stroke-opacity="0.48" stroke-linecap="round"/>' +
      '</g>'
    );
  }

  function drawWaveFiligree(yStart, rows, color, opacity) {
    let out = '<g fill="none" stroke="' + color + '" stroke-width="1.2" opacity="' + opacity + '">';
    for (let r = 0; r < rows; r++) {
      const y = yStart + r * 26;
      const offset = (r % 2) * 34;
      for (let x = -40 + offset; x < 1660; x += 68) {
        out += '<path d="M' + x + ',' + y + ' A34,20 0 0 1 ' + (x + 68) + ',' + y + '"/>';
        out += '<path d="M' + (x + 11) + ',' + y + ' A23,13 0 0 1 ' + (x + 57) + ',' + y + '" stroke-opacity="0.6"/>';
        out += '<path d="M' + (x + 22) + ',' + y + ' A12,7 0 0 1 ' + (x + 46) + ',' + y + '" stroke-opacity="0.38"/>';
      }
    }
    out += '</g>';
    return out;
  }

  function drawLotusLantern(x, y, s, petalCol, coreCol) {
    const pCol = petalCol || '#FDE68A';
    const cCol = coreCol || '#FFFBEB';
    return (
      '<g transform="translate(' + x + ',' + y + ') scale(' + s + ')">' +
        '<ellipse cx="0" cy="8" rx="32" ry="7.5" fill="' + pCol + '" fill-opacity="0.28"/>' +
        '<ellipse cx="0" cy="14" rx="22" ry="4" fill="#F97316" fill-opacity="0.35"/>' +
        '<ellipse cx="0" cy="24" rx="12" ry="2.5" fill="#FDE047" fill-opacity="0.25"/>' +
        '<path d="M-22,4 Q-16,-10 -4,-4 Q-10,6 -22,4 Z" fill="#FB7185" fill-opacity="0.88"/>' +
        '<path d="M22,4 Q16,-10 4,-4 Q10,6 22,4 Z" fill="#FB7185" fill-opacity="0.88"/>' +
        '<path d="M-15,5 Q-11,-14 0,-8 Q-4,6 -15,5 Z" fill="#FDBA74" fill-opacity="0.92"/>' +
        '<path d="M15,5 Q11,-14 0,-8 Q4,6 15,5 Z" fill="#FDBA74" fill-opacity="0.92"/>' +
        '<path d="M-7,5 Q0,-18 7,5 Z" fill="' + pCol + '"/>' +
        '<ellipse cx="0" cy="-2" rx="3.2" ry="5" fill="' + cCol + '"/>' +
      '</g>'
    );
  }

  function drawBlossomFlower(x, y, s, cLight, cMid, cDeep) {
    let petals = '';
    for (let i = 0; i < 5; i++) {
      const deg = i * 72 - 18;
      petals +=
        '<g transform="rotate(' + deg + ')">' +
          '<path d="M0,-2 C-9,-7 -13,-18 -5,-23 C-2,-24 0,-20 0,-18 C0,-20 2,-24 5,-23 C13,-18 9,-7 0,-2 Z" fill="' + (i % 2 === 0 ? cLight : cMid) + '" stroke="' + cDeep + '" stroke-width="0.6" stroke-opacity="0.35"/>' +
          '<path d="M0,-4 L0,-14" stroke="' + cDeep + '" stroke-width="0.7" stroke-opacity="0.35" stroke-linecap="round"/>' +
        '</g>';
    }
    let stamens = '';
    for (let j = 0; j < 7; j++) {
      const a = (j * 51.4) * Math.PI / 180;
      const sx = (Math.cos(a) * 8.5).toFixed(1);
      const sy = (Math.sin(a) * 8.5).toFixed(1);
      stamens += '<line x1="0" y1="0" x2="' + sx + '" y2="' + sy + '" stroke="#9D174D" stroke-width="0.75" stroke-opacity="0.75"/>' +
                 '<circle cx="' + sx + '" cy="' + sy + '" r="1.45" fill="#F59E0B"/>';
    }
    return '<g transform="translate(' + x + ',' + y + ') scale(' + s + ')">' + petals + '<circle cx="0" cy="0" r="3.2" fill="' + cDeep + '" fill-opacity="0.82"/>' + stamens + '</g>';
  }

  function drawPineForest(yBase, xStart, xEnd, step, seed, fill, opacity) {
    let out = '<g fill="' + fill + '" opacity="' + opacity + '">';
    let k = seed || 1;
    for (let x = xStart; x <= xEnd; x += step) {
      k = (k * 16807) % 2147483647;
      const h = 34 + (k % 52);
      const w = 12 + (k % 11);
      const y = yBase + ((k >> 3) % 10);
      out +=
        '<path d="M' + x + ',' + (y - h) +
        ' L' + (x + w * 0.55).toFixed(1) + ',' + (y - h * 0.62).toFixed(1) +
        ' L' + (x + w * 0.25).toFixed(1) + ',' + (y - h * 0.64).toFixed(1) +
        ' L' + (x + w * 0.82).toFixed(1) + ',' + (y - h * 0.30).toFixed(1) +
        ' L' + (x + w * 0.42).toFixed(1) + ',' + (y - h * 0.32).toFixed(1) +
        ' L' + (x + w).toFixed(1) + ',' + y +
        ' L' + (x - w).toFixed(1) + ',' + y +
        ' L' + (x - w * 0.42).toFixed(1) + ',' + (y - h * 0.32).toFixed(1) +
        ' L' + (x - w * 0.82).toFixed(1) + ',' + (y - h * 0.30).toFixed(1) +
        ' L' + (x - w * 0.25).toFixed(1) + ',' + (y - h * 0.64).toFixed(1) +
        ' L' + (x - w * 0.55).toFixed(1) + ',' + (y - h * 0.62).toFixed(1) + ' Z"/>';
    }
    out += '</g>';
    return out;
  }

  function drawBambooLeafSpray(x, y, dir, scale, fill, opacity) {
    const sx = dir < 0 ? -scale : scale;
    return (
      '<g transform="translate(' + x + ',' + y + ') scale(' + sx + ',' + scale + ')" fill="' + fill + '" opacity="' + opacity + '">' +
        '<path d="M0,0 Q34,-26 78,-14 Q42,-2 0,0 Z"/>' +
        '<path d="M4,2 Q44,-8 92,10 Q48,14 4,2 Z"/>' +
        '<path d="M0,4 Q30,12 64,34 Q26,24 0,4 Z"/>' +
        '<path d="M12,-4 Q36,-38 66,-44 Q42,-18 12,-4 Z"/>' +
      '</g>'
    );
  }

  function drawSilkLantern(x, y, shape, c1, c2, s, glowId, cls) {
    let body = '';
    if (shape === 'diamond') {
      body =
        '<polygon points="0,-2 24,24 0,52 -24,24" fill="' + c1 + '" stroke="' + c2 + '" stroke-width="1.3"/>' +
        '<polygon points="0,4 14,24 0,46 -14,24" fill="none" stroke="' + c2 + '" stroke-width="0.9" stroke-opacity="0.72"/>' +
        '<circle cx="0" cy="25" r="4.5" fill="' + c2 + '" fill-opacity="0.82"/>';
    } else if (shape === 'garlic') {
      body =
        '<path d="M0,0 C18,2 28,22 21,38 C16,47 8,50 0,50 C-8,50 -16,47 -21,38 C-28,22 -18,2 0,0 Z" fill="' + c1 + '" stroke="' + c2 + '" stroke-width="1.2"/>' +
        '<path d="M0,1 C10,4 14,24 10,48 M0,1 C-10,4 -14,24 -10,48 M0,1 L0,49" fill="none" stroke="' + c2 + '" stroke-width="0.9" stroke-opacity="0.62"/>' +
        '<path d="M-21,26 Q0,32 21,26" fill="none" stroke="' + c2 + '" stroke-width="0.85" stroke-opacity="0.5"/>';
    } else if (shape === 'cylinder') {
      body =
        '<rect x="-15" y="0" width="30" height="52" rx="10" fill="' + c1 + '" stroke="' + c2 + '" stroke-width="1.2"/>' +
        '<line x1="-6" y1="1" x2="-6" y2="51" stroke="' + c2 + '" stroke-width="0.8" stroke-opacity="0.55"/>' +
        '<line x1="6" y1="1" x2="6" y2="51" stroke="' + c2 + '" stroke-width="0.8" stroke-opacity="0.55"/>' +
        '<circle cx="0" cy="26" r="7" fill="none" stroke="' + c2 + '" stroke-width="1" stroke-opacity="0.72"/>' +
        '<circle cx="0" cy="26" r="2.6" fill="' + c2 + '" fill-opacity="0.85"/>';
    } else {
      body =
        '<ellipse cx="0" cy="25" rx="25" ry="23" fill="' + c1 + '" stroke="' + c2 + '" stroke-width="1.3"/>' +
        '<ellipse cx="0" cy="25" rx="15" ry="22.5" fill="none" stroke="' + c2 + '" stroke-width="0.9" stroke-opacity="0.62"/>' +
        '<ellipse cx="0" cy="25" rx="6" ry="22.5" fill="none" stroke="' + c2 + '" stroke-width="0.85" stroke-opacity="0.52"/>' +
        '<path d="M-23,25 Q0,31 23,25" fill="none" stroke="' + c2 + '" stroke-width="0.9" stroke-opacity="0.55"/>';
    }
    return (
      '<g class="' + cls + '" transform="translate(' + x + ',' + y + ') scale(' + s + ')">' +
        '<circle cx="0" cy="26" r="54" fill="url(#' + glowId + ')" opacity="0.75"/>' +
        '<line x1="0" y1="-26" x2="0" y2="0" stroke="#F59E0B" stroke-width="1.5" stroke-opacity="0.75"/>' +
        body +
        '<rect x="-9" y="-3" width="18" height="5" rx="1.5" fill="#451A03" stroke="#F59E0B" stroke-width="0.7"/>' +
        '<rect x="-9" y="48" width="18" height="5" rx="1.5" fill="#451A03" stroke="#F59E0B" stroke-width="0.7"/>' +
        '<circle cx="0" cy="56" r="2.8" fill="#FDE047"/>' +
        '<path d="M0,58 L0,82 M-2.5,59 L-4.5,79 M2.5,59 L4.5,79" stroke="#F59E0B" stroke-width="1.2" stroke-linecap="round"/>' +
      '</g>'
    );
  }

  function renderSceneSvg(sceneId, prefix) {
    const sid = getScene(sceneId).id;
    const p = String(prefix || 'sc_').replace(/[^a-zA-Z0-9_]/g, '');

    /* ----------------------------------------------------------------------
       SCENE 7 (DARK): TRUNG THU DEM HOI VANG CAM — DEN LONG DO, MUA LAN & SONG HOA DANG
       ---------------------------------------------------------------------- */
    if (sid === 'mid-autumn-night') {
      const stars = [
        [105, 62, 2.2, '#FEF08A'], [248, 96, 1.4, '#FDE68A'], [412, 54, 2.3, '#FFFBEB'], [575, 88, 1.5, '#FDBA74'],
        [742, 48, 2.2, '#FEF08A'], [915, 76, 1.4, '#FDE68A'], [1445, 66, 2.4, '#FFFBEB'], [1535, 134, 1.5, '#FDE68A'],
        [330, 148, 1.3, '#FDE68A'], [652, 142, 1.6, '#FEF08A'], [848, 132, 1.4, '#FDBA74'], [1385, 168, 1.4, '#FEF08A']
      ];

      /* Golden Festive Sparkler Fireworks in Warm Sky */
      const drawFirework = function (fx, fy, r, c1, c2) {
        let rays = '';
        for (let k = 0; k < 16; k++) {
          const a = (k * 22.5) * Math.PI / 180;
          const len = (k % 2 === 0) ? r : r * 0.68;
          const x2 = (Math.cos(a) * len).toFixed(1);
          const y2 = (Math.sin(a) * len).toFixed(1);
          rays += '<line x1="0" y1="0" x2="' + x2 + '" y2="' + y2 + '" stroke="' + (k % 2 === 0 ? c1 : c2) + '" stroke-width="1.3" stroke-dasharray="3 3" stroke-linecap="round"/>' +
                  '<circle cx="' + x2 + '" cy="' + y2 + '" r="' + (k % 2 === 0 ? 2.2 : 1.5) + '" fill="' + c1 + '"/>';
        }
        return '<g class="lumi-sc-twinkle-b" transform="translate(' + fx + ',' + fy + ')" opacity="0.72">' +
                 '<circle cx="0" cy="0" r="' + (r * 0.55).toFixed(0) + '" fill="' + c2 + '" fill-opacity="0.16"/>' +
                 rays + '<circle cx="0" cy="0" r="3" fill="#FFFBEB"/>' +
               '</g>';
      };

      /* 18 Warm Glowing Golden-Orange Sky Lanterns rising across Amber Sky */
      const skyLanterns = [
        [178, 392, 1.06, 'a'], [295, 298, 0.88, 'b'], [425, 422, 0.96, 'c'], [538, 285, 0.78, 'a'],
        [665, 378, 0.92, 'b'], [782, 268, 0.84, 'c'], [895, 392, 0.76, 'a'], [995, 298, 0.68, 'b'],
        [1342, 398, 0.98, 'b'], [1462, 315, 0.86, 'c'], [122, 495, 0.72, 'b'], [358, 492, 0.68, 'a'],
        [595, 476, 0.64, 'c'], [735, 468, 0.72, 'a'], [935, 478, 0.60, 'b'], [1412, 488, 0.76, 'a'],
        [478, 224, 0.62, 'b'], [852, 208, 0.58, 'c']
      ];
      const skyLanternSvg = skyLanterns.map(function (ln) {
        const x = ln[0], y = ln[1], s = ln[2], cls = 'lumi-sc-lantern-' + ln[3];
        return (
          '<g class="' + cls + '" transform="translate(' + x + ',' + y + ') scale(' + s + ')">' +
            '<ellipse cx="0" cy="0" rx="34" ry="38" fill="url(#' + p + 'lglow)" opacity="0.78"/>' +
            '<path d="M-14,-16 Q0,-23 14,-16 L11,16 Q0,21 -11,16 Z" fill="url(#' + p + 'lbody)" stroke="#FEF08A" stroke-width="1"/>' +
            '<path d="M-6,-18 L-5,17 M6,-18 L5,17 M-13,-2 Q0,3 13,-2" fill="none" stroke="#FFFBEB" stroke-width="0.65" stroke-opacity="0.58"/>' +
            '<ellipse cx="0" cy="14" rx="7.5" ry="3" fill="#7C2D12" stroke="#FDE047" stroke-width="0.7"/>' +
            '<ellipse cx="0" cy="10" rx="4.5" ry="6.5" fill="#FFFBEB"/>' +
            '<line x1="0" y1="18" x2="0" y2="30" stroke="#FDE047" stroke-width="1.2"/>' +
          '</g>'
        );
      }).join('');

      /* 6 Prominent Crimson-Red Ornate Mid-Autumn Silk Lanterns along Upper Festive Eaves */
      const redEaveLanterns = [
        [72, 128, 'round', '#DC2626', '#FEF08A', 1.18, 'a'],
        [204, 152, 'garlic', '#B91C1C', '#FDE047', 0.96, 'b'],
        [334, 122, 'cylinder', '#DC2626', '#FEF3C7', 0.88, 'a'],
        [1362, 122, 'cylinder', '#DC2626', '#FEF3C7', 0.88, 'b'],
        [1495, 148, 'garlic', '#B91C1C', '#FDE047', 1.02, 'a']
      ].map(function (ln) {
        return drawSilkLantern(ln[0], ln[1], ln[2], ln[3], ln[4], ln[5], p + 'redglow', 'lumi-sc-sway-' + ln[6]);
      }).join('');

      /* Dense Festive River Lantern Trail: 24 Multi-Depth Floating Lotus & Square Paper Lanterns */
      const riverLanternCoords = [
        [82, 742, 0.56, 'lotus'], [165, 768, 0.72, 'paper'], [248, 818, 1.02, 'lotus'], [335, 752, 0.62, 'lotus'],
        [412, 792, 0.86, 'paper'], [492, 855, 1.18, 'lotus'], [572, 748, 0.58, 'paper'], [635, 778, 0.80, 'lotus'],
        [708, 822, 0.98, 'lotus'], [792, 756, 0.66, 'paper'], [862, 796, 0.88, 'lotus'], [928, 858, 1.15, 'lotus'],
        [1005, 750, 0.60, 'lotus'], [1068, 784, 0.82, 'paper'], [1142, 828, 1.04, 'lotus'], [1222, 762, 0.68, 'lotus'],
        [1288, 804, 0.92, 'paper'], [1362, 862, 1.20, 'lotus'], [1438, 766, 0.74, 'lotus'], [1518, 816, 0.96, 'paper'],
        [142, 858, 1.12, 'lotus'], [642, 872, 1.24, 'paper'], [1052, 874, 1.18, 'lotus'], [1488, 742, 0.54, 'lotus']
      ];
      const riverLanternsSvg = riverLanternCoords.map(function (rl) {
        if (rl[3] === 'paper') {
          const x = rl[0], y = rl[1], s = rl[2];
          return (
            '<g transform="translate(' + x + ',' + y + ') scale(' + s + ')">' +
              '<ellipse cx="0" cy="10" rx="26" ry="6.5" fill="#F97316" fill-opacity="0.38"/>' +
              '<ellipse cx="0" cy="20" rx="14" ry="3" fill="#FDE047" fill-opacity="0.28"/>' +
              '<polygon points="-14,4 14,4 11,-12 -11,-12" fill="url(#' + p + 'lbody)" stroke="#FEF08A" stroke-width="1"/>' +
              '<line x1="0" y1="-12" x2="0" y2="4" stroke="#7C2D12" stroke-width="0.9"/>' +
              '<circle cx="0" cy="-4" r="3.6" fill="#FFFBEB"/>' +
            '</g>'
          );
        }
        return drawLotusLantern(rl[0], rl[1], rl[2], '#FEF08A', '#FFFBEB');
      }).join('');

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#220807"/>' +
              '<stop offset="30%" stop-color="#53140E"/>' +
              '<stop offset="60%" stop-color="#9A2D12"/>' +
              '<stop offset="82%" stop-color="#D96B18"/>' +
              '<stop offset="100%" stop-color="#F59E0B"/>' +
            '</linearGradient>' +
            '<radialGradient id="' + p + 'mhalo" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FFFBEB" stop-opacity="0.98"/>' +
              '<stop offset="28%" stop-color="#FDE047" stop-opacity="0.68"/>' +
              '<stop offset="56%" stop-color="#F97316" stop-opacity="0.34"/>' +
              '<stop offset="100%" stop-color="#9A2D12" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'moon" cx="38%" cy="34%" r="68%">' +
              '<stop offset="0%" stop-color="#FFFFF5"/>' +
              '<stop offset="46%" stop-color="#FEF08A"/>' +
              '<stop offset="82%" stop-color="#FBBF24"/>' +
              '<stop offset="100%" stop-color="#EA580C"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'lglow" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FEF08A" stop-opacity="0.95"/>' +
              '<stop offset="48%" stop-color="#F97316" stop-opacity="0.42"/>' +
              '<stop offset="100%" stop-color="#EA580C" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'redglow" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FDE047" stop-opacity="0.92"/>' +
              '<stop offset="42%" stop-color="#EF4444" stop-opacity="0.46"/>' +
              '<stop offset="100%" stop-color="#7F1D1D" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<linearGradient id="' + p + 'lbody" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#DC2626"/>' +
              '<stop offset="48%" stop-color="#F97316"/>' +
              '<stop offset="85%" stop-color="#FDE047"/>' +
              '<stop offset="100%" stop-color="#FFFBEB"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'water" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#7C2910"/>' +
              '<stop offset="32%" stop-color="#4A150B"/>' +
              '<stop offset="72%" stop-color="#2D0C07"/>' +
              '<stop offset="100%" stop-color="#190705"/>' +
            '</linearGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          renderStarField(stars, '#FEF3C7') +
          drawFirework(475, 165, 58, '#FEF08A', '#FB923C') +
          drawFirework(885, 142, 46, '#FDE68A', '#F43F5E') +
          /* Blazing Golden Harvest Full Moon with Banyan Tree & Jade Rabbit */
          '<circle cx="1155" cy="228" r="360" fill="url(#' + p + 'mhalo)"/>' +
          '<circle cx="1155" cy="228" r="136" fill="none" stroke="#FEF08A" stroke-width="1.2" stroke-dasharray="4 7" stroke-opacity="0.55"/>' +
          '<circle cx="1155" cy="228" r="118" fill="url(#' + p + 'moon)"/>' +
          '<g fill="#B45309" fill-opacity="0.28">' +
            '<circle cx="1202" cy="182" r="20"/>' +
            '<path d="M1112,298 Q1136,266 1134,230 Q1100,225 1092,204 Q1122,180 1158,194 Q1194,180 1210,210 Q1196,236 1166,234 Q1160,268 1190,298 Q1152,310 1112,298 Z"/>' +
            '<path d="M1182,286 Q1188,272 1198,274 Q1202,260 1210,266 Q1206,278 1214,288 Q1198,298 1182,286 Z"/>' +
          '</g>' +
          /* Golden-Rim Traditional Vietnamese Clouds floating around the Moon */
          '<g class="lumi-sc-float-x">' +
            drawCloudScroll(1025, 286, 1.12, '#7C2312', '#FDE047', 0.78) +
            drawCloudScroll(1292, 186, 0.94, '#6B1C10', '#FEF08A', 0.72) +
            drawCloudScroll(275, 212, 0.96, '#5C180F', '#FDBA74', 0.62) +
          '</g>' +
          skyLanternSvg +
          /* Sweeping Red-Gold Festival Eaves & 5 Crimson Silk Lanterns + Star Lantern & Carp Lantern */
          '<path d="M0,78 Q210,164 410,92" fill="none" stroke="#F59E0B" stroke-width="2.2" stroke-opacity="0.72"/>' +
          '<path d="M1280,90 Q1445,152 1600,72" fill="none" stroke="#F59E0B" stroke-width="2.2" stroke-opacity="0.72"/>' +
          redEaveLanterns +
          /* Ornate 5-Point Red Bamboo Star Lantern (Den Ong Sao) Left-Center */
          '<g class="lumi-sc-sway-a" transform="translate(138, 255)">' +
            '<circle cx="0" cy="0" r="68" fill="url(#' + p + 'redglow)" opacity="0.78"/>' +
            '<line x1="0" y1="-155" x2="0" y2="-42" stroke="#FDE047" stroke-width="2"/>' +
            '<circle cx="0" cy="0" r="42" fill="none" stroke="#FEF08A" stroke-width="1.8"/>' +
            '<polygon points="0,-40 11,-12 40,-12 16,6 25,35 0,17 -25,35 -16,6 -40,-12 -11,-12" fill="#DC2626" stroke="#FEF08A" stroke-width="2.4"/>' +
            '<polygon points="0,-24 6,-7 24,-7 9,4 15,21 0,10 -15,21 -9,4 -24,-7 -6,-7" fill="#F97316" stroke="#FFFBEB" stroke-width="1.2"/>' +
            '<circle cx="0" cy="0" r="7" fill="#FFFBEB"/>' +
            '<path d="M0,42 L0,86 M-4,44 L-7,78 M4,44 L7,78" stroke="#FDE047" stroke-width="1.8" stroke-linecap="round"/>' +
          '</g>' +
          /* Glowing Red Carp Lantern (Den Ca Chep) Upper-Right */
          '<g class="lumi-sc-sway-b" transform="translate(1425, 248)">' +
            '<circle cx="0" cy="0" r="62" fill="url(#' + p + 'redglow)" opacity="0.72"/>' +
            '<line x1="0" y1="-125" x2="0" y2="-18" stroke="#FDE047" stroke-width="1.8"/>' +
            '<path d="M-42,2 Q-18,-26 24,-12 Q42,-4 54,-20 Q46,0 56,18 Q36,10 20,16 Q-18,26 -42,2 Z" fill="#DC2626" stroke="#FEF08A" stroke-width="1.8"/>' +
            '<path d="M-12,-14 Q-4,0 -12,14 M4,-12 Q12,0 4,12 M18,-8 Q24,0 18,8" fill="none" stroke="#FDE047" stroke-width="1.1" stroke-opacity="0.78"/>' +
            '<circle cx="-26" cy="-2" r="4" fill="#FFFBEB"/><circle cx="-27" cy="-2" r="1.8" fill="#450A0A"/>' +
            '<path d="M-6,18 L-6,52 M-10,20 L-13,44 M-2,20 L1,44" stroke="#FDE047" stroke-width="1.6" stroke-linecap="round"/>' +
          '</g>' +
          /* Warm Glowing Distant Hills & Festival Riverbank with Pavilion, Arched Moon Bridge & Lion Dance Pier */
          '<path d="M0,645 Q245,568 525,612 Q845,556 1165,606 Q1395,562 1600,602 L1600,702 L0,702 Z" fill="#4B150E"/>' +
          /* Left Festive Pavilion + Glowing Red Lantern Row + Lion Dance Celebration Silhouette */
          '<g transform="translate(215, 700)">' +
            '<rect x="-135" y="-12" width="270" height="14" fill="#2A0B07" stroke="#F59E0B" stroke-width="0.9" stroke-opacity="0.5"/>' +
            '<rect x="-82" y="-66" width="164" height="54" fill="#3B110B" stroke="#92400E" stroke-width="1"/>' +
            '<rect x="-62" y="-54" width="28" height="34" rx="2" fill="#FBBF24" fill-opacity="0.88" stroke="#FFFBEB" stroke-width="1"/>' +
            '<rect x="-14" y="-54" width="28" height="34" rx="2" fill="#FEF08A" fill-opacity="0.92" stroke="#FFFBEB" stroke-width="1"/>' +
            '<rect x="34" y="-54" width="28" height="34" rx="2" fill="#FBBF24" fill-opacity="0.88" stroke="#FFFBEB" stroke-width="1"/>' +
            '<path d="M-116,-64 Q-82,-70 -62,-92 L62,-92 Q82,-70 116,-64 Q82,-54 -82,-54 Z" fill="#2B0B08" stroke="#F59E0B" stroke-width="1.2"/>' +
            '<rect x="-46" y="-122" width="92" height="32" fill="#3B110B"/>' +
            '<circle cx="0" cy="-106" r="12" fill="#FEF08A" stroke="#F59E0B" stroke-width="1.2"/>' +
            '<path d="M-82,-120 Q-50,-128 -36,-146 L36,-146 Q50,-128 82,-120 Q50,-112 -50,-112 Z" fill="#2B0B08" stroke="#FDE047" stroke-width="1.2"/>' +
            '<circle cx="-94" cy="-50" r="6" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/><circle cx="94" cy="-50" r="6" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/>' +
            /* Festive Lion Dance & Drum Pier Silhouette on Right of Pavilion */
            '<g transform="translate(158, -12)">' +
              '<rect x="-26" y="-22" width="18" height="14" rx="4" fill="#DC2626" stroke="#FDE047" stroke-width="1"/>' +
              '<path d="M8,0 L12,-22 Q24,-34 38,-26 Q48,-20 44,-8 L36,0 Z" fill="#DC2626" stroke="#FEF08A" stroke-width="1.1"/>' +
              '<circle cx="32" cy="-22" r="3" fill="#FFFBEB"/>' +
              '<path d="M-4,0 L-4,-32" stroke="#FDE047" stroke-width="1.4"/><circle cx="-4" cy="-34" r="5" fill="#FBBF24"/>' +
            '</g>' +
          '</g>' +
          /* Illuminated Arched Wooden Moon Bridge with Red Lantern Posts Center-Right */
          '<g transform="translate(865, 702)">' +
            '<path d="M-215,0 Q0,-86 215,0 L192,0 Q0,-64 -192,0 Z" fill="#3B100A" stroke="#F59E0B" stroke-width="1.4"/>' +
            '<path d="M-205,-10 Q0,-96 205,-10" fill="none" stroke="#FDE047" stroke-width="1.4" stroke-opacity="0.72"/>' +
            '<circle cx="-145" cy="-36" r="6.5" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/>' +
            '<circle cx="-72" cy="-64" r="7" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/>' +
            '<circle cx="0" cy="-76" r="8" fill="#DC2626" stroke="#FEF08A" stroke-width="1.2"/>' +
            '<circle cx="72" cy="-64" r="7" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/>' +
            '<circle cx="145" cy="-36" r="6.5" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/>' +
          '</g>' +
          /* Right Riverside Lantern Gazebo */
          '<g transform="translate(1415, 700)">' +
            '<rect x="-68" y="-56" width="136" height="56" fill="#3B110B"/>' +
            '<rect x="-44" y="-44" width="24" height="30" rx="2" fill="#FBBF24" fill-opacity="0.82"/>' +
            '<rect x="20" y="-44" width="24" height="30" rx="2" fill="#FBBF24" fill-opacity="0.82"/>' +
            '<path d="M-92,-54 Q0,-98 92,-54 Q0,-72 -92,-54 Z" fill="#2B0B08" stroke="#F59E0B" stroke-width="1.2"/>' +
          '</g>' +
          /* Golden-Orange Festival River Surface, Shimmering Moon Column, Dragon Lantern Boat & 24 River Lanterns */
          '<rect x="0" y="700" width="1600" height="200" fill="url(#' + p + 'water)"/>' +
          drawWaveFiligree(728, 6, '#F59E0B', 0.24) +
          '<g opacity="0.74">' +
            '<ellipse cx="1155" cy="726" rx="135" ry="9" fill="#FEF08A"/>' +
            '<ellipse cx="1155" cy="752" rx="105" ry="7" fill="#FBBF24"/>' +
            '<ellipse cx="1155" cy="780" rx="78" ry="6" fill="#F97316"/>' +
            '<ellipse cx="1155" cy="810" rx="52" ry="5" fill="#F59E0B" opacity="0.8"/>' +
            '<ellipse cx="1155" cy="842" rx="32" ry="4" fill="#FDE047" opacity="0.65"/>' +
            '<ellipse cx="215" cy="738" rx="92" ry="7" fill="#F97316" opacity="0.58"/>' +
            '<ellipse cx="865" cy="744" rx="115" ry="6" fill="#EF4444" opacity="0.42"/>' +
          '</g>' +
          /* Illuminated Dragon-Prow Festival Boat Releasing River Lanterns */
          '<g class="lumi-sc-float-x" transform="translate(565, 768)">' +
            '<path d="M-96,0 Q-25,22 92,4 Q62,24 -64,22 Z" fill="#2A0A06" stroke="#F59E0B" stroke-width="1.3"/>' +
            '<path d="M-96,0 Q-108,-18 -92,-24 Q-82,-16 -84,2 Z" fill="#DC2626" stroke="#FEF08A" stroke-width="1.1"/>' +
            '<path d="M-48,4 L-48,-24 Q0,-40 48,-24 L48,4 Z" fill="#45100A" stroke="#F59E0B" stroke-width="1.1"/>' +
            '<rect x="-32" y="-18" width="24" height="16" rx="2" fill="#FEF08A" fill-opacity="0.88"/>' +
            '<rect x="6" y="-18" width="24" height="16" rx="2" fill="#FBBF24" fill-opacity="0.85"/>' +
            '<circle cx="-54" cy="-16" r="6" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/>' +
            '<circle cx="54" cy="-16" r="6" fill="#EF4444" stroke="#FEF08A" stroke-width="1"/>' +
          '</g>' +
          riverLanternsSvg +
          drawCornerFiligree('#FFD166', 0.42, 'heritage') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 8 (DARK): PHO CO HOI AN CHANG VANG — GOC PHO 3D, GIO XANH & HOA GIAY
       ---------------------------------------------------------------------- */
    if (sid === 'hoian-lanterns') {
      const stars = [
        [640, 48, 2.0, '#FEF08A'], [742, 74, 1.4, '#E0F2FE'], [848, 52, 2.2, '#FFFBEB'],
        [948, 86, 1.5, '#BAE6FD'], [705, 118, 1.3], [892, 112, 1.4]
      ];

      /* 4 Receding Perspective Overhead Lantern Rows down the Historic Alleyway */
      const alleyRows = [
        { y: 122, spanL: 165, spanR: 1435, sag: 58, sc: 1.08, items: [
          [0.14, 'round', '#EC4899', '#FCE7F3'], [0.32, 'garlic', '#14B8A6', '#CCFBF1'],
          [0.50, 'diamond', '#F59E0B', '#FFFBEB'], [0.68, 'cylinder', '#DC2626', '#FEF08A'],
          [0.86, 'round', '#FACC15', '#FFFBEB']
        ] },
        { y: 238, spanL: 345, spanR: 1255, sag: 42, sc: 0.78, items: [
          [0.16, 'cylinder', '#F59E0B', '#FEF3C7'], [0.38, 'round', '#EC4899', '#FCE7F3'],
          [0.62, 'garlic', '#0EA5E9', '#E0F2FE'], [0.84, 'diamond', '#14B8A6', '#CCFBF1']
        ] },
        { y: 342, spanL: 495, spanR: 1105, sag: 28, sc: 0.56, items: [
          [0.20, 'round', '#DC2626', '#FEF08A'], [0.50, 'garlic', '#FACC15', '#FFFBEB'],
          [0.80, 'round', '#EC4899', '#FCE7F3']
        ] },
        { y: 426, spanL: 608, spanR: 992, sag: 18, sc: 0.38, items: [
          [0.28, 'round', '#14B8A6', '#CCFBF1'], [0.72, 'round', '#F59E0B', '#FFFBEB']
        ] }
      ];

      let cablesSvg = '';
      let lanternsSvg = '';
      /* Render back-to-front for natural 3D depth */
      for (let ri = alleyRows.length - 1; ri >= 0; ri--) {
        const row = alleyRows[ri];
        const midX = (row.spanL + row.spanR) / 2;
        const ctrlY = row.y + row.sag * 1.9;
        cablesSvg += '<path d="M' + row.spanL + ',' + row.y + ' Q' + midX + ',' + ctrlY + ' ' + row.spanR + ',' + row.y + '" fill="none" stroke="#94A3B8" stroke-width="' + (1 + row.sc * 1.1).toFixed(1) + '" stroke-opacity="0.55"/>';
        row.items.forEach(function (it, idx) {
          const t = it[0];
          const lx = Math.round(row.spanL + (row.spanR - row.spanL) * t);
          const ly = Math.round((1 - t) * (1 - t) * row.y + 2 * (1 - t) * t * ctrlY + t * t * row.y) + 12;
          lanternsSvg += drawSilkLantern(lx, ly, it[1], it[2], it[3], row.sc, p + 'hglow', 'lumi-sc-sway-' + ((idx + ri) % 2 === 0 ? 'a' : 'b'));
        });
      }

      /* Perspective Wet Cobblestone Paver Lines & Multicolored Rain-Sheen Reflections */
      let cobblesSvg = '<g stroke="#335A82" stroke-opacity="0.34" fill="none">';
      for (let row = 0; row < 10; row++) {
        const py = 590 + Math.round(Math.pow(row / 9, 1.55) * 305);
        cobblesSvg += '<line x1="' + (650 - row * 72) + '" y1="' + py + '" x2="' + (950 + row * 72) + '" y2="' + py + '" stroke-width="' + (0.7 + row * 0.14).toFixed(1) + '"/>';
      }
      cobblesSvg +=
        '<line x1="720" y1="585" x2="180" y2="900" stroke-width="1.1"/>' +
        '<line x1="765" y1="585" x2="485" y2="900" stroke-width="1.1"/>' +
        '<line x1="800" y1="585" x2="800" y2="900" stroke-width="1.1"/>' +
        '<line x1="835" y1="585" x2="1115" y2="900" stroke-width="1.1"/>' +
        '<line x1="880" y1="585" x2="1420" y2="900" stroke-width="1.1"/>' +
      '</g>';

      /* Lush Cascading Bougainvillea Vines with Organic Stems, Leaves & 44 Dense Blossom Petals */
      const drawVineCluster = function (side) {
        const flip = side === 'R';
        const tx = function (x) { return flip ? (1600 - x) : x; };
        let v = '<g>';
        v += '<path d="M' + tx(168) + ',202 Q' + tx(232) + ',238 ' + tx(276) + ',296 M' + tx(222) + ',228 Q' + tx(295) + ',264 ' + tx(348) + ',318 M' + tx(200) + ',244 Q' + tx(242) + ',296 ' + tx(258) + ',355" fill="none" stroke="#1E3A2F" stroke-width="2.4" stroke-linecap="round"/>';
        const pts = [
          [182, 206, 8], [198, 214, 10], [216, 224, 9], [234, 234, 11], [250, 246, 9], [268, 258, 10],
          [284, 272, 8], [298, 286, 9], [314, 298, 7], [332, 310, 7], [346, 320, 6],
          [206, 238, 9], [224, 252, 10], [240, 268, 9], [252, 286, 8], [260, 304, 8], [264, 322, 7],
          [242, 312, 7], [256, 338, 6], [278, 244, 8], [298, 258, 7], [318, 276, 6]
        ];
        pts.forEach(function (pt, idx) {
          const cx = tx(pt[0]), cy = pt[1], r = pt[2];
          const col = idx % 3 === 0 ? '#DB2777' : (idx % 3 === 1 ? '#EC4899' : '#F472B6');
          v += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + col + '" fill-opacity="0.82"/>';
          v += '<circle cx="' + (cx + (flip ? -2 : 2)) + '" cy="' + (cy - 2) + '" r="' + (r * 0.45).toFixed(1) + '" fill="#FBCFE8" fill-opacity="0.65"/>';
          if (idx % 2 === 0) {
            v += '<ellipse cx="' + (cx + (flip ? 5 : -5)) + '" cy="' + (cy + 4) + '" rx="' + (r * 0.65).toFixed(1) + '" ry="' + (r * 0.35).toFixed(1) + '" fill="#15803D" fill-opacity="0.55"/>';
          }
        });
        v += '</g>';
        return v;
      };

      /* Helper for Perspective Shuttered Window with Fine Wooden Louver Slats */
      const drawShutterWin = function (pts, innerPts, side) {
        const flip = side === 'R';
        const mapP = function (arr) {
          return arr.map(function (pt) { return (flip ? (1600 - pt[0]) : pt[0]) + ',' + pt[1]; }).join(' ');
        };
        const p0 = innerPts[0], p1 = innerPts[1], p2 = innerPts[2], p3 = innerPts[3];
        let slats = '';
        for (let s = 1; s <= 4; s++) {
          const f = s / 5;
          const xL = flip ? (1600 - (p0[0] + (p3[0] - p0[0]) * f)) : (p0[0] + (p3[0] - p0[0]) * f);
          const yL = p0[1] + (p3[1] - p0[1]) * f;
          const xR = flip ? (1600 - (p1[0] + (p2[0] - p1[0]) * f)) : (p1[0] + (p2[0] - p1[0]) * f);
          const yR = p1[1] + (p2[1] - p1[1]) * f;
          slats += '<line x1="' + xL.toFixed(1) + '" y1="' + yL.toFixed(1) + '" x2="' + xR.toFixed(1) + '" y2="' + yR.toFixed(1) + '" stroke="#451A03" stroke-width="1" stroke-opacity="0.52"/>';
        }
        const mxTop = flip ? (1600 - (p0[0] + p1[0]) / 2) : (p0[0] + p1[0]) / 2;
        const myTop = (p0[1] + p1[1]) / 2;
        const mxBot = flip ? (1600 - (p3[0] + p2[0]) / 2) : (p3[0] + p2[0]) / 2;
        const myBot = (p3[1] + p2[1]) / 2;
        return (
          '<polygon points="' + mapP(pts) + '" fill="#0D4A5A" stroke="#2DD4BF" stroke-width="1.1" stroke-opacity="0.62"/>' +
          '<polygon points="' + mapP(innerPts) + '" fill="#FBBF24" fill-opacity="0.82"/>' +
          '<line x1="' + mxTop.toFixed(1) + '" y1="' + myTop.toFixed(1) + '" x2="' + mxBot.toFixed(1) + '" y2="' + myBot.toFixed(1) + '" stroke="#0D4A5A" stroke-width="2.2"/>' +
          slats
        );
      };

      /* Helper for Detailed Side Wall Architecture (Balcony Railings, Roof Ribs, Pillars, Signboards, Potted Plants) */
      const drawShophouseSide = function (side) {
        const flip = side === 'R';
        const tx = function (x) { return flip ? (1600 - x) : x; };
        const wallGrad = flip ? (p + 'wallR') : (p + 'wallL');
        let g = '';
        /* Main Perspective Ochre Wall + Vertical Timber Dividers separating 3 Historic Houses */
        g += '<polygon points="' + tx(0) + ',120 ' + tx(688) + ',462 ' + tx(688) + ',585 ' + tx(0) + ',900" fill="url(#' + wallGrad + ')" stroke="#23160C" stroke-width="1.5"/>';
        /* Wooden Floor-Divider Balcony Beam & Carved Railing Posts */
        g += '<polygon points="' + tx(0) + ',556 ' + tx(688) + ',524 ' + tx(688) + ',536 ' + tx(0) + ',582" fill="#2E1B10" stroke="#78532B" stroke-width="1"/>';
        g += '<line x1="' + tx(0) + '" y1="530" x2="' + tx(688) + '" y2="514" stroke="#5C381F" stroke-width="2.4"/>';
        for (let b = 0; b < 14; b++) {
          const f = b / 13;
          const bx = tx(Math.round(28 + f * 630));
          const yTop = Math.round(530 - f * 16);
          const yBot = Math.round(564 - f * 36);
          g += '<line x1="' + bx + '" y1="' + yTop + '" x2="' + bx + '" y2="' + yBot + '" stroke="#452714" stroke-width="1.8"/>';
        }
        /* Vertical Timber Pillars Separating Townhouses */
        [[212, 224, 798], [388, 310, 720], [538, 386, 654]].forEach(function (pl) {
          g += '<line x1="' + tx(pl[0]) + '" y1="' + pl[1] + '" x2="' + tx(pl[0]) + '" y2="' + pl[2] + '" stroke="#2B180E" stroke-width="5"/>';
        });
        /* Receding Yin-Yang Clay Tile Roofs with Rib Lines */
        g += '<polygon points="' + tx(0) + ',112 ' + tx(340) + ',280 ' + tx(272) + ',310 ' + tx(0) + ',190" fill="#182636" stroke="#64748B" stroke-width="1.1"/>';
        g += '<polygon points="' + tx(340) + ',280 ' + tx(565) + ',394 ' + tx(518) + ',412 ' + tx(295) + ',308" fill="#13202E" stroke="#475569" stroke-width="1"/>';
        g += '<polygon points="' + tx(565) + ',394 ' + tx(688) + ',460 ' + tx(658) + ',470 ' + tx(536) + ',410" fill="#0F1A26"/>';
        for (let r = 1; r <= 7; r++) {
          const rx = tx(r * 42);
          g += '<line x1="' + rx + '" y1="' + Math.round(112 + r * 20) + '" x2="' + tx(r * 42 - 28) + '" y2="' + Math.round(190 + r * 18) + '" stroke="#334E6B" stroke-width="0.9"/>';
        }
        /* Upper Vintage Teal Louvered Windows */
        g += drawShutterWin([[52, 330], [166, 372], [166, 514], [52, 502]], [[68, 348], [150, 382], [150, 492], [68, 482]], side);
        g += drawShutterWin([[240, 400], [330, 432], [330, 542], [240, 532]], [[252, 414], [318, 440], [318, 524], [252, 516]], side);
        g += drawShutterWin([[414, 460], [482, 484], [482, 566], [414, 558]], [[423, 470], [473, 490], [473, 552], [423, 546]], side);
        /* Ground-Floor Glowing Merchant Doorways with Wooden Mullions */
        g += '<polygon points="' + tx(42) + ',586 ' + tx(188) + ',562 ' + tx(188) + ',814 ' + tx(42) + ',880" fill="#2F190D" stroke="#F7C968" stroke-width="1.2"/>';
        g += '<polygon points="' + tx(60) + ',604 ' + tx(170) + ',584 ' + tx(170) + ',800 ' + tx(60) + ',856" fill="url(#' + p + 'doorglow)"/>';
        g += '<line x1="' + tx(115) + '" y1="594" x2="' + tx(115) + '" y2="828" stroke="#3B2112" stroke-width="2.4"/>';
        g += '<polygon points="' + tx(258) + ',568 ' + tx(362) + ',554 ' + tx(362) + ',734 ' + tx(258) + ',780" fill="#2F190D" stroke="#0F4C5C" stroke-width="1.3"/>';
        g += '<polygon points="' + tx(272) + ',582 ' + tx(348) + ',570 ' + tx(348) + ',724 ' + tx(272) + ',762" fill="url(#' + p + 'doorglow)"/>';
        g += '<line x1="' + tx(310) + '" y1="576" x2="' + tx(310) + '" y2="744" stroke="#3B2112" stroke-width="2"/>';
        /* Hanging Carved Heritage Shop Signboards + Wall Mini-Lanterns */
        g += '<line x1="' + tx(212) + '" y1="365" x2="' + tx(248) + '" y2="365" stroke="#92400E" stroke-width="2"/>';
        g += '<rect x="' + (flip ? (1600 - 246) : 222) + '" y="366" width="24" height="58" rx="3" fill="#7F1D1D" stroke="#F7C968" stroke-width="1.2"/>';
        g += '<line x1="' + (flip ? (1600 - 234) : 234) + '" y1="376" x2="' + (flip ? (1600 - 234) : 234) + '" y2="414" stroke="#FDE68A" stroke-width="1.5" stroke-dasharray="4 4"/>';
        g += '<circle cx="' + tx(206) + '" cy="586" r="14" fill="url(#' + p + 'hglow)" opacity="0.8"/><ellipse cx="' + tx(206) + '" cy="586" rx="7" ry="9" fill="#DC2626" stroke="#FEF08A" stroke-width="0.9"/>';
        g += '<circle cx="' + tx(384) + '" cy="566" r="11" fill="url(#' + p + 'hglow)" opacity="0.72"/><ellipse cx="' + tx(384) + '" cy="566" rx="5.5" ry="7" fill="#F59E0B" stroke="#FFFBEB" stroke-width="0.8"/>';
        /* Ceramic Potted Plants by Shopfronts */
        g += '<g transform="translate(' + tx(226) + ', 784)"><polygon points="-12,0 12,0 9,20 -9,20" fill="#7C2D12" stroke="#D97706" stroke-width="0.9"/><path d="M0,0 Q-18,-22 -24,-8 Q-10,-8 0,0 Q18,-24 24,-10 Q10,-8 0,0 Q0,-30 6,-26 Q4,-10 0,0 Z" fill="#15803D" fill-opacity="0.82"/></g>';
        return g;
      };

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#060D1A"/>' +
              '<stop offset="42%" stop-color="#0E2038"/>' +
              '<stop offset="76%" stop-color="#193757"/>' +
              '<stop offset="100%" stop-color="#284B6E"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'wallL" x1="0" y1="0" x2="1" y2="0.2">' +
              '<stop offset="0%" stop-color="#8B632B"/>' +
              '<stop offset="55%" stop-color="#6B4A1F"/>' +
              '<stop offset="100%" stop-color="#3B2813"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'wallR" x1="1" y1="0" x2="0" y2="0.2">' +
              '<stop offset="0%" stop-color="#8B632B"/>' +
              '<stop offset="55%" stop-color="#6B4A1F"/>' +
              '<stop offset="100%" stop-color="#3B2813"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'doorglow" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#FEF08A" stop-opacity="0.85"/>' +
              '<stop offset="65%" stop-color="#F59E0B" stop-opacity="0.72"/>' +
              '<stop offset="100%" stop-color="#9A3412" stop-opacity="0.65"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'street" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#1A2E47"/>' +
              '<stop offset="45%" stop-color="#101E30"/>' +
              '<stop offset="100%" stop-color="#070E1A"/>' +
            '</linearGradient>' +
            '<radialGradient id="' + p + 'hglow" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FEF08A" stop-opacity="0.92"/>' +
              '<stop offset="46%" stop-color="#F59E0B" stop-opacity="0.34"/>' +
              '<stop offset="100%" stop-color="#0E2038" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'archglow" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FEF08A" stop-opacity="0.72"/>' +
              '<stop offset="50%" stop-color="#F59E0B" stop-opacity="0.26"/>' +
              '<stop offset="100%" stop-color="#193757" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'refPink" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#EC4899" stop-opacity="0.45"/>' +
              '<stop offset="58%" stop-color="#DB2777" stop-opacity="0.16"/>' +
              '<stop offset="100%" stop-color="#101E30" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'refGold" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FDE047" stop-opacity="0.48"/>' +
              '<stop offset="58%" stop-color="#F59E0B" stop-opacity="0.18"/>' +
              '<stop offset="100%" stop-color="#101E30" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'refTeal" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#2DD4BF" stop-opacity="0.42"/>' +
              '<stop offset="58%" stop-color="#0D9488" stop-opacity="0.15"/>' +
              '<stop offset="100%" stop-color="#101E30" stop-opacity="0"/>' +
            '</radialGradient>' +
          '</defs>' +
          /* Blue-Hour Twilight Sky over the Narrow Historic Street */
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          renderStarField(stars, '#E0F2FE') +
          '<g transform="translate(800, 74)">' +
            '<circle cx="0" cy="0" r="38" fill="#BAE6FD" fill-opacity="0.18"/>' +
            '<path d="M-3,-18 A20,20 0 1 0 16,11 A15,15 0 1 1 -3,-18 Z" fill="#FEF9C3"/>' +
          '</g>' +
          /* Distant Luminous Heritage Archway & Temple Gate at the Vanishing Point */
          '<circle cx="800" cy="524" r="185" fill="url(#' + p + 'archglow)"/>' +
          '<g transform="translate(800, 588)">' +
            '<rect x="-112" y="-128" width="224" height="128" fill="#3B2A1A" stroke="#78532B" stroke-width="1"/>' +
            '<path d="M-128,-126 Q0,-172 128,-126 Q0,-148 -128,-126 Z" fill="#182230" stroke="#F7C968" stroke-width="1"/>' +
            '<path d="M-74,-154 Q0,-188 74,-154 Q0,-170 -74,-154 Z" fill="#182230" stroke="#F7C968" stroke-width="1"/>' +
            '<path d="M-36,0 L-36,-62 A36,36 0 0 1 36,-62 L36,0 Z" fill="url(#' + p + 'doorglow)" stroke="#FDE68A" stroke-width="1.2"/>' +
          '</g>' +
          /* Wet Cobblestone Alley Street with Soft Radial Rain-Sheen Reflections */
          '<polygon points="0,900 688,585 912,585 1600,900" fill="url(#' + p + 'street)"/>' +
          '<ellipse cx="800" cy="655" rx="185" ry="42" fill="url(#' + p + 'refGold)"/>' +
          '<ellipse cx="565" cy="755" rx="180" ry="38" fill="url(#' + p + 'refPink)"/>' +
          '<ellipse cx="1045" cy="762" rx="185" ry="38" fill="url(#' + p + 'refTeal)"/>' +
          '<ellipse cx="715" cy="842" rx="240" ry="48" fill="url(#' + p + 'refGold)"/>' +
          '<ellipse cx="975" cy="854" rx="220" ry="44" fill="url(#' + p + 'refPink)"/>' +
          cobblesSvg +
          /* Detailed Left & Right 3D Perspective Hoi An Townhouses */
          drawShophouseSide('L') +
          drawShophouseSide('R') +
          /* Vintage Vietnamese Bicycle with Rattan Basket Parked by the Right Shophouse */
          '<g transform="translate(1162, 772)" fill="none">' +
            '<circle cx="-30" cy="0" r="22" stroke="#CBD5E1" stroke-width="2.2"/>' +
            '<circle cx="30" cy="0" r="22" stroke="#CBD5E1" stroke-width="2.2"/>' +
            '<path d="M-30,0 L-6,-24 L26,-24 L30,0 M-6,-24 L4,0 L-30,0 M22,-34 L34,-34 M-14,-28 L2,-28" stroke="#E2E8F0" stroke-width="2.2"/>' +
            '<path d="M26,-34 L44,-34 L40,-18 L24,-18 Z" fill="#B45309" stroke="#FDE68A" stroke-width="1"/>' +
          '</g>' +
          /* Organic Lush Magenta Bougainvillea Vines Cascading Over Both Sides */
          drawVineCluster('L') +
          drawVineCluster('R') +
          /* 4 Receding Overhead Lantern Rows Creating Dramatic 3D Perspective Canopy */
          cablesSvg +
          lanternsSvg +
          drawCornerFiligree('#F7C968', 0.36, 'heritage') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 9 (DARK): DEM CUC QUANG BAC CUC — 5 TANG REM TIA SANG, LANG GO & VINH BANG
       ---------------------------------------------------------------------- */
    if (sid === 'aurora-borealis') {
      const stars = [];
      let seedS = 73;
      for (let si = 0; si < 42; si++) {
        seedS = (seedS * 16807) % 2147483647;
        const sx = 40 + (seedS % 1520);
        seedS = (seedS * 16807) % 2147483647;
        const sy = 30 + (seedS % 360);
        const sr = (si % 6 === 0) ? 2.3 : (1.1 + (si % 3) * 0.35);
        const sc = (si % 3 === 0) ? '#CCFBF1' : ((si % 3 === 1) ? '#E0F2FE' : '#DDD6FE');
        stars.push([sx, sy, sr, sc]);
      }

      /* 68 Feathered Vertical Luminous Aurora Light Shafts */
      let auroraRays = '<g opacity="0.68">';
      for (let i = 0; i < 68; i++) {
        const rx = 18 + i * 23.2;
        const wave = Math.sin(i * 0.16) * 86 + Math.cos(i * 0.09) * 38;
        const yTop = Math.round(92 + wave);
        const rayH = Math.round(165 + (i % 6) * 32);
        auroraRays += '<rect x="' + rx.toFixed(1) + '" y="' + yTop + '" width="' + (5 + (i % 4) * 2.5) + '" height="' + rayH + '" rx="3" fill="url(#' + p + 'ray_' + (i % 3) + ')" fill-opacity="0.56"/>';
      }
      auroraRays += '</g>';

      const drawSnowflake = function (cx, cy, r) {
        let arms = '';
        for (let a = 0; a < 6; a++) {
          arms += '<g transform="rotate(' + (a * 60) + ')"><line x1="0" y1="0" x2="0" y2="' + (-r) + '"/><path d="M-4,' + (-r * 0.60).toFixed(1) + ' L0,' + (-r * 0.78).toFixed(1) + ' L4,' + (-r * 0.60).toFixed(1) + '"/></g>';
        }
        return '<g transform="translate(' + cx + ',' + cy + ')" stroke="#A7F3D0" stroke-width="1.2" fill="none" opacity="0.44">' + arms + '</g>';
      };

      /* Glowing Nordic Timber Cabin Helper */
      const drawCabin = function (cx, cy, sc) {
        return (
          '<g transform="translate(' + cx + ',' + cy + ') scale(' + sc + ')">' +
            '<circle cx="0" cy="-16" r="46" fill="#FBBF24" fill-opacity="0.18"/>' +
            '<path d="M-32,0 L-32,-22 L-40,-22 L0,-48 L40,-22 L32,-22 L32,0 Z" fill="#0B1E2D" stroke="#67E8D8" stroke-width="1" stroke-opacity="0.55"/>' +
            '<path d="M-42,-22 L0,-50 L42,-22" fill="none" stroke="#E2E8F0" stroke-width="3" stroke-linecap="round"/>' +
            '<rect x="-20" y="-19" width="12" height="12" rx="1" fill="#FEF08A"/>' +
            '<rect x="6" y="-19" width="12" height="12" rx="1" fill="#FBBF24"/>' +
            '<polygon points="-5,-26 5,-26 0,-36" fill="#FDE68A" fill-opacity="0.88"/>' +
          '</g>'
        );
      };

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#030A14"/>' +
              '<stop offset="45%" stop-color="#071D2E"/>' +
              '<stop offset="82%" stop-color="#0D3144"/>' +
              '<stop offset="100%" stop-color="#113B4F"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'aur1" x1="0" y1="0" x2="1" y2="0.25">' +
              '<stop offset="0%" stop-color="#10B981" stop-opacity="0"/>' +
              '<stop offset="18%" stop-color="#34D399" stop-opacity="0.72"/>' +
              '<stop offset="48%" stop-color="#22D3EE" stop-opacity="0.65"/>' +
              '<stop offset="76%" stop-color="#A855F7" stop-opacity="0.54"/>' +
              '<stop offset="100%" stop-color="#EC4899" stop-opacity="0"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'aur2" x1="0" y1="0" x2="1" y2="0.15">' +
              '<stop offset="0%" stop-color="#059669" stop-opacity="0"/>' +
              '<stop offset="28%" stop-color="#6EE7B7" stop-opacity="0.68"/>' +
              '<stop offset="64%" stop-color="#38BDF8" stop-opacity="0.56"/>' +
              '<stop offset="92%" stop-color="#818CF8" stop-opacity="0.38"/>' +
              '<stop offset="100%" stop-color="#818CF8" stop-opacity="0"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'ray_0" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#C084FC" stop-opacity="0"/>' +
              '<stop offset="35%" stop-color="#34D399" stop-opacity="0.88"/>' +
              '<stop offset="75%" stop-color="#6EE7B7" stop-opacity="0.92"/>' +
              '<stop offset="100%" stop-color="#10B981" stop-opacity="0"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'ray_1" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#818CF8" stop-opacity="0"/>' +
              '<stop offset="45%" stop-color="#22D3EE" stop-opacity="0.86"/>' +
              '<stop offset="80%" stop-color="#67E8F9" stop-opacity="0.88"/>' +
              '<stop offset="100%" stop-color="#0284C7" stop-opacity="0"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'ray_2" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#E879F9" stop-opacity="0"/>' +
              '<stop offset="45%" stop-color="#A78BFA" stop-opacity="0.78"/>' +
              '<stop offset="82%" stop-color="#34D399" stop-opacity="0.75"/>' +
              '<stop offset="100%" stop-color="#6366F1" stop-opacity="0"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'fjord" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#0B2A3C"/>' +
              '<stop offset="55%" stop-color="#061926"/>' +
              '<stop offset="100%" stop-color="#04101A"/>' +
            '</linearGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          renderStarField(stars, '#E0F2FE') +
          drawSnowflake(84, 86, 26) +
          drawSnowflake(1516, 86, 26) +
          /* 3 Sweeping Aurora Ribbons + 68 Vertical Luminous Light Shafts */
          '<g class="lumi-sc-aurora-a">' +
            '<path d="M-60,360 Q260,82 640,238 T1360,122 T1660,255 L1660,420 Q1315,268 975,368 T265,482 L-60,445 Z" fill="url(#' + p + 'aur1)"/>' +
            auroraRays +
          '</g>' +
          '<g class="lumi-sc-aurora-b">' +
            '<path d="M-30,448 Q355,205 795,318 T1630,192 L1630,368 Q1215,442 760,455 T-30,548 Z" fill="url(#' + p + 'aur2)"/>' +
            '<path d="M80,295 Q480,152 940,248 T1580,138" fill="none" stroke="#99F6EA" stroke-width="2.6" stroke-opacity="0.62"/>' +
          '</g>' +
          /* Multi-Layered Faceted Glacial Alpine Mountains catching Aurora Glow */
          '<path d="M0,672 L135,512 L272,616 L455,442 L645,596 L845,472 L1045,606 L1255,436 L1445,584 L1600,498 L1600,736 L0,736 Z" fill="#0F2D42"/>' +
          '<g fill="#BAE6FD" fill-opacity="0.38">' +
            '<polygon points="455,442 548,554 482,532 455,568 418,526"/>' +
            '<polygon points="845,472 918,564 868,546 840,574 805,536"/>' +
            '<polygon points="1255,436 1352,554 1288,530 1254,566 1212,522"/>' +
            '<polygon points="135,512 192,588 152,570 112,592"/>' +
          '</g>' +
          '<g fill="#34D399" fill-opacity="0.22">' +
            '<polygon points="455,442 390,545 455,568"/>' +
            '<polygon points="1255,436 1185,545 1254,566"/>' +
          '</g>' +
          '<path d="M0,722 L195,595 L385,680 L595,546 L795,668 L1015,576 L1225,678 L1425,542 L1600,656 L1600,742 L0,742 Z" fill="#081C2B"/>' +
          /* Dense Snow-Dusted Pine Forest & Cozy Nordic Fjord Village (4 Cabins + Jetty) */
          drawPineForest(738, 10, 880, 18, 13, '#05111C', 0.96) +
          drawPineForest(738, 1310, 1592, 18, 29, '#05111C', 0.96) +
          drawCabin(975, 738, 0.95) +
          drawCabin(1078, 738, 1.18) +
          drawCabin(1182, 738, 0.90) +
          drawCabin(1264, 738, 0.78) +
          /* Mirror Fjord Lake with Vivid Aurora Reflection, Floating Ice Floes & Warm Village Glow */
          '<rect x="0" y="736" width="1600" height="164" fill="url(#' + p + 'fjord)"/>' +
          '<ellipse cx="480" cy="792" rx="370" ry="26" fill="#2DD4BF" fill-opacity="0.30"/>' +
          '<ellipse cx="860" cy="828" rx="340" ry="22" fill="#38BDF8" fill-opacity="0.24"/>' +
          '<ellipse cx="1290" cy="798" rx="260" ry="18" fill="#A78BFA" fill-opacity="0.22"/>' +
          /* Crystalline Floating Icebergs on Fjord */
          '<g fill="#BAE6FD" fill-opacity="0.46" stroke="#E0F2FE" stroke-width="0.9">' +
            '<polygon points="180,828 228,808 296,818 326,834 196,836"/>' +
            '<polygon points="620,858 665,840 725,850 748,862 632,864"/>' +
          '</g>' +
          '<g fill="#FBBF24" opacity="0.62">' +
            '<ellipse cx="975" cy="762" rx="22" ry="4"/><ellipse cx="1078" cy="764" rx="28" ry="5"/>' +
            '<ellipse cx="1078" cy="788" rx="18" ry="3.5"/><ellipse cx="1182" cy="762" rx="20" ry="4"/>' +
          '</g>' +
          drawCornerFiligree('#67E8D8', 0.34, 'tech') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 10 (DARK): DAI NGAN HA & TINH VAN VU TRU — SAO THO, HO GUONG & DAI THIEN VAN
       ---------------------------------------------------------------------- */
    if (sid === 'milky-galaxy') {
      const stars = [];
      let seedG = 109;
      for (let gi = 0; gi < 78; gi++) {
        seedG = (seedG * 16807) % 2147483647;
        const gx = 28 + (seedG % 1544);
        seedG = (seedG * 16807) % 2147483647;
        const gy = 24 + (seedG % 590);
        const gr = (gi % 7 === 0) ? 2.4 : (0.9 + (gi % 4) * 0.35);
        const cols = ['#FFFFFF', '#DDD6FE', '#BAE6FD', '#FBCFE8', '#FEF08A'];
        stars.push([gx, gy, gr, cols[gi % cols.length]]);
      }

      /* Precision 60-Tick Celestial Armillary Ring */
      let armTicks = '';
      for (let t = 0; t < 60; t++) {
        const ang = (t * 6) * Math.PI / 180;
        const r1 = 236;
        const r2 = (t % 5 === 0) ? 254 : 244;
        armTicks += '<line x1="' + (815 + Math.cos(ang) * r1).toFixed(1) + '" y1="' + (322 + Math.sin(ang) * r1).toFixed(1) +
                    '" x2="' + (815 + Math.cos(ang) * r2).toFixed(1) + '" y2="' + (322 + Math.sin(ang) * r2).toFixed(1) + '"/>';
      }

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="1" y2="1">' +
              '<stop offset="0%" stop-color="#050412"/>' +
              '<stop offset="45%" stop-color="#110B2E"/>' +
              '<stop offset="82%" stop-color="#1A1142"/>' +
              '<stop offset="100%" stop-color="#0B0922"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'mw" x1="0" y1="1" x2="1" y2="0">' +
              '<stop offset="0%" stop-color="#312E81" stop-opacity="0"/>' +
              '<stop offset="22%" stop-color="#7C3AED" stop-opacity="0.44"/>' +
              '<stop offset="48%" stop-color="#E879F9" stop-opacity="0.46"/>' +
              '<stop offset="68%" stop-color="#38BDF8" stop-opacity="0.38"/>' +
              '<stop offset="100%" stop-color="#1E1B4B" stop-opacity="0"/>' +
            '</linearGradient>' +
            '<radialGradient id="' + p + 'core" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FEF08A" stop-opacity="0.52"/>' +
              '<stop offset="32%" stop-color="#F472B6" stop-opacity="0.34"/>' +
              '<stop offset="65%" stop-color="#7C3AED" stop-opacity="0.16"/>' +
              '<stop offset="100%" stop-color="#110B2E" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'neb2" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#38BDF8" stop-opacity="0.44"/>' +
              '<stop offset="52%" stop-color="#6366F1" stop-opacity="0.18"/>' +
              '<stop offset="100%" stop-color="#0B0920" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<radialGradient id="' + p + 'planet" cx="32%" cy="28%" r="72%">' +
              '<stop offset="0%" stop-color="#FEF3C7"/>' +
              '<stop offset="38%" stop-color="#E879F9"/>' +
              '<stop offset="72%" stop-color="#6D28D9"/>' +
              '<stop offset="100%" stop-color="#1E1047"/>' +
            '</radialGradient>' +
            '<linearGradient id="' + p + 'shoot" x1="0" y1="0" x2="1" y2="1">' +
              '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>' +
              '<stop offset="100%" stop-color="#FEF9C3" stop-opacity="0.98"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'lake" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#130E32"/>' +
              '<stop offset="100%" stop-color="#060414"/>' +
            '</linearGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          /* Rich Multicolor Volumetric Milky Way Band + Golden-Rose Galactic Core */
          '<path d="M-80,740 Q460,420 960,215 T1680,-60 L1680,210 Q1145,455 615,665 T-80,935 Z" fill="url(#' + p + 'mw)"/>' +
          '<ellipse cx="875" cy="278" rx="390" ry="185" transform="rotate(-24 875 278)" fill="url(#' + p + 'core)"/>' +
          '<ellipse cx="485" cy="485" rx="370" ry="165" transform="rotate(-24 485 485)" fill="url(#' + p + 'neb2)"/>' +
          '<ellipse cx="1295" cy="145" rx="280" ry="135" transform="rotate(-24 1295 145)" fill="url(#' + p + 'neb2)"/>' +
          /* Celestial Star-Chart Armillary Ring & Glowing Constellations */
          '<g fill="none" stroke="#DDD6FE" stroke-opacity="0.26" stroke-width="1.1">' +
            '<circle cx="815" cy="322" r="254"/>' +
            '<circle cx="815" cy="322" r="236" stroke-dasharray="3 6"/>' +
            '<ellipse cx="815" cy="322" rx="254" ry="88" transform="rotate(-22 815 322)"/>' +
            '<ellipse cx="815" cy="322" rx="254" ry="88" transform="rotate(34 815 322)"/>' +
            armTicks +
          '</g>' +
          '<g fill="none" stroke="#C4B5FD" stroke-width="1.2" stroke-opacity="0.52" stroke-dasharray="4 4">' +
            '<polyline points="355,95 468,185 575,112 695,222 818,136 942,196 1068,88"/>' +
            '<polyline points="1168,184 1285,112 1408,192 1515,86"/>' +
          '</g>' +
          /* Banded Ringed Saturn Gas Giant Upper-Left */
          '<g transform="translate(245, 206)">' +
            '<circle cx="0" cy="0" r="88" fill="#A855F7" fill-opacity="0.16"/>' +
            '<ellipse cx="0" cy="0" rx="102" ry="26" transform="rotate(-18)" fill="none" stroke="#E9D5FF" stroke-width="6.5" stroke-opacity="0.46"/>' +
            '<ellipse cx="0" cy="0" rx="84" ry="21" transform="rotate(-18)" fill="none" stroke="#FEF08A" stroke-width="2.4" stroke-opacity="0.62"/>' +
            '<circle cx="0" cy="0" r="44" fill="url(#' + p + 'planet)"/>' +
            '<path d="M-40,-12 Q0,-4 40,-12 M-43,4 Q0,12 43,4 M-35,20 Q0,26 35,20" fill="none" stroke="#FEF3C7" stroke-width="1.5" stroke-opacity="0.34"/>' +
            '<path d="M-97,30 A102,26 -18 0 0 97,-30" fill="none" stroke="#F5D0FE" stroke-width="4.2" stroke-opacity="0.82"/>' +
          '</g>' +
          /* 78 Multi-Color Twinkling Stars + 4 Meteor Streaks */
          renderStarField(stars, '#EDE9FE') +
          '<line class="lumi-sc-shoot" x1="415" y1="98" x2="568" y2="188" stroke="url(#' + p + 'shoot)" stroke-width="2.6" stroke-linecap="round"/>' +
          '<line class="lumi-sc-shoot" x1="1085" y1="74" x2="1225" y2="152" stroke="url(#' + p + 'shoot)" stroke-width="2.2" stroke-linecap="round"/>' +
          '<line class="lumi-sc-shoot" x1="720" y1="62" x2="835" y2="128" stroke="url(#' + p + 'shoot)" stroke-width="1.8" stroke-linecap="round"/>' +
          /* Craggy Mountain Cliffs Framing a Star-Mirroring Alpine Lake + Twin Illuminated Observatory */
          '<path d="M0,695 L165,585 L345,672 L535,625 L715,728 L945,728 L1135,612 L1345,568 L1600,645 L1600,742 L0,742 Z" fill="#0F0B26"/>' +
          drawPineForest(724, 8, 430, 19, 19, '#070517', 0.96) +
          /* Twin Illuminated Astronomical Observatory Complex on Right Peak */
          '<g transform="translate(1315, 626)">' +
            '<circle cx="0" cy="-12" r="95" fill="#A855F7" fill-opacity="0.18"/>' +
            '<path d="M-58,0 A58,58 0 0 1 58,0 Z" fill="#1E1748" stroke="#C4B5FD" stroke-width="1.4"/>' +
            '<rect x="-68" y="-2" width="136" height="44" rx="4" fill="#141033" stroke="#7C3AED" stroke-width="1.2"/>' +
            '<rect x="-46" y="10" width="20" height="14" rx="1.5" fill="#FEF08A" fill-opacity="0.86"/>' +
            '<rect x="-14" y="10" width="20" height="14" rx="1.5" fill="#38BDF8" fill-opacity="0.84"/>' +
            '<rect x="18" y="10" width="20" height="14" rx="1.5" fill="#FEF08A" fill-opacity="0.82"/>' +
            '<line x1="12" y1="-46" x2="78" y2="-96" stroke="#F5D0FE" stroke-width="4.5" stroke-linecap="round"/>' +
            '<path d="M-138,18 A32,32 0 0 1 -74,18 Z" fill="#1E1748" stroke="#C4B5FD" stroke-width="1.2"/>' +
            '<rect x="-144" y="16" width="76" height="26" rx="3" fill="#141033"/>' +
            '<rect x="-120" y="24" width="16" height="10" rx="1" fill="#38BDF8" fill-opacity="0.78"/>' +
          '</g>' +
          /* Crystal Alpine Star-Mirror Lake Below */
          '<rect x="0" y="736" width="1600" height="164" fill="url(#' + p + 'lake)"/>' +
          '<ellipse cx="815" cy="805" rx="395" ry="26" fill="#C084FC" fill-opacity="0.22"/>' +
          '<ellipse cx="520" cy="836" rx="280" ry="18" fill="#38BDF8" fill-opacity="0.20"/>' +
          '<ellipse cx="1315" cy="774" rx="68" ry="6" fill="#FEF08A" fill-opacity="0.34"/>' +
          '<g fill="#EDE9FE" opacity="0.58">' +
            '<circle cx="495" cy="788" r="1.6"/><circle cx="645" cy="818" r="1.4"/><circle cx="815" cy="796" r="2.0"/>' +
            '<circle cx="965" cy="834" r="1.5"/><circle cx="1115" cy="792" r="1.6"/><circle cx="725" cy="858" r="1.3"/>' +
          '</g>' +
          drawCornerFiligree('#CEBEFF', 0.34, 'tech') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 6 (DARK): DEM CONG NGHE OBSIDIAN — LA BAN THIEN VAN & CHAN TROI AI
       ---------------------------------------------------------------------- */
    if (sid === 'obsidian-core') {
      const stars = [
        [120, 82, 2.0, '#E2E8F0'], [395, 138, 1.3], [685, 72, 2.1, '#94A3B8'], [1015, 124, 1.4],
        [1365, 78, 2.2, '#E2E8F0'], [1515, 184, 1.3], [275, 255, 1.2], [1165, 238, 1.4]
      ];
      /* Precision 72-Tick Astrolabe Compass Ring */
      let compassTicks = '';
      for (let i = 0; i < 72; i++) {
        const a = (i * 5) * Math.PI / 180;
        const r1 = 212;
        const r2 = (i % 6 === 0) ? 232 : ((i % 3 === 0) ? 224 : 219);
        compassTicks += '<line x1="' + (1210 + Math.cos(a) * r1).toFixed(1) + '" y1="' + (268 + Math.sin(a) * r1).toFixed(1) +
                        '" x2="' + (1210 + Math.cos(a) * r2).toFixed(1) + '" y2="' + (268 + Math.sin(a) * r2).toFixed(1) + '"/>';
      }
      /* Subtle Hexagonal Tech Micro-Lattice Upper-Left */
      let hexGrid = '<g fill="none" stroke="#94A3B8" stroke-width="1" stroke-opacity="0.28">';
      for (let row = 0; row < 4; row++) {
        for (let col = 0; col < 6; col++) {
          const hx = 68 + col * 52 + (row % 2) * 26;
          const hy = 68 + row * 45;
          hexGrid += '<polygon points="' + hx + ',' + (hy - 18) + ' ' + (hx + 16) + ',' + (hy - 9) + ' ' + (hx + 16) + ',' + (hy + 9) + ' ' + hx + ',' + (hy + 18) + ' ' + (hx - 16) + ',' + (hy + 9) + ' ' + (hx - 16) + ',' + (hy - 9) + '"/>';
        }
      }
      hexGrid += '</g>';

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="1" y2="1">' +
              '<stop offset="0%" stop-color="#07080B"/>' +
              '<stop offset="52%" stop-color="#131824"/>' +
              '<stop offset="100%" stop-color="#090C12"/>' +
            '</linearGradient>' +
            '<radialGradient id="' + p + 'orb" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#94A3B8" stop-opacity="0.40"/>' +
              '<stop offset="48%" stop-color="#38BDF8" stop-opacity="0.14"/>' +
              '<stop offset="100%" stop-color="#090A0C" stop-opacity="0"/>' +
            '</radialGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          hexGrid +
          '<circle cx="1210" cy="268" r="370" fill="url(#' + p + 'orb)"/>' +
          renderStarField(stars, '#CBD5E1') +
          /* Intricate Orbital Astrolabe Mandala */
          '<g fill="none" stroke="#CBD5E1" stroke-opacity="0.44">' +
            '<circle cx="1210" cy="268" r="232" stroke-width="1.3"/>' +
            '<circle cx="1210" cy="268" r="172" stroke-width="1.1" stroke-dasharray="6 8"/>' +
            '<circle cx="1210" cy="268" r="108" stroke-width="1.2"/>' +
            '<ellipse cx="1210" cy="268" rx="310" ry="104" transform="rotate(-16 1210 268)" stroke-width="1.4" stroke="#58E096" stroke-opacity="0.42"/>' +
            '<ellipse cx="1210" cy="268" rx="260" ry="82" transform="rotate(22 1210 268)" stroke-width="1.1" stroke-dasharray="4 6"/>' +
            '<line x1="940" y1="268" x2="1480" y2="268" stroke-opacity="0.28"/>' +
            '<line x1="1210" y1="20" x2="1210" y2="510" stroke-opacity="0.28"/>' +
            compassTicks +
          '</g>' +
          '<circle cx="1364" cy="182" r="5" fill="#58E096"/>' +
          '<circle cx="1062" cy="342" r="4" fill="#38BDF8"/>' +
          /* Futuristic Skyline & Perspective Cyber Horizon Grid */
          '<g fill="#0E131E" stroke="#475569" stroke-width="1.1">' +
            '<rect x="70" y="618" width="44" height="96"/><rect x="122" y="578" width="58" height="136"/>' +
            '<rect x="188" y="632" width="38" height="82"/><path d="M242,714 L268,548 L294,714 Z"/>' +
            '<rect x="312" y="608" width="52" height="106"/><rect x="1310" y="592" width="54" height="122"/>' +
            '<path d="M1382,714 L1412,535 L1442,714 Z"/><rect x="1458" y="618" width="64" height="96"/>' +
          '</g>' +
          '<g fill="#58E096" fill-opacity="0.55">' +
            '<rect x="132" y="594" width="12" height="3"/><rect x="152" y="594" width="12" height="3"/><rect x="132" y="612" width="12" height="3"/><rect x="152" y="628" width="12" height="3"/>' +
            '<rect x="1324" y="612" width="12" height="3"/><rect x="1342" y="628" width="12" height="3"/><rect x="1474" y="638" width="14" height="3"/><rect x="1496" y="654" width="14" height="3"/>' +
            '<circle cx="268" cy="548" r="3"/><circle cx="1412" cy="535" r="3"/>' +
          '</g>' +
          '<g fill="none" stroke="#64748B" stroke-opacity="0.34" stroke-width="1">' +
            '<path d="M0,714 L1600,714 M0,746 L1600,746 M0,786 L1600,786 M0,836 L1600,836"/>' +
            '<path d="M800,664 L40,900 M800,664 L320,900 M800,664 L560,900 M800,664 L800,900 M800,664 L1040,900 M800,664 L1280,900 M800,664 L1560,900"/>' +
          '</g>' +
          drawCornerFiligree('#B4BCCB', 0.30, 'tech') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 2 (LIGHT): BINH MINH HO TAY — CHUA TRAN QUOC, CAU NHAT TAN & DAM SEN
       ---------------------------------------------------------------------- */
    if (sid === 'hanoi-sunrise') {
      /* 14 Golden Sunrise God-Rays */
      let sunRays = '<g opacity="0.24">';
      for (let r = 0; r < 14; r++) {
        const a1 = (-168 + r * 12.5) * Math.PI / 180;
        const a2 = (-163 + r * 12.5) * Math.PI / 180;
        sunRays += '<polygon points="1080,432 ' + (1080 + Math.cos(a1) * 950).toFixed(0) + ',' + (432 + Math.sin(a1) * 950).toFixed(0) + ' ' +
                   (1080 + Math.cos(a2) * 950).toFixed(0) + ',' + (432 + Math.sin(a2) * 950).toFixed(0) + '" fill="#FFFFFF"/>';
      }
      sunRays += '</g>';

      /* Authentic 11-Tier Tran Quoc Pagoda Tower */
      let pagodaTiers = '';
      for (let t = 0; t < 8; t++) {
        const tw = 44 - t * 3.8;
        const ty = 580 - t * 22;
        pagodaTiers +=
          '<rect x="' + (248 - tw * 0.42).toFixed(1) + '" y="' + (ty - 14) + '" width="' + (tw * 0.84).toFixed(1) + '" height="14" fill="#8A4B34" fill-opacity="0.72"/>' +
          '<path d="M' + (248 - tw * 0.72).toFixed(1) + ',' + (ty - 12) + ' Q248,' + (ty - 24) + ' ' + (248 + tw * 0.72).toFixed(1) + ',' + (ty - 12) + ' L' + (248 + tw * 0.5).toFixed(1) + ',' + (ty - 10) + ' L' + (248 - tw * 0.5).toFixed(1) + ',' + (ty - 10) + ' Z" fill="#703824" fill-opacity="0.82"/>';
      }

      /* Authentic Nhat Tan Cable-Stayed Bridge with Harp Cables */
      let bridgeSvg = '<g stroke="#9A5438" stroke-opacity="0.55" fill="none">';
      const towers = [1190, 1295, 1400, 1505];
      towers.forEach(function (tx) {
        bridgeSvg += '<path d="M' + (tx - 16) + ',595 L' + tx + ',498 L' + (tx + 16) + ',595" stroke-width="2.4"/>';
        for (let c = 1; c <= 4; c++) {
          bridgeSvg += '<line x1="' + tx + '" y1="' + (508 + c * 10) + '" x2="' + (tx - c * 13) + '" y2="594" stroke-width="0.9"/>';
          bridgeSvg += '<line x1="' + tx + '" y1="' + (508 + c * 10) + '" x2="' + (tx + c * 13) + '" y2="594" stroke-width="0.9"/>';
        }
      });
      bridgeSvg += '<line x1="1115" y1="594" x2="1600" y2="594" stroke-width="2.8"/></g>';

      /* Foreground West Lake Lotus Leaves & Pink Blooms */
      const drawPinkLotus = function (lx, ly, sc) {
        return (
          '<g transform="translate(' + lx + ',' + ly + ') scale(' + sc + ')">' +
            '<ellipse cx="-26" cy="18" rx="44" ry="12" fill="#4D7C5D" fill-opacity="0.34"/>' +
            '<ellipse cx="28" cy="22" rx="38" ry="10" fill="#3F6B4E" fill-opacity="0.30"/>' +
            '<path d="M-24,10 Q-18,-14 -4,-4 Q-10,12 -24,10 Z" fill="#F472B6" fill-opacity="0.58"/>' +
            '<path d="M24,10 Q18,-14 4,-4 Q10,12 24,10 Z" fill="#F472B6" fill-opacity="0.58"/>' +
            '<path d="M-15,12 Q-10,-22 0,-12 Q-4,12 -15,12 Z" fill="#F9A8D4" fill-opacity="0.72"/>' +
            '<path d="M15,12 Q10,-22 0,-12 Q4,12 15,12 Z" fill="#F9A8D4" fill-opacity="0.72"/>' +
            '<path d="M-8,12 Q0,-26 8,12 Z" fill="#FCE7F3" fill-opacity="0.88"/>' +
            '<circle cx="0" cy="-2" r="3.2" fill="#F59E0B" fill-opacity="0.8"/>' +
          '</g>'
        );
      };

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#FFF4E8"/>' +
              '<stop offset="40%" stop-color="#FFE0C2"/>' +
              '<stop offset="70%" stop-color="#FCC79B"/>' +
              '<stop offset="100%" stop-color="#FDE8D4"/>' +
            '</linearGradient>' +
            '<radialGradient id="' + p + 'sun" cx="50%" cy="50%" r="50%">' +
              '<stop offset="0%" stop-color="#FFFDF8" stop-opacity="0.98"/>' +
              '<stop offset="32%" stop-color="#FDBA74" stop-opacity="0.70"/>' +
              '<stop offset="68%" stop-color="#FB923C" stop-opacity="0.24"/>' +
              '<stop offset="100%" stop-color="#FFE0C2" stop-opacity="0"/>' +
            '</radialGradient>' +
            '<linearGradient id="' + p + 'lake" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#F7BC8E"/>' +
              '<stop offset="48%" stop-color="#FCDDC2"/>' +
              '<stop offset="100%" stop-color="#FFF5EB"/>' +
            '</linearGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          sunRays +
          '<circle cx="1080" cy="432" r="330" fill="url(#' + p + 'sun)"/>' +
          '<circle cx="1080" cy="432" r="88" fill="#FFFDF5" fill-opacity="0.94"/>' +
          '<g class="lumi-sc-float-x">' +
            drawCloudScroll(295, 185, 1.05, '#FFFFFF', '#F59E0B', 0.75) +
            drawCloudScroll(1140, 152, 0.92, '#FFF8F0', '#FB923C', 0.70) +
          '</g>' +
          '<path d="M0,536 Q320,466 675,512 Q1025,472 1355,508 L1600,488 L1600,602 L0,602 Z" fill="#E6AB85" fill-opacity="0.50"/>' +
          /* Tran Quoc Pagoda Peninsula + Nhat Tan Bridge */
          pagodaTiers +
          '<line x1="248" y1="390" x2="248" y2="414" stroke="#703824" stroke-width="2.2" stroke-opacity="0.8"/>' +
          '<circle cx="248" cy="390" r="4" fill="#F59E0B" fill-opacity="0.85"/>' +
          '<path d="M96,596 Q155,532 215,564 Q248,544 290,564 Q345,538 398,596 Z" fill="#8A4B34" fill-opacity="0.56"/>' +
          bridgeSvg +
          /* Delicate Draping Willow Branches Upper-Left */
          '<g class="lumi-sc-sway-a" stroke="#7C4A32" stroke-opacity="0.34" fill="none" stroke-linecap="round">' +
            '<path d="M0,40 Q95,95 145,255 M24,25 Q125,85 182,218 M58,12 Q155,65 215,180" stroke-width="1.6"/>' +
          '</g>' +
          /* West Lake Surface, Golden Sun Reflections, Wave Filigree & Pink Lotus Pond */
          '<rect x="0" y="594" width="1600" height="306" fill="url(#' + p + 'lake)"/>' +
          drawWaveFiligree(648, 5, '#B45309', 0.14) +
          '<g fill="#FFFFFF" fill-opacity="0.68">' +
            '<ellipse cx="1080" cy="624" rx="142" ry="7.5"/><ellipse cx="1080" cy="650" rx="108" ry="6"/>' +
            '<ellipse cx="1080" cy="678" rx="76" ry="5"/><ellipse cx="1080" cy="708" rx="50" ry="4"/>' +
            '<ellipse cx="1080" cy="738" rx="28" ry="3"/>' +
          '</g>' +
          drawPinkLotus(175, 818, 1.15) +
          drawPinkLotus(318, 845, 0.92) +
          drawPinkLotus(1412, 826, 1.10) +
          '<g stroke="#8A4B34" stroke-width="2.2" fill="none" stroke-linecap="round" opacity="0.56">' +
            '<path d="M620,268 Q634,254 648,268 Q662,254 676,268"/>' +
            '<path d="M698,236 Q708,224 718,236 Q728,224 738,236"/>' +
            '<path d="M668,304 Q677,295 686,304 Q695,295 704,304"/>' +
          '</g>' +
          drawCornerFiligree('#9A3412', 0.24, 'heritage') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 3 (LIGHT): XUAN HOA DAO HA NOI — DAO CO THU, KHANH TET & CHIM EN
       ---------------------------------------------------------------------- */
    if (sid === 'spring-blossom') {
      const flowers = [
        [1490, 96, 1.25], [1395, 138, 1.15], [1312, 178, 1.0], [1235, 132, 0.92],
        [1442, 208, 1.08], [1355, 245, 0.88], [1168, 108, 0.78], [1545, 168, 0.95],
        [1272, 224, 0.82], [1195, 184, 0.76], [108, 795, 1.18], [198, 742, 1.05],
        [282, 704, 0.95], [148, 692, 0.88], [348, 672, 0.82], [238, 808, 0.90]
      ].map(function (fl) {
        return drawBlossomFlower(fl[0], fl[1], fl[2], '#FCE7F3', '#F9A8D4', '#BE185D');
      }).join('');

      const petals = [
        [220, 245, 11, 24, 'a'], [440, 178, 9, -22, 'b'], [685, 285, 12, 34, 'c'],
        [930, 205, 10, -28, 'a'], [1145, 315, 11, 20, 'b'], [1365, 355, 9, -24, 'c'],
        [330, 495, 10, 42, 'b'], [795, 458, 9, -30, 'a'], [1085, 520, 11, 22, 'c'],
        [545, 392, 8, 15, 'a'], [1265, 468, 10, -18, 'b'], [165, 425, 9, 28, 'c']
      ].map(function (pt) {
        return '<path class="lumi-sc-drift-' + pt[4] + '" d="M0,0 C-5,-4 -7,-11 -2,-13 C0,-14 0,-11 0,-10 C0,-11 0,-14 2,-13 C7,-11 5,-4 0,0 Z" transform="translate(' + pt[0] + ',' + pt[1] + ') rotate(' + pt[3] + ') scale(' + (pt[2] / 9).toFixed(2) + ')" fill="#F472B6" fill-opacity="0.54"/>';
      }).join('');

      /* Hanging Traditional Tet Red-Gold Silk Pendants */
      const drawTetPendant = function (px, py, sc, cls) {
        return (
          '<g class="' + cls + '" transform="translate(' + px + ',' + py + ') scale(' + sc + ')">' +
            '<line x1="0" y1="-24" x2="0" y2="0" stroke="#B45309" stroke-width="1.6"/>' +
            '<polygon points="0,0 16,18 0,36 -16,18" fill="#BE123C" fill-opacity="0.82" stroke="#F59E0B" stroke-width="1.4"/>' +
            '<polygon points="0,6 10,18 0,30 -10,18" fill="none" stroke="#FDE68A" stroke-width="0.9"/>' +
            '<circle cx="0" cy="18" r="3" fill="#FDE68A"/>' +
            '<path d="M0,36 L0,64 M-3,38 L-5,58 M3,38 L5,58" stroke="#BE123C" stroke-width="1.5" stroke-opacity="0.78" stroke-linecap="round"/>' +
          '</g>'
        );
      };

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="1" y2="1">' +
              '<stop offset="0%" stop-color="#FFF5F8"/>' +
              '<stop offset="48%" stop-color="#FCE3EE"/>' +
              '<stop offset="100%" stop-color="#FDF2F8"/>' +
            '</linearGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          '<circle cx="285" cy="210" r="195" fill="#FFFFFF" fill-opacity="0.72"/>' +
          /* Misty Spring Mountains & Distant Temple Silhouette */
          '<path d="M0,662 Q310,548 675,622 Q1055,546 1425,618 L1600,592 L1600,900 L0,900 Z" fill="#F2C8DA" fill-opacity="0.52"/>' +
          '<path d="M0,748 Q420,672 865,728 Q1255,676 1600,722 L1600,900 L0,900 Z" fill="#E8B2C8" fill-opacity="0.38"/>' +
          '<g transform="translate(1065, 582)" fill="#9D4B6A" fill-opacity="0.45">' +
            '<path d="M-38,14 L-38,-8 L-48,-8 Q0,-34 48,-8 L38,-8 L38,14 Z"/>' +
            '<path d="M-26,-20 Q0,-40 26,-20 Z"/>' +
          '</g>' +
          /* Ancient Gnarled Peach Blossom Boughs with Buds & Leaves */
          '<g fill="none" stroke="#6E3044" stroke-linecap="round" stroke-linejoin="round">' +
            '<path d="M1610,58 Q1475,112 1365,152 Q1278,182 1170,110" stroke-width="11" stroke-opacity="0.68"/>' +
            '<path d="M1610,58 Q1475,112 1365,152 Q1278,182 1170,110" stroke="#A1556C" stroke-width="3" stroke-opacity="0.45"/>' +
            '<path d="M1412,136 Q1455,192 1358,246 M1318,168 Q1276,220 1205,186" stroke-width="5.5" stroke-opacity="0.62"/>' +
            '<path d="M-10,858 Q128,782 224,732 Q285,700 356,668" stroke-width="11" stroke-opacity="0.64"/>' +
            '<path d="M142,775 Q138,718 156,684 M205,745 Q242,782 246,818" stroke-width="5" stroke-opacity="0.58"/>' +
          '</g>' +
          /* Delicate Spring Leaves */
          '<g fill="#4D7C5D" fill-opacity="0.36">' +
            '<path d="M1462,126 Q1492,148 1478,170 Q1455,152 1462,126 Z"/>' +
            '<path d="M1292,162 Q1260,140 1272,118 Q1298,136 1292,162 Z"/>' +
            '<path d="M178,762 Q212,772 204,796 Q178,786 178,762 Z"/>' +
          '</g>' +
          drawTetPendant(1262, 198, 0.92, 'lumi-sc-sway-a') +
          drawTetPendant(1418, 178, 0.78, 'lumi-sc-sway-b') +
          flowers +
          petals +
          /* Soaring Spring Swallows */
          '<g fill="#7A2444" fill-opacity="0.52">' +
            '<path d="M512,248 Q532,232 552,246 Q572,226 592,244 Q568,242 552,254 Q534,244 512,248 Z"/>' +
            '<path d="M598,214 Q614,202 630,213 Q646,198 662,211 Q644,210 630,219 Q616,211 598,214 Z"/>' +
          '</g>' +
          drawCornerFiligree('#9D174D', 0.24, 'heritage') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 4 (LIGHT): RUNG TRUC SUONG SOM — THUY MAC YEN TU, CAU DA & DAN HAC
       ---------------------------------------------------------------------- */
    if (sid === 'bamboo-mist') {
      const stalks = [
        [72, 18, -2.5, 0.48], [134, 14, 1.8, 0.36], [198, 11, -1.2, 0.26], [254, 8, 2.2, 0.18],
        [1352, 9, -1.8, 0.19], [1406, 12, 1.5, 0.28], [1468, 15, -2.0, 0.38], [1532, 19, 2.4, 0.50]
      ];
      const bambooSvg = stalks.map(function (st) {
        const x = st[0], w = st[1], tilt = st[2], op = st[3];
        let g = '<g transform="rotate(' + tilt + ' ' + x + ' 900)">';
        g += '<rect x="' + x + '" y="-20" width="' + w + '" height="940" fill="#135D43" fill-opacity="' + op + '"/>';
        g += '<rect x="' + (x + 2) + '" y="-20" width="' + Math.max(2, w * 0.25).toFixed(1) + '" height="940" fill="#A7F3D0" fill-opacity="' + (op * 0.45).toFixed(2) + '"/>';
        for (let ny = 95; ny < 860; ny += 132) {
          g += '<rect x="' + (x - 2.5) + '" y="' + ny + '" width="' + (w + 5) + '" height="4.5" rx="2" fill="#083625" fill-opacity="' + Math.min(0.8, op + 0.16).toFixed(2) + '"/>';
        }
        g += '</g>';
        return g;
      }).join('');

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#E2F4EC"/>' +
              '<stop offset="54%" stop-color="#F2FAF6"/>' +
              '<stop offset="100%" stop-color="#D7EFE3"/>' +
            '</linearGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          '<circle cx="1145" cy="195" r="150" fill="#FFFFFF" fill-opacity="0.78"/>' +
          '<circle cx="1145" cy="195" r="96" fill="#FFFFFF" fill-opacity="0.55"/>' +
          /* 3-Layer Ink-Wash Karst Peaks */
          '<path d="M0,565 Q215,385 450,498 Q715,356 1015,485 Q1285,372 1600,468 L1600,900 L0,900 Z" fill="#8DC8B0" fill-opacity="0.34"/>' +
          '<path d="M0,650 Q315,508 655,595 Q995,488 1345,584 L1600,540 L1600,900 L0,900 Z" fill="#5EA88C" fill-opacity="0.30"/>' +
          '<path d="M0,745 Q420,660 855,722 Q1245,656 1600,712 L1600,900 L0,900 Z" fill="#3B876A" fill-opacity="0.26"/>' +
          /* Zen Pavilion & Curved Stone Arch Bridge in Morning Mist */
          '<g transform="translate(535, 678)" fill="#1D5C45" fill-opacity="0.52">' +
            '<path d="M-46,0 L-46,-26 L-58,-26 Q0,-56 58,-26 L46,-26 L46,0 Z"/>' +
            '<path d="M-32,-42 Q0,-64 32,-42 Z"/>' +
            '<path d="M96,18 Q172,-32 248,18 L232,18 Q172,-14 112,18 Z"/>' +
          '</g>' +
          '<g class="lumi-sc-float-x" opacity="0.70">' +
            '<ellipse cx="485" cy="645" rx="430" ry="44" fill="#FFFFFF"/>' +
            '<ellipse cx="1115" cy="588" rx="395" ry="40" fill="#FFFFFF"/>' +
          '</g>' +
          /* Flying White Cranes across Ink-Wash Peaks */
          '<g stroke="#0F5137" stroke-width="1.8" fill="none" stroke-linecap="round" opacity="0.55">' +
            '<path d="M775,275 Q792,258 808,274 Q824,258 842,275"/>' +
            '<path d="M845,244 Q858,232 872,243 Q885,232 898,244"/>' +
            '<path d="M815,308 Q826,298 836,307 Q846,298 858,308"/>' +
          '</g>' +
          bambooSvg +
          '<g class="lumi-sc-sway-a">' +
            drawBambooLeafSpray(90, 155, 1, 1.12, '#135D43', 0.42) +
            drawBambooLeafSpray(148, 285, 1, 0.96, '#135D43', 0.34) +
            drawBambooLeafSpray(88, 465, 1, 1.05, '#0D5037', 0.36) +
            drawBambooLeafSpray(1470, 175, -1, 1.12, '#135D43', 0.42) +
            drawBambooLeafSpray(1412, 315, -1, 0.95, '#135D43', 0.34) +
            drawBambooLeafSpray(1525, 485, -1, 1.05, '#0D5037', 0.36) +
          '</g>' +
          drawWaveFiligree(772, 4, '#0D5037', 0.14) +
          drawCornerFiligree('#0D5037', 0.24, 'heritage') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 5 (LIGHT): BIEN XANH HA LONG — HON TRONG MAI, THUYEN BUOM & SONG THUY BA
       ---------------------------------------------------------------------- */
    if (sid === 'halong-breeze') {
      /* Detailed Traditional Vietnamese Ribbed Bat-Wing Junk Boat */
      const drawJunkBoat = function (bx, by, sc, flip) {
        const sx = flip ? -sc : sc;
        return (
          '<g transform="translate(' + bx + ',' + by + ') scale(' + sx + ',' + sc + ')">' +
            '<path d="M-56,0 L56,0 L42,16 L-44,16 Z" fill="#0B4A6F" fill-opacity="0.78"/>' +
            '<line x1="-2" y1="0" x2="-2" y2="-88" stroke="#0B4A6F" stroke-width="2.4"/>' +
            '<path d="M-2,-84 Q42,-66 48,-8 L-2,-6 Z" fill="#FFF7ED" stroke="#9A3412" stroke-width="1.2" stroke-opacity="0.65"/>' +
            '<path d="M-2,-68 L36,-54 M-2,-52 L42,-40 M-2,-36 L45,-26 M-2,-20 L46,-14" stroke="#9A3412" stroke-width="1" stroke-opacity="0.5"/>' +
            '<path d="M-6,-62 Q-34,-44 -38,-8 L-6,-6 Z" fill="#FEF3C7" stroke="#9A3412" stroke-width="1" stroke-opacity="0.55"/>' +
            '<path d="M-6,-44 L-32,-34 M-6,-26 L-36,-20" stroke="#9A3412" stroke-width="0.9" stroke-opacity="0.45"/>' +
            '<ellipse cx="0" cy="22" rx="46" ry="4" fill="#0369A1" fill-opacity="0.22"/>' +
          '</g>'
        );
      };

      return (
        '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
          '<defs>' +
            '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#DDF2FE"/>' +
              '<stop offset="54%" stop-color="#F0F9FF"/>' +
              '<stop offset="100%" stop-color="#B9E5FD"/>' +
            '</linearGradient>' +
            '<linearGradient id="' + p + 'sea" x1="0" y1="0" x2="0" y2="1">' +
              '<stop offset="0%" stop-color="#7DD3FC" stop-opacity="0.52"/>' +
              '<stop offset="55%" stop-color="#38BDF8" stop-opacity="0.34"/>' +
              '<stop offset="100%" stop-color="#0284C7" stop-opacity="0.28"/>' +
            '</linearGradient>' +
          '</defs>' +
          '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
          '<circle cx="1290" cy="175" r="158" fill="#FFFFFF" fill-opacity="0.78"/>' +
          '<g class="lumi-sc-float-x">' +
            drawCloudScroll(285, 168, 1.05, '#FFFFFF', '#0284C7', 0.78) +
            drawCloudScroll(1040, 140, 0.92, '#FFFFFF', '#0284C7', 0.72) +
          '</g>' +
          /* Distant Limestone Karsts */
          '<path d="M90,610 Q155,418 228,434 Q278,446 318,520 Q355,488 395,610 Z" fill="#2A6E94" fill-opacity="0.34"/>' +
          '<path d="M412,610 Q468,476 534,494 Q582,508 622,610 Z" fill="#1F5B7D" fill-opacity="0.28"/>' +
          '<path d="M1322,610 Q1398,448 1482,468 Q1548,484 1600,610 Z" fill="#1B5273" fill-opacity="0.32"/>' +
          /* Iconic Fighting Cocks Islet (Hon Trong Mai) */
          '<g fill="#1D5C80" fill-opacity="0.48">' +
            '<path d="M1078,610 L1098,554 Q1068,510 1094,462 Q1128,446 1152,478 Q1166,512 1142,554 L1158,610 Z"/>' +
            '<path d="M1178,610 L1192,558 Q1172,516 1196,474 Q1228,464 1244,496 Q1254,528 1230,558 L1246,610 Z"/>' +
          '</g>' +
          /* Ha Long Bay Sea, Ribbed Bat-Wing Junk Boats & Traditional Wave Filigree */
          '<rect x="0" y="608" width="1600" height="292" fill="url(#' + p + 'sea)"/>' +
          '<g class="lumi-sc-float-x">' +
            drawJunkBoat(778, 628, 1.05, false) +
            drawJunkBoat(362, 658, 0.72, true) +
          '</g>' +
          drawWaveFiligree(696, 6, '#0369A1', 0.22) +
          '<g stroke="#0B4A6F" stroke-width="1.8" fill="none" stroke-linecap="round" opacity="0.48">' +
            '<path d="M620,275 Q632,262 644,275 Q656,262 668,275"/>' +
            '<path d="M688,248 Q698,238 708,248 Q718,238 728,248"/>' +
          '</g>' +
          drawCornerFiligree('#0B4A6F', 0.24, 'heritage') +
        '</svg>'
      );
    }

    /* ----------------------------------------------------------------------
       SCENE 1 (LIGHT DEFAULT): SANH BACH KHOA SANG — DONG SON & KIEN TRUC HA NOI
       ---------------------------------------------------------------------- */
    let dongSonRays = '';
    for (let d = 0; d < 16; d++) {
      const a = (d * 22.5) * Math.PI / 180;
      const aL = ((d * 22.5) - 6.5) * Math.PI / 180;
      const aR = ((d * 22.5) + 6.5) * Math.PI / 180;
      dongSonRays += '<polygon points="' +
        (1275 + Math.cos(a) * 165).toFixed(1) + ',' + (192 + Math.sin(a) * 165).toFixed(1) + ' ' +
        (1275 + Math.cos(aL) * 76).toFixed(1) + ',' + (192 + Math.sin(aL) * 76).toFixed(1) + ' ' +
        (1275 + Math.cos(aR) * 76).toFixed(1) + ',' + (192 + Math.sin(aR) * 76).toFixed(1) + '" fill="#1D3B64" fill-opacity="0.14"/>';
    }
    return (
      '<svg class="lumi-scene-svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">' +
        '<defs>' +
          '<linearGradient id="' + p + 'sky" x1="0" y1="0" x2="1" y2="1">' +
            '<stop offset="0%" stop-color="#F8FAFC"/>' +
            '<stop offset="52%" stop-color="#EDF3FA"/>' +
            '<stop offset="100%" stop-color="#DDE8F6"/>' +
          '</linearGradient>' +
          '<radialGradient id="' + p + 'glow" cx="50%" cy="50%" r="50%">' +
            '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.98"/>' +
            '<stop offset="58%" stop-color="#93C5FD" stop-opacity="0.32"/>' +
            '<stop offset="100%" stop-color="#F1F5F9" stop-opacity="0"/>' +
          '</radialGradient>' +
        '</defs>' +
        '<rect width="1600" height="900" fill="url(#' + p + 'sky)"/>' +
        '<circle cx="1275" cy="192" r="300" fill="url(#' + p + 'glow)"/>' +
        /* Subtle Dong Son Sunrise Emblem + Architectural Compass Rings */
        '<g fill="none" stroke="#1D3B64" stroke-opacity="0.22">' +
          '<circle cx="1275" cy="192" r="196" stroke-width="1.2"/>' +
          '<circle cx="1275" cy="192" r="168" stroke-width="1" stroke-dasharray="4 6"/>' +
          '<circle cx="1275" cy="192" r="76" stroke-width="1.3"/>' +
        '</g>' +
        dongSonRays +
        '<g class="lumi-sc-float-x">' +
          drawCloudScroll(310, 178, 1.0, '#FFFFFF', '#64748B', 0.80) +
          drawCloudScroll(980, 212, 0.86, '#FFFFFF', '#64748B', 0.70) +
        '</g>' +
        '<path d="M0,655 Q375,552 780,618 Q1195,546 1600,612 L1600,900 L0,900 Z" fill="#CBD5E1" fill-opacity="0.44"/>' +
        /* Contemporary Hanoi Tech Campus + Khue Van Cac Architectural Silhouette */
        '<g fill="#64748B" fill-opacity="0.30" stroke="#1D3B64" stroke-width="1" stroke-opacity="0.34">' +
          '<rect x="92" y="595" width="76" height="145"/><rect x="178" y="555" width="94" height="185"/>' +
          '<path d="M295,740 L295,620 Q365,570 435,620 L435,740 Z"/>' +
          '<path d="M1230,740 L1230,665 L1212,665 Q1260,640 1308,665 L1290,665 L1290,740 Z"/>' +
          '<path d="M1222,642 Q1260,616 1298,642 Z"/>' +
          '<rect x="1340" y="582" width="110" height="158"/>' +
        '</g>' +
        '<g stroke="#FFFFFF" stroke-width="1.2" stroke-opacity="0.55">' +
          '<line x1="194" y1="576" x2="256" y2="576"/><line x1="194" y1="596" x2="256" y2="596"/><line x1="194" y1="616" x2="256" y2="616"/>' +
          '<line x1="1358" y1="604" x2="1432" y2="604"/><line x1="1358" y1="624" x2="1432" y2="624"/><line x1="1358" y1="644" x2="1432" y2="644"/>' +
          '<circle cx="1260" cy="686" r="10" fill="#FFFFFF" fill-opacity="0.55"/>' +
        '</g>' +
        '<path d="M0,742 Q420,678 860,726 Q1260,670 1600,720 L1600,900 L0,900 Z" fill="#94A3B8" fill-opacity="0.24"/>' +
        drawCornerFiligree('#1D3B64', 0.22, 'tech') +
      '</svg>'
    );
  }

  function createSceneManager(ctx) {
    const opts = ctx || {};
    const apiJson = opts.apiJson;
    const showToast = opts.showToast || function () {};
    const onThemeApplied = opts.onThemeApplied || function () {};
    const onServerSynced = opts.onServerSynced || function () {};
    const setActiveWorkspaceView = opts.setActiveWorkspaceView || function () {};
    const isKiosk = Boolean(opts.isKiosk);
    const adminHeaders = opts.adminHeaders || function () { return { 'Content-Type': 'application/json' }; };

    let config = loadInitialConfig();
    let activeFilter = 'all';
    let lastRenderedBackdropId = '';
    let scheduleTimer = null;
    let fullscreenPreviewId = null;
    let galaxyBgRenderer = null;
    let galaxyFsRenderer = null;

    function stopGalaxyBg() {
      if (galaxyBgRenderer) {
        try { galaxyBgRenderer.destroy(); } catch (_e) {}
        galaxyBgRenderer = null;
      }
    }

    function stopGalaxyFs() {
      if (galaxyFsRenderer) {
        try { galaxyFsRenderer.destroy(); } catch (_e) {}
        galaxyFsRenderer = null;
      }
    }

    function loadInitialConfig() {
      const qs = new URLSearchParams(typeof window !== 'undefined' ? window.location.search : '');
      let saved = {};
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) saved = JSON.parse(raw);
      } catch (_e) {}

      if (!saved || !saved.scene_id) {
        const legacyTheme = qs.get('theme') || 'light';
        saved = Object.assign({}, DEFAULT_CONFIG, {
          scene_id: legacyTheme === 'dark' ? 'obsidian-core' : 'daylight-slate',
          contrast: qs.get('contrast') || localStorage.getItem('lumi_contrast') || 'standard'
        });
      }
      const qScene = qs.get('scene');
      if (qScene && SCENE_BY_ID[qScene.toLowerCase()]) {
        saved.scene_id = qScene.toLowerCase();
        saved.auto_schedule = false;
      } else if (qs.get('theme') === 'light' && getScene(saved.scene_id).mode !== 'light') {
        saved.scene_id = saved.day_scene_id || 'daylight-slate';
        saved.auto_schedule = false;
      } else if (qs.get('theme') === 'dark' && getScene(saved.scene_id).mode !== 'dark') {
        saved.scene_id = saved.night_scene_id || 'obsidian-core';
        saved.auto_schedule = false;
      }
      if (qs.get('contrast') === 'sunlight') {
        saved.contrast = 'sunlight';
      }
      return sanitizeConfig(saved);
    }

    function persistLocal(cfg) {
      if (isKiosk) return;
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(cfg));
        const eff = getScene(resolveEffectiveSceneId(cfg));
        localStorage.setItem('lumi_theme', eff.mode);
        localStorage.setItem('lumi_contrast', cfg.contrast);
      } catch (_e) {}
    }

    function applyToDom(cfg) {
      const effId = resolveEffectiveSceneId(cfg);
      const sc = getScene(effId);
      const htmlEl = document.documentElement;
      htmlEl.setAttribute('data-theme', sc.mode);
      htmlEl.setAttribute('data-scene', sc.id);
      htmlEl.setAttribute('data-scene-intensity', cfg.contrast === 'sunlight' ? 'off' : cfg.intensity);
      htmlEl.setAttribute('data-surface-style', cfg.contrast === 'sunlight' ? 'solid' : cfg.surface_style);
      htmlEl.setAttribute('data-scene-motion', cfg.motion ? 'on' : 'off');
      htmlEl.setAttribute('data-contrast', cfg.contrast);
      htmlEl.setAttribute('data-galaxy-palette', cfg.galaxy_palette || 'classic');

      const metaTheme = document.querySelector('meta[name="theme-color"]');
      if (metaTheme) metaTheme.setAttribute('content', sc.themeColor);

      const backdrop = document.getElementById('lumiSceneBackdrop');
      const useWebglGalaxy = Boolean(
        backdrop &&
        sc.id === 'milky-galaxy' &&
        cfg.contrast !== 'sunlight' &&
        cfg.intensity !== 'off' &&
        root.LumiGalaxyWebGL &&
        typeof root.LumiGalaxyWebGL.createGalaxyRenderer === 'function'
      );

      if (useWebglGalaxy) {
        const gOpts = {
          theme: cfg.galaxy_palette,
          speed: cfg.galaxy_speed,
          starBrightness: cfg.galaxy_brightness,
          paused: !cfg.motion,
          interactiveMeteors: false
        };
        if (galaxyBgRenderer && lastRenderedBackdropId === 'milky-galaxy-webgl') {
          galaxyBgRenderer.update(gOpts);
        } else {
          stopGalaxyBg();
          galaxyBgRenderer = root.LumiGalaxyWebGL.createGalaxyRenderer(backdrop, gOpts);
          lastRenderedBackdropId = 'milky-galaxy-webgl';
        }
      } else {
        stopGalaxyBg();
        if (backdrop && lastRenderedBackdropId !== sc.id) {
          backdrop.innerHTML = renderSceneSvg(sc.id, 'bg_');
          lastRenderedBackdropId = sc.id;
        }
      }

      if (galaxyFsRenderer && fullscreenPreviewId === 'milky-galaxy') {
        galaxyFsRenderer.update({
          theme: cfg.galaxy_palette,
          speed: cfg.galaxy_speed,
          starBrightness: cfg.galaxy_brightness,
          paused: !cfg.motion
        });
      }

      const quickLabel = document.getElementById('sceneQuickLabel');
      if (quickLabel) quickLabel.textContent = sc.shortName;
      const quickSwatch = document.getElementById('sceneQuickSwatch');
      if (quickSwatch) {
        if (sc.id === 'milky-galaxy' && root.LumiGalaxyWebGL && typeof root.LumiGalaxyWebGL.getPalette === 'function') {
          const gp = root.LumiGalaxyWebGL.getPalette(cfg.galaxy_palette);
          quickSwatch.style.background = 'linear-gradient(135deg, ' + gp.swatches[0] + ' 0%, ' + gp.swatches[1] + ' 100%)';
        } else {
          quickSwatch.style.background = 'linear-gradient(135deg, ' + sc.swatches[1] + ' 0%, ' + sc.swatches[2] + ' 100%)';
        }
      }
      const sbBadge = document.getElementById('sidebarSceneBadge');
      if (sbBadge) sbBadge.textContent = sc.mode === 'dark' ? 'Tối' : 'Sáng';

      onThemeApplied({
        theme: sc.mode,
        contrast: cfg.contrast,
        scene: sc,
        config: Object.assign({}, cfg)
      });
    }

    function setConfig(patch, options) {
      const o = options || {};
      const next = sanitizeConfig(Object.assign({}, config, patch || {}));
      if (patch && patch.scene_id && SCENE_BY_ID[patch.scene_id]) {
        const chosen = SCENE_BY_ID[patch.scene_id];
        if (chosen.mode === 'light' && !patch.day_scene_id) next.day_scene_id = chosen.id;
        if (chosen.mode === 'dark' && !patch.night_scene_id) next.night_scene_id = chosen.id;
      }
      config = next;
      persistLocal(config);
      applyToDom(config);
      renderStudio();
      renderQuickPopover();
      if (o.saveServer && apiJson) {
        saveToServer(false, o.silent);
      }
      return config;
    }

    function selectScene(sceneId, options) {
      const sc = getScene(sceneId);
      const o = options || {};
      const patch = {
        scene_id: sc.id,
        auto_schedule: o.keepSchedule ? config.auto_schedule : false,
        contrast: 'standard'
      };
      setConfig(patch, { saveServer: o.saveServer !== false, silent: true });
      if (!o.silent) {
        showToast('Đã đổi phong cảnh 2D & 3D Gazebo: ' + sc.name + ' (' + (sc.mode === 'dark' ? 'Nền Tối' : 'Nền Sáng') + ').');
      }
    }

    function toggleLightDark(targetMode, targetContrast) {
      const eff = getScene(resolveEffectiveSceneId(config));
      const nextMode = (targetMode === 'light' || targetMode === 'dark')
        ? targetMode
        : (eff.mode === 'dark' ? 'light' : 'dark');
      const nextSceneId = nextMode === 'light' ? config.day_scene_id : config.night_scene_id;
      const nextContrast = targetContrast || 'standard';
      setConfig({
        scene_id: nextSceneId,
        contrast: nextContrast,
        auto_schedule: false
      }, { saveServer: !isKiosk, silent: true });
    }

    async function saveToServer(resetDefaults, silent) {
      if (!apiJson) return false;
      try {
        const res = await apiJson('/api/config/scene', {
          method: 'POST',
          headers: adminHeaders(),
          body: JSON.stringify(resetDefaults ? { reset_defaults: true } : { scene: Object.assign({}, config, { user_saved: true }) })
        });
        if (res.ok && res.data && res.data.scene) {
          if (resetDefaults) {
            config = Object.assign({}, DEFAULT_CONFIG);
            persistLocal(config);
            applyToDom(config);
            renderStudio();
            renderQuickPopover();
          }
          if (res.data.sim3d_sync) {
            try { onServerSynced(res.data.sim3d_sync); } catch (_e) {}
          }
          if (!silent) {
            const syncMsg = res.data.sim3d_sync && res.data.sim3d_sync.world_name
              ? (' · Đồng bộ cảnh 3D: ' + res.data.sim3d_sync.world_name)
              : '';
            showToast(resetDefaults
              ? ('Đã khôi phục phong cảnh mặc định' + syncMsg + '.')
              : ('Đã lưu cấu hình phong cảnh' + syncMsg + '.'));
          }
          return true;
        }
      } catch (_e) {}
      if (!silent) showToast('Đã lưu phong cảnh trên trình duyệt này.');
      return false;
    }

    async function loadFromServer() {
      if (!apiJson) return;
      try {
        const res = await apiJson('/api/config/scene');
        if (!res.ok || !res.data || !res.data.scene || !res.data.scene.user_saved) return;
        const srv = sanitizeConfig(res.data.scene);
        const qs = new URLSearchParams(window.location.search);
        const hasUrlOverride = Boolean(qs.get('scene') || qs.get('theme') || qs.get('contrast'));
        if (hasUrlOverride) return;
        if (isKiosk) {
          if (srv.sync_kiosk) {
            config = srv;
            applyToDom(config);
          }
          return;
        }
        if (!localStorage.getItem(STORAGE_KEY)) {
          config = srv;
          persistLocal(config);
          applyToDom(config);
          renderStudio();
          renderQuickPopover();
        }
      } catch (_e) {}
    }

    /* Fullscreen 100% Art Gallery Preview Mode */
    function openFullscreenPreview(sceneId) {
      const ov = document.getElementById('sceneFullscreenOverlay');
      if (!ov) return;
      const sc = getScene(sceneId || resolveEffectiveSceneId(config));
      fullscreenPreviewId = sc.id;
      const idx = SCENES.findIndex(function (x) { return x.id === sc.id; });
      const artEl = document.getElementById('sceneFsArtwork');
      const titleEl = document.getElementById('sceneFsTitle');
      const subEl = document.getElementById('sceneFsSubtitle');
      const idxEl = document.getElementById('sceneFsIndex');
      ov.hidden = false;
      stopGalaxyFs();
      if (artEl) {
        if (sc.id === 'milky-galaxy' && root.LumiGalaxyWebGL && typeof root.LumiGalaxyWebGL.createGalaxyRenderer === 'function') {
          galaxyFsRenderer = root.LumiGalaxyWebGL.createGalaxyRenderer(artEl, {
            theme: config.galaxy_palette,
            speed: config.galaxy_speed,
            starBrightness: config.galaxy_brightness,
            paused: !config.motion,
            interactiveMeteors: true
          });
        } else {
          artEl.innerHTML = renderSceneSvg(sc.id, 'fs_');
        }
      }
      if (titleEl) titleEl.textContent = sc.name + ' (' + (sc.mode === 'dark' ? 'Nền Tối' : 'Nền Sáng') + ')';
      if (subEl) subEl.textContent = sc.tagline + ' — ' + sc.description;
      if (idxEl) idxEl.textContent = (idx + 1) + ' / ' + SCENES.length;
    }

    function closeFullscreenPreview() {
      stopGalaxyFs();
      const ov = document.getElementById('sceneFullscreenOverlay');
      if (ov) ov.hidden = true;
      fullscreenPreviewId = null;
    }

    function stepFullscreenPreview(delta) {
      if (!fullscreenPreviewId) return;
      const curIdx = SCENES.findIndex(function (x) { return x.id === fullscreenPreviewId; });
      const nextIdx = (curIdx + delta + SCENES.length) % SCENES.length;
      openFullscreenPreview(SCENES[nextIdx].id);
    }

    function renderQuickPopover() {
      const listEl = document.getElementById('sceneQuickList');
      if (!listEl) return;
      const effId = resolveEffectiveSceneId(config);
      const lightList = getScenesByMode('light');
      const darkList = getScenesByMode('dark');

      const buildGroup = function (title, items) {
        return (
          '<div class="lumi-popover-eyebrow">' + escHtml(title) + '</div>' +
          items.map(function (sc) {
            const active = sc.id === effId;
            return (
              '<button type="button" class="lumi-popover-item lumi-scene-pop-item' + (active ? ' is-active' : '') + '" data-quick-scene="' + sc.id + '">' +
                '<span class="lumi-scene-pop-dot" style="background:linear-gradient(135deg,' + sc.swatches[0] + ' 0%,' + sc.swatches[1] + ' 55%,' + sc.swatches[2] + ' 100%);"></span>' +
                '<span class="lumi-scene-pop-name">' + escHtml(sc.name) + '</span>' +
                (active ? '<span class="lumi-scene-pop-tag">Đang dùng</span>' : '') +
              '</button>'
            );
          }).join('')
        );
      };

      listEl.innerHTML =
        buildGroup('5 Phong cảnh Sáng', lightList) +
        buildGroup('5 Phong cảnh Tối', darkList);

      listEl.querySelectorAll('[data-quick-scene]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          selectScene(btn.getAttribute('data-quick-scene'), { saveServer: true });
          const pop = document.getElementById('sceneQuickPopover');
          if (pop) pop.hidden = true;
          const trig = document.getElementById('sceneQuickBtn');
          if (trig) trig.setAttribute('aria-expanded', 'false');
        });
      });
    }

    function renderStudio() {
      const stage = document.getElementById('scenesStage');
      if (!stage) return;
      const effId = resolveEffectiveSceneId(config);
      const effScene = getScene(effId);

      const activeBadge = document.getElementById('sceneActiveBadge');
      if (activeBadge) {
        activeBadge.textContent = (effScene.mode === 'dark' ? 'Nền tối · ' : 'Nền sáng · ') + effScene.shortName;
      }
      const modePill = document.getElementById('sceneSchedulePill');
      if (modePill) {
        modePill.textContent = config.auto_schedule
          ? ('Tự động ' + config.day_start_hour + 'h–' + config.night_start_hour + 'h')
          : 'Chọn thủ công';
        modePill.setAttribute('data-live', config.auto_schedule ? 'true' : 'false');
      }

      stage.querySelectorAll('[data-scene-filter]').forEach(function (btn) {
        const f = btn.getAttribute('data-scene-filter');
        const on = f === activeFilter;
        btn.classList.toggle('is-active', on);
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      });

      const gridEl = document.getElementById('sceneGalleryGrid');
      if (gridEl) {
        const list = activeFilter === 'all' ? SCENES : getScenesByMode(activeFilter);
        gridEl.innerHTML = list.map(function (sc, idx) {
          const isCurrent = sc.id === effId;
          const isDayDef = sc.id === config.day_scene_id;
          const isNightDef = sc.id === config.night_scene_id;
          const roleNote = isDayDef && config.auto_schedule
            ? 'Mặc định Ban ngày'
            : (isNightDef && config.auto_schedule ? 'Mặc định Ban đêm' : '');
          return (
            '<article class="lumi-scene-card' + (isCurrent ? ' is-active' : '') + '" data-scene-card="' + sc.id + '">' +
              '<figure class="lumi-scene-preview">' +
                renderSceneSvg(sc.id, 'pv_' + idx + '_') +
                '<figcaption class="lumi-scene-preview-overlay">' +
                  '<span class="lumi-scene-mode-chip" data-mode="' + sc.mode + '">' + (sc.mode === 'dark' ? 'Tối' : 'Sáng') + '</span>' +
                  '<span class="lumi-scene-cat-chip">' + escHtml(sc.category) + '</span>' +
                '</figcaption>' +
              '</figure>' +
              '<div class="lumi-scene-card-body">' +
                '<div class="lumi-scene-card-head">' +
                  '<h3 class="lumi-scene-card-title">' + escHtml(sc.name) + '</h3>' +
                  '<span class="lumi-scene-aaa-tag">' + escHtml(sc.contrastBadge) + '</span>' +
                '</div>' +
                '<div class="lumi-scene-card-tagline">' + escHtml(sc.tagline) + '</div>' +
                '<p class="lumi-scene-card-desc">' + escHtml(sc.description) + '</p>' +
                '<div class="lumi-scene-card-foot">' +
                  '<div class="lumi-scene-swatches" aria-label="Bảng màu chủ đạo">' +
                    sc.swatches.map(function (hex) {
                      return '<span class="lumi-scene-swatch" style="background:' + hex + ';" title="' + hex + '"></span>';
                    }).join('') +
                    (roleNote ? '<span class="lumi-scene-role-note">' + escHtml(roleNote) + '</span>' : '') +
                  '</div>' +
                  '<div class="lumi-scene-card-btns">' +
                    '<button type="button" class="lumi-btn lumi-btn-sm lumi-btn-ghost" data-preview-scene="' + sc.id + '">Xem lớn</button>' +
                    '<button type="button" class="lumi-btn lumi-btn-sm' + (isCurrent ? ' is-selected' : '') + '" data-apply-scene="' + sc.id + '"' + (isCurrent ? ' disabled aria-current="true"' : '') + '>' +
                      (isCurrent ? 'Đang sử dụng' : 'Áp dụng') +
                    '</button>' +
                  '</div>' +
                '</div>' +
              '</div>' +
            '</article>'
          );
        }).join('');

        gridEl.querySelectorAll('[data-preview-scene]').forEach(function (btn) {
          btn.addEventListener('click', function (e) {
            e.stopPropagation();
            openFullscreenPreview(btn.getAttribute('data-preview-scene'));
          });
        });
        gridEl.querySelectorAll('[data-apply-scene]').forEach(function (btn) {
          btn.addEventListener('click', function (e) {
            e.stopPropagation();
            selectScene(btn.getAttribute('data-apply-scene'), { saveServer: true });
          });
        });
        gridEl.querySelectorAll('[data-scene-card]').forEach(function (card) {
          card.addEventListener('click', function () {
            selectScene(card.getAttribute('data-scene-card'), { saveServer: true });
          });
        });
      }

      stage.querySelectorAll('[data-scene-intensity-opt]').forEach(function (btn) {
        const active = btn.getAttribute('data-scene-intensity-opt') === config.intensity;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      stage.querySelectorAll('[data-surface-style-opt]').forEach(function (btn) {
        const active = btn.getAttribute('data-surface-style-opt') === config.surface_style;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });

      const motionChk = document.getElementById('sceneMotionChk');
      if (motionChk) motionChk.checked = Boolean(config.motion);
      const autoChk = document.getElementById('sceneAutoScheduleChk');
      if (autoChk) autoChk.checked = Boolean(config.auto_schedule);
      const syncKioskChk = document.getElementById('sceneSyncKioskChk');
      if (syncKioskChk) syncKioskChk.checked = Boolean(config.sync_kiosk);
      const sunChk = document.getElementById('sceneSunlightChk');
      if (sunChk) sunChk.checked = config.contrast === 'sunlight';

      const daySel = document.getElementById('sceneDaySelect');
      if (daySel) {
        if (!daySel.options.length) {
          daySel.innerHTML = getScenesByMode('light').map(function (sc) {
            return '<option value="' + sc.id + '">' + escHtml(sc.name) + ' — ' + escHtml(sc.category) + '</option>';
          }).join('');
        }
        daySel.value = config.day_scene_id;
      }
      const nightSel = document.getElementById('sceneNightSelect');
      if (nightSel) {
        if (!nightSel.options.length) {
          nightSel.innerHTML = getScenesByMode('dark').map(function (sc) {
            return '<option value="' + sc.id + '">' + escHtml(sc.name) + ' — ' + escHtml(sc.category) + '</option>';
          }).join('');
        }
        nightSel.value = config.night_scene_id;
      }
      const dayHr = document.getElementById('sceneDayHourInput');
      if (dayHr) dayHr.value = String(config.day_start_hour);
      const nightHr = document.getElementById('sceneNightHourInput');
      if (nightHr) nightHr.value = String(config.night_start_hour);

      const schedFields = document.getElementById('sceneScheduleFields');
      if (schedFields) schedFields.classList.toggle('is-dimmed', !config.auto_schedule);

      // Sync WebGL Milky Way Studio controls
      stage.querySelectorAll('[data-galaxy-palette]').forEach(function (btn) {
        const on = btn.getAttribute('data-galaxy-palette') === config.galaxy_palette;
        btn.classList.toggle('is-active', on);
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      const gSpeedInp = document.getElementById('sceneGalaxySpeedInput');
      const gSpeedVal = document.getElementById('sceneGalaxySpeedVal');
      if (gSpeedInp) gSpeedInp.value = String(config.galaxy_speed);
      if (gSpeedVal) gSpeedVal.textContent = Number(config.galaxy_speed || 1.0).toFixed(1) + 'x';
      const gBrightInp = document.getElementById('sceneGalaxyBrightInput');
      const gBrightVal = document.getElementById('sceneGalaxyBrightVal');
      if (gBrightInp) gBrightInp.value = String(config.galaxy_brightness);
      if (gBrightVal) gBrightVal.textContent = Math.round(Number(config.galaxy_brightness || 1.0) * 100) + '%';
    }

    function wireStudioEvents() {
      const stage = document.getElementById('scenesStage');
      if (stage) {
        stage.querySelectorAll('[data-scene-filter]').forEach(function (btn) {
          btn.addEventListener('click', function () {
            activeFilter = btn.getAttribute('data-scene-filter') || 'all';
            renderStudio();
          });
        });
        stage.querySelectorAll('[data-scene-intensity-opt]').forEach(function (btn) {
          btn.addEventListener('click', function () {
            setConfig({ intensity: btn.getAttribute('data-scene-intensity-opt') }, { saveServer: true, silent: true });
          });
        });
        stage.querySelectorAll('[data-surface-style-opt]').forEach(function (btn) {
          btn.addEventListener('click', function () {
            setConfig({ surface_style: btn.getAttribute('data-surface-style-opt') }, { saveServer: true, silent: true });
          });
        });
        stage.querySelectorAll('[data-galaxy-palette]').forEach(function (btn) {
          btn.addEventListener('click', function () {
            const pal = btn.getAttribute('data-galaxy-palette') || 'classic';
            setConfig({
              scene_id: 'milky-galaxy',
              auto_schedule: false,
              contrast: 'standard',
              galaxy_palette: pal
            }, { saveServer: true, silent: true });
            const palObj = root.LumiGalaxyWebGL && root.LumiGalaxyWebGL.getPalette ? root.LumiGalaxyWebGL.getPalette(pal) : null;
            showToast('Đã áp dụng Dải Ngân Hà WebGL · ' + (palObj ? palObj.name : pal) + '.');
          });
        });
      }

      const gSpeedInp = document.getElementById('sceneGalaxySpeedInput');
      if (gSpeedInp) {
        gSpeedInp.addEventListener('input', function () {
          setConfig({ galaxy_speed: Number(gSpeedInp.value) }, { saveServer: false, silent: true });
        });
        gSpeedInp.addEventListener('change', function () {
          setConfig({ galaxy_speed: Number(gSpeedInp.value) }, { saveServer: true, silent: true });
        });
      }
      const gBrightInp = document.getElementById('sceneGalaxyBrightInput');
      if (gBrightInp) {
        gBrightInp.addEventListener('input', function () {
          setConfig({ galaxy_brightness: Number(gBrightInp.value) }, { saveServer: false, silent: true });
        });
        gBrightInp.addEventListener('change', function () {
          setConfig({ galaxy_brightness: Number(gBrightInp.value) }, { saveServer: true, silent: true });
        });
      }

      const bindChange = function (id, fn) {
        const el = document.getElementById(id);
        if (el) el.addEventListener('change', function () { fn(el); });
      };
      bindChange('sceneMotionChk', function (el) {
        setConfig({ motion: Boolean(el.checked) }, { saveServer: true, silent: true });
      });
      bindChange('sceneAutoScheduleChk', function (el) {
        const on = Boolean(el.checked);
        setConfig({ auto_schedule: on }, { saveServer: true, silent: true });
        showToast(on
          ? ('Đã bật tự động đổi phong cảnh (' + config.day_start_hour + 'h Sáng / ' + config.night_start_hour + 'h Tối).')
          : 'Đã tắt lịch tự động — dùng phong cảnh chọn thủ công.');
      });
      bindChange('sceneSyncKioskChk', function (el) {
        setConfig({ sync_kiosk: Boolean(el.checked) }, { saveServer: true, silent: true });
      });
      bindChange('sceneSunlightChk', function (el) {
        const nextC = el.checked ? 'sunlight' : 'standard';
        const patch = { contrast: nextC };
        if (nextC === 'sunlight') patch.scene_id = config.day_scene_id || 'daylight-slate';
        setConfig(patch, { saveServer: true, silent: true });
        showToast(nextC === 'sunlight' ? 'Đã bật chế độ tương phản cao chống chói.' : 'Đã khôi phục phong cảnh tiêu chuẩn.');
      });
      bindChange('sceneDaySelect', function (el) {
        const nextDay = el.value;
        const patch = { day_scene_id: nextDay };
        if (!config.auto_schedule) patch.scene_id = nextDay;
        setConfig(patch, { saveServer: true, silent: true });
      });
      bindChange('sceneNightSelect', function (el) {
        const nextNight = el.value;
        const patch = { night_scene_id: nextNight };
        if (!config.auto_schedule) patch.scene_id = nextNight;
        setConfig(patch, { saveServer: true, silent: true });
      });
      bindChange('sceneDayHourInput', function (el) {
        setConfig({ day_start_hour: Number(el.value) }, { saveServer: true, silent: true });
      });
      bindChange('sceneNightHourInput', function (el) {
        setConfig({ night_start_hour: Number(el.value) }, { saveServer: true, silent: true });
      });

      const bindClick = function (id, fn) {
        const el = document.getElementById(id);
        if (el) el.addEventListener('click', fn);
      };
      bindClick('sceneSaveServerBtn', function () { saveToServer(false, false); });
      bindClick('sceneResetDefaultsBtn', function () { saveToServer(true, false); });
      bindClick('scenePreviewDayBtn', function () { selectScene(config.day_scene_id, { saveServer: false }); });
      bindClick('scenePreviewNightBtn', function () { selectScene(config.night_scene_id, { saveServer: false }); });
      bindClick('sceneOpenFullscreenBtn', function () { openFullscreenPreview(); });
      bindClick('sceneFsPrevBtn', function () { stepFullscreenPreview(-1); });
      bindClick('sceneFsNextBtn', function () { stepFullscreenPreview(1); });
      bindClick('sceneFsApplyBtn', function () {
        if (fullscreenPreviewId) selectScene(fullscreenPreviewId, { saveServer: true });
        closeFullscreenPreview();
      });
      bindClick('sceneFsCloseBtn', closeFullscreenPreview);
      bindClick('sceneBreadHomeBtn', function () { setActiveWorkspaceView('overview'); });
      bindClick('openSceneStudioFromPopBtn', function () {
        const pop = document.getElementById('sceneQuickPopover');
        if (pop) pop.hidden = true;
        const trig = document.getElementById('sceneQuickBtn');
        if (trig) trig.setAttribute('aria-expanded', 'false');
        setActiveWorkspaceView('scenes');
      });

      document.addEventListener('keydown', function (e) {
        if (!fullscreenPreviewId) return;
        if (e.key === 'Escape') { e.preventDefault(); closeFullscreenPreview(); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); stepFullscreenPreview(-1); }
        else if (e.key === 'ArrowRight') { e.preventDefault(); stepFullscreenPreview(1); }
      });
    }

    function start() {
      applyToDom(config);
      if (!isKiosk) {
        wireStudioEvents();
        renderStudio();
        renderQuickPopover();
      }
      loadFromServer();

      if (typeof window !== 'undefined') {
        window.addEventListener('storage', function (ev) {
          if (ev.key === STORAGE_KEY && ev.newValue) {
            try {
              config = sanitizeConfig(JSON.parse(ev.newValue));
              applyToDom(config);
              renderStudio();
              renderQuickPopover();
            } catch (_e) {}
          }
        });
      }

      if (!scheduleTimer) {
        scheduleTimer = setInterval(function () {
          if (config.auto_schedule) {
            applyToDom(config);
            renderStudio();
          }
        }, 60000);
      }
    }

    function destroy() {
      stopGalaxyBg();
      stopGalaxyFs();
      if (scheduleTimer) {
        clearInterval(scheduleTimer);
        scheduleTimer = null;
      }
    }

    return {
      start: start,
      destroy: destroy,
      getConfig: function () { return Object.assign({}, config); },
      getActiveScene: function () { return getScene(resolveEffectiveSceneId(config)); },
      selectScene: selectScene,
      setConfig: setConfig,
      toggleLightDark: toggleLightDark,
      saveToServer: saveToServer,
      openFullscreenPreview: openFullscreenPreview,
      closeFullscreenPreview: closeFullscreenPreview,
      renderStudio: renderStudio,
      renderQuickPopover: renderQuickPopover
    };
  }

  return {
    SCENES: SCENES,
    DEFAULT_CONFIG: DEFAULT_CONFIG,
    getScene: getScene,
    getScenesByMode: getScenesByMode,
    sanitizeConfig: sanitizeConfig,
    resolveEffectiveSceneId: resolveEffectiveSceneId,
    renderSceneSvg: renderSceneSvg,
    createSceneManager: createSceneManager
  };
}));
