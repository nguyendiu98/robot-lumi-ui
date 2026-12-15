/**
 * web/assets/js/lumi-app.js
 * Application Controller for Robot Lumi Autonomous OS v9.0 (LUMI-MASTER-SPEC-2026-V9.0).
 * Zero-Icon, Zero-Emoji, Zero-SVG, Zero-Canvas, XSS-safe Swiss Precision Enterprise HMI.
 */
(function () {
  'use strict';

  const StoreMod = window.LumiUIStoreModule || {};
  const AutoMod = window.LumiAutonomousModule || {};
  const LumiUIStore = StoreMod.LumiUIStore;
  const AutonomousVoiceFSM = AutoMod.AutonomousVoiceFSM;

  const qs = new URLSearchParams(window.location.search);
  const IS_KIOSK = qs.get('kiosk') === '1';
  const IS_AUTONOMOUS = qs.get('autonomous') !== '0';

  function safeStorageGet(storage, key, fallbackVal) {
    try {
      const v = storage && storage.getItem ? storage.getItem(key) : null;
      return v !== null && v !== undefined ? v : fallbackVal;
    } catch (_e) {
      return fallbackVal;
    }
  }

  function safeStorageSet(storage, key, val) {
    try {
      if (storage && storage.setItem) storage.setItem(key, String(val));
      return true;
    } catch (_e) {
      return false;
    }
  }

  const DEFAULT_TUNING_RESET = {
    startup_listen_mode: 'AUTO_FREE',
    wake_words: 'lumi, ban lumi, hey lumi, lumi oi',
    followup_window_sec: 25,
    mic_rms_threshold_db: -38,
    utterance_debounce_ms: 650,
    echo_cooldown_ms: 450,
    echo_similarity_pct: 70,
    filler_audio_delay_ms: 1800,
    tts_speaking_rate: 1.0,
    tts_volume_pct: 95,
    privacy_reset_sec: 180,
    kb_match_threshold: 0.85,
    history_context_turns: 6,
    daily_cloud_llm_limit: 500,
    nav_max_linear_vel: 0.22,
    obstacle_stop_dist_m: 0.45,
    music_guard_enabled: true,
    require_wake_word_during_music: true,
    mic_auto_gain_control: false
  };

  const CONFIG_FILES = [
    'audio_params.json',
    'dialogue_rules.yaml',
    'hardware_pins.yaml',
    'nav2_params.yaml',
    'diff_drive_controllers.yaml',
    'lumi.yaml'
  ];

  const store = new LumiUIStore({
    isKiosk: IS_KIOSK,
    isAutonomous: IS_AUTONOMOUS,
    theme: IS_KIOSK ? (qs.get('theme') || 'dark') : (qs.get('theme') || safeStorageGet(localStorage, 'lumi_theme', '') || 'dark'),
    contrast: qs.get('contrast') || safeStorageGet(localStorage, 'lumi_contrast', '') || 'standard',
    activeLang: qs.get('lang') || safeStorageGet(localStorage, 'lumi_lang', '') || 'vi'
  });

  let adminToken = safeStorageGet(sessionStorage, 'lumi_admin_token', '') || safeStorageGet(localStorage, 'lumi_admin_token', '') || '';
  let adminVerified = false;
  let adminVerifyingPromise = null;
  let activeAdminTab = 'tuning';
  let navDestinations = [];
  let drillsCache = [];
  let voicesCatalog = {};
  let cameraStream = null;
  let tapCount = 0;
  let tapResetTimer = null;
  let lastMatchedRoomId = null;
  let kioskRemainingSec = null;
  let translateTargetLang = safeStorageGet(localStorage, 'lumi_translate_to', 'en') || 'en';
  let roleplayScenario = safeStorageGet(localStorage, 'lumi_roleplay_scenario', 'library_card') || 'library_card';
  let voicePrefs = {
    gender: safeStorageGet(localStorage, 'lumi_voice_gender', 'nu') || 'nu',
    style: safeStorageGet(localStorage, 'lumi_voice_style', 'lumi_sweet') || 'lumi_sweet',
    speed: Number(safeStorageGet(localStorage, 'lumi_voice_speed', '1.0')) || 1.0,
    volumePct: Number(safeStorageGet(localStorage, 'lumi_voice_volume', '95')) || 95,
    clarityBoost: safeStorageGet(localStorage, 'lumi_voice_clarity', '1') !== '0'
  };
  let acousticPrefs = {
    musicGuard: safeStorageGet(localStorage, 'lumi_music_guard', '1') !== '0',
    wakeDuringMusic: safeStorageGet(localStorage, 'lumi_wake_during_music', '1') !== '0',
    autoGainControl: safeStorageGet(localStorage, 'lumi_mic_agc', '0') === '1',
    micDeviceId: safeStorageGet(localStorage, 'lumi_mic_device_id', '') || '',
    lastTelemetry: null
  };
  let lastMusicBlockToastMs = 0;
  let lastManualSubmitText = '';
  let lastManualSubmitMs = 0;
  let isThinking = false;

  let lastFocusBeforeModal = null;
  let sidebarSim3dTimer = null;
  let sceneManager = null;

  // DOM References
  const dom = {
    workspace: document.getElementById('lumiWorkspace'),
    toggleSidebarBtn: document.getElementById('toggleSidebarBtn'),
    sidebarBrandTarget: document.getElementById('sidebarBrandTarget'),
    headerApiKeyBtn: document.getElementById('headerApiKeyBtn'),
    headerSim3dBtn: document.getElementById('headerSim3dBtn'),
    sidebarNewChatBtn: document.getElementById('sidebarNewChatBtn'),
    sidebarDirectoryBtn: document.getElementById('sidebarDirectoryBtn'),
    sidebarApiKeyPill: document.getElementById('sidebarApiKeyPill'),
    sidebarApiKeyState: document.getElementById('sidebarApiKeyState'),
    sidebarProfileBtn: document.getElementById('sidebarProfileBtn'),
    composerApiKeyBtn: document.getElementById('composerApiKeyBtn'),
    composerModelLabel: document.getElementById('composerModelLabel'),
    composerPlusBtn: document.getElementById('composerPlusBtn'),
    composerPlusPopover: document.getElementById('composerPlusPopover'),
    composerModeBtn: document.getElementById('composerModeBtn'),
    composerModeLabel: document.getElementById('composerModeLabel'),
    activeThreadBar: document.getElementById('activeThreadBar'),
    activeThreadTitle: document.getElementById('activeThreadTitle'),
    heroScopeBars: document.getElementById('heroScopeBars'),
    sidebarLidarBars: document.getElementById('sidebarLidarBars'),
    starterPillsWrap: document.getElementById('starterPillsWrap'),
    drawerBadge: document.getElementById('drawerBadge'),
    sidebarSim3dBadge: document.getElementById('sidebarSim3dBadge'),
    sidebarSim3dText: document.getElementById('sidebarSim3dText'),
    sidebarCamImg: document.getElementById('sidebarCamImg'),
    sidebarVisorPanel: document.getElementById('sidebarVisorPanel'),
    sidebarExprVal: document.getElementById('sidebarExprVal'),
    sidebarModeVal: document.getElementById('sidebarModeVal'),
    sidebarObstacleVal: document.getElementById('sidebarObstacleVal'),
    acousticSourceBadge: document.getElementById('acousticSourceBadge'),
    musicGuardToggleBtn: document.getElementById('musicGuardToggleBtn'),
    sysAudioRefBtn: document.getElementById('sysAudioRefBtn'),
    sidebarOpen3dBtn: document.getElementById('sidebarOpen3dBtn'),
    sidebarHistoryList: document.getElementById('sidebarHistoryList'),
    sidebarHistoryCount: document.getElementById('sidebarHistoryCount'),
    sidebarThemeBtn: document.getElementById('sidebarThemeBtn'),
    sidebarSystemBtn: document.getElementById('sidebarSystemBtn'),
    stripSim3dVal: document.getElementById('stripSim3dVal'),
    voiceWaveBars: document.getElementById('voiceWaveBars'),
    streamWrap: document.getElementById('streamWrap'),
    estopBanner: document.getElementById('globalEstopBanner'),
    bannerUnlockBtn: document.getElementById('bannerUnlockEstopBtn'),
    brandTarget: document.getElementById('brandGestureTarget'),
    fsmBadge: document.getElementById('fsmBadge'),
    fsmBadgeLabel: document.getElementById('fsmBadgeLabel'),
    desktopModeTabs: document.getElementById('desktopModeTabs'),
    modeContextBar: document.getElementById('modeContextBar'),
    modeButtons: Array.from(document.querySelectorAll('#desktopModeTabs .lumi-seg-btn[data-mode]')),
    kioskModeBtn: document.getElementById('kioskModeBtn'),
    modeMenuPopover: document.getElementById('modeMenuPopover'),
    modeOptBtns: Array.from(document.querySelectorAll('[data-mode-opt]')),
    langMenuBtn: document.getElementById('langMenuBtn'),
    langMenuPopover: document.getElementById('langMenuPopover'),
    langOptBtns: Array.from(document.querySelectorAll('[data-lang-opt]')),
    sceneQuickBtn: document.getElementById('sceneQuickBtn'),
    sceneQuickPopover: document.getElementById('sceneQuickPopover'),
    estopBtn: document.getElementById('estopBtn'),
    dialogueStage: document.getElementById('dialogueStage'),
    welcomeHero: document.getElementById('welcomeHero'),
    heroKicker: document.getElementById('heroKicker'),
    heroTitle: document.getElementById('heroTitle'),
    heroSubtitle: document.getElementById('heroSubtitle'),
    stripVoiceVal: document.getElementById('stripVoiceVal'),
    stripCampusVal: document.getElementById('stripCampusVal'),
    stripWeatherItem: document.getElementById('stripWeatherItem'),
    stripWeatherVal: document.getElementById('stripWeatherVal'),
    quickChips: document.getElementById('quickChips'),
    chatStream: document.getElementById('chatStream'),
    interimBar: document.getElementById('interimBar'),
    newReplyPill: document.getElementById('newReplyPill'),
    mp3PlayerBar: document.getElementById('mp3PlayerBar'),
    mp3TrackState: document.getElementById('mp3TrackState'),
    mp3TrackTitle: document.getElementById('mp3TrackTitle'),
    lumiMp3Audio: document.getElementById('lumiMp3Audio'),
    mp3NextBtn: document.getElementById('mp3NextBtn'),
    mp3CloseBtn: document.getElementById('mp3CloseBtn'),
    drawerBackdrop: document.getElementById('drawerBackdrop'),
    drawer: document.getElementById('contextualDrawer'),
    drawerTitle: document.getElementById('drawerTitle'),
    drawerBody: document.getElementById('drawerBody'),
    closeDrawerBtn: document.getElementById('closeDrawerBtn'),
    audioMeterFill: document.getElementById('audioMeterFill'),
    liveMediaDock: document.getElementById('liveMediaDock'),
    cameraVideo: document.getElementById('cameraVideo'),
    attachedImageThumb: document.getElementById('attachedImageThumb'),
    mediaDockLabel: document.getElementById('mediaDockLabel'),
    mediaDockSub: document.getElementById('mediaDockSub'),
    captureFrameBtn: document.getElementById('captureFrameBtn'),
    clearMediaBtn: document.getElementById('clearMediaBtn'),
    composerForm: document.getElementById('composerForm'),
    imageFileInput: document.getElementById('imageFileInput'),
    attachBtn: document.getElementById('attachBtn'),
    cameraToggleBtn: document.getElementById('cameraToggleBtn'),
    newSessionBtn: document.getElementById('newSessionBtn'),
    chatInput: document.getElementById('chatInput'),
    primaryCtaBtn: document.getElementById('primaryCtaBtn'),
    runtimeMetaText: document.getElementById('runtimeMetaText'),
    sessionMetaText: document.getElementById('sessionMetaText'),
    adminModalBackdrop: document.getElementById('adminModalBackdrop'),
    adminTokenControls: document.getElementById('adminTokenControls'),
    adminAuthBadge: document.getElementById('adminAuthBadge'),
    adminTokenInput: document.getElementById('adminTokenInput'),
    toggleAdminTokenBtn: document.getElementById('toggleAdminTokenBtn'),
    verifyTokenBtn: document.getElementById('verifyTokenBtn'),
    logoutAdminTokenBtn: document.getElementById('logoutAdminTokenBtn'),
    closeAdminModalBtn: document.getElementById('closeAdminModalBtn'),
    adminRailItems: Array.from(document.querySelectorAll('.lumi-rail-item[data-admin-tab]')),
    adminModalContent: document.getElementById('adminModalContent'),
    toastStack: document.getElementById('toastStack')
  };

  function escHtml(v) {
    return String(v === undefined || v === null ? '' : v)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showToast(msg) {
    if (!dom.toastStack || !msg) return;
    const el = document.createElement('div');
    el.className = 'lumi-toast';
    el.textContent = String(msg);
    dom.toastStack.appendChild(el);
    setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
    }, 3600);
  }

  function notifyParentActivity() {
    if (window.parent && window.parent !== window) {
      try {
        window.parent.postMessage({ type: 'LUMI_USER_ACTIVITY' }, window.location.origin);
      } catch (_e) {}
    }
  }

  function notifyParentBusy(isBusy) {
    if (window.parent && window.parent !== window) {
      try {
        window.parent.postMessage({ type: 'LUMI_KIOSK_BUSY', busy: Boolean(isBusy) }, window.location.origin);
      } catch (_e) {}
    }
  }

  function extractApiError(data, fallback) {
    if (data && typeof data === 'object') {
      if (data.error && typeof data.error === 'object' && data.error.message) {
        return String(data.error.message);
      }
      if (typeof data.error === 'string' && data.error.trim()) {
        return data.error.trim();
      }
      if (typeof data.message === 'string' && data.message.trim()) {
        return data.message.trim();
      }
    }
    return fallback || 'Yêu cầu thất bại.';
  }

  function adminHeaders(extra) {
    const h = Object.assign({ 'Content-Type': 'application/json' }, extra || {});
    if (adminToken) h['X-Robot-Token'] = adminToken;
    return h;
  }

  async function apiJson(url, opts) {
    const fetchOpts = Object.assign({}, opts || {});
    const timeoutMs = Number(fetchOpts.timeoutMs || 25000);
    delete fetchOpts.timeoutMs;
    let timer = null;
    let localCtrl = null;
    if (!fetchOpts.signal && typeof AbortController !== 'undefined' && timeoutMs > 0) {
      localCtrl = new AbortController();
      fetchOpts.signal = localCtrl.signal;
      timer = setTimeout(function () {
        try { localCtrl.abort('timeout'); } catch (_e) {}
      }, timeoutMs);
    }
    try {
      const resp = await fetch(url, fetchOpts);
      let data = {};
      try {
        data = await resp.json();
      } catch (_e) {
        data = { success: false, error: 'Máy chủ phản hồi mã ' + resp.status };
      }
      return { ok: resp.ok, status: resp.status, data: data };
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  /* ==========================================================================
     MINIMAL INLINE MP3 AUDIO BAR CONTROLLER (BRAIN-DRIVEN DYNAMIC STREAMING)
     ========================================================================== */
  const mp3State = {
    active: false,
    reqSeq: 0,
    lastQuery: '',
    lastArtist: '',
    currentTitle: '',
    currentTrackId: '',
    playedIds: [],
    playedTitles: [],
    normalVolume: 0.68,
    duckedForSpeech: false,
    duckedForUserVoice: false,
    userVoiceDuckTimer: null
  };

  function setMp3Badge(stateKey, label) {
    if (!dom.mp3TrackState) return;
    dom.mp3TrackState.setAttribute('data-state', stateKey || 'loading');
    dom.mp3TrackState.textContent = label || 'MP3';
  }

  function applyEffectiveMp3Volume() {
    const audio = dom.lumiMp3Audio;
    if (!audio) return;
    try {
      if (mp3State.normalVolume <= 0.001) {
        audio.volume = 0;
        return;
      }
      const targetVol = (mp3State.duckedForSpeech || mp3State.duckedForUserVoice)
        ? Math.min(0.14, mp3State.normalVolume)
        : mp3State.normalVolume;
      audio.volume = Math.max(0.05, Math.min(1.0, targetVol));
    } catch (_e) {}
  }

  function duckMp3ForSpeech(speaking) {
    mp3State.duckedForSpeech = Boolean(speaking);
    applyEffectiveMp3Volume();
  }

  function duckMp3ForUserVoice(holdMs) {
    const audio = dom.lumiMp3Audio;
    if (!audio || audio.paused) return;
    mp3State.duckedForUserVoice = true;
    applyEffectiveMp3Volume();
    if (mp3State.userVoiceDuckTimer) clearTimeout(mp3State.userVoiceDuckTimer);
    mp3State.userVoiceDuckTimer = setTimeout(function () {
      mp3State.userVoiceDuckTimer = null;
      mp3State.duckedForUserVoice = false;
      applyEffectiveMp3Volume();
    }, Number(holdMs || 2800));
  }

  function stopMp3Bar(hideBar) {
    mp3State.reqSeq += 1;
    if (mp3State.userVoiceDuckTimer) {
      clearTimeout(mp3State.userVoiceDuckTimer);
      mp3State.userVoiceDuckTimer = null;
    }
    mp3State.duckedForUserVoice = false;
    const audio = dom.lumiMp3Audio;
    if (audio) {
      try { audio.pause(); } catch (_e) {}
      if (hideBar) {
        audio.removeAttribute('src');
        try { audio.load(); } catch (_e) {}
      }
    }
    if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
      fsm.setInternalMediaPlaying(false);
    }
    if (hideBar) {
      mp3State.active = false;
      if (dom.mp3PlayerBar) dom.mp3PlayerBar.hidden = true;
      setMp3Badge('paused', 'MP3');
    } else {
      setMp3Badge('paused', 'Tạm dừng');
    }
  }

  async function resolveAndPlayMp3Url(resolveUrl, fallbackLabel, fallbackQuery, seq) {
    const res = await apiJson(resolveUrl);
    if (seq !== mp3State.reqSeq) return null;
    if (!res.ok || !res.data || !res.data.success || !res.data.stream_url) {
      setMp3Badge('error', 'Lỗi');
      if (dom.mp3TrackTitle) {
        dom.mp3TrackTitle.textContent = (res.data && res.data.error) || ('Không tải được: ' + (fallbackLabel || fallbackQuery || 'bài hát'));
      }
      return null;
    }
    return res.data;
  }

  function startMp3TrackElement(track) {
    const audio = dom.lumiMp3Audio;
    if (!audio || !track || !track.stream_url) return;
    mp3State.active = true;
    mp3State.currentTrackId = track.track_id || '';
    mp3State.currentTitle = track.title || '';
    if (track.track_id && mp3State.playedIds.indexOf(track.track_id) === -1) {
      mp3State.playedIds.push(track.track_id);
      if (mp3State.playedIds.length > 20) mp3State.playedIds.shift();
    }
    if (track.title && mp3State.playedTitles.indexOf(track.title) === -1) {
      mp3State.playedTitles.push(track.title);
      if (mp3State.playedTitles.length > 16) mp3State.playedTitles.shift();
    }
    if (track.query) mp3State.lastQuery = track.query;
    if (track.artist) mp3State.lastArtist = track.artist;

    const label = track.artist && track.title
      ? (track.title + ' - ' + track.artist)
      : (track.title || track.query || 'Nhạc trực tuyến');
    if (dom.mp3TrackTitle) dom.mp3TrackTitle.textContent = label;
    if (dom.mp3PlayerBar) dom.mp3PlayerBar.hidden = false;

    audio.src = track.stream_url;
    applyEffectiveMp3Volume();
    setMp3Badge('loading', 'Đang tải');
    const playPromise = audio.play();
    if (playPromise && typeof playPromise.then === 'function') {
      playPromise.then(function () {
        setMp3Badge('playing', 'Đang phát');
        if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
          fsm.setInternalMediaPlaying(true);
        }
      }).catch(function () {
        setMp3Badge('paused', 'Bấm phát');
        if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
          fsm.setInternalMediaPlaying(false);
        }
      });
    }
  }

  function prepareMp3Action(action) {
    if (!action || typeof action !== 'object') return null;
    const actType = action.type;

    if (actType === 'STOP_MEDIA') {
      const stopped = String(action.status || '').toUpperCase() === 'STOPPED';
      stopMp3Bar(stopped);
      return null;
    }

    if (actType === 'SET_MEDIA_VOLUME') {
      const delta = Number(action.delta || 0);
      const nextVol = action.volume !== undefined
        ? Number(action.volume)
        : (mp3State.normalVolume + delta);
      if (action.direction === 'mute' || nextVol <= 0.001) {
        mp3State.normalVolume = 0.0;
      } else {
        mp3State.normalVolume = Math.max(0.05, Math.min(1.0, nextVol));
      }
      applyEffectiveMp3Volume();
      return null;
    }

    if (actType === 'RESUME_MEDIA') {
      if (dom.mp3PlayerBar && dom.lumiMp3Audio && dom.lumiMp3Audio.src) {
        dom.mp3PlayerBar.hidden = false;
        return { kind: 'resume' };
      }
      if (action.query) {
        const rUrl = action.resolve_url || ('/api/media/resolve?q=' + encodeURIComponent(action.query));
        const seq = ++mp3State.reqSeq;
        if (dom.mp3PlayerBar) dom.mp3PlayerBar.hidden = false;
        setMp3Badge('loading', 'ĐANG TẢI');
        if (dom.mp3TrackTitle) dom.mp3TrackTitle.textContent = 'Đang tìm: ' + (action.title || action.query) + '...';
        return { kind: 'open', seq: seq, promise: resolveAndPlayMp3Url(rUrl, action.title, action.query, seq) };
      }
      return null;
    }

    if (actType === 'OPEN_MEDIA') {
      const seq = ++mp3State.reqSeq;
      const q = action.query || action.title || '';
      const excl = mp3State.playedIds.length ? ('&exclude=' + encodeURIComponent(mp3State.playedIds.slice(-12).join(','))) : '';
      const exclTitles = mp3State.playedTitles.length ? ('&exclude_titles=' + encodeURIComponent(mp3State.playedTitles.slice(-8).join('||'))) : '';
      let rUrl = action.resolve_url || ('/api/media/resolve?q=' + encodeURIComponent(q));
      if (action.is_next || action.is_random) {
        if (rUrl.indexOf('exclude=') === -1 && excl) rUrl += excl;
        if (rUrl.indexOf('exclude_titles=') === -1 && exclTitles) rUrl += exclTitles;
        if (action.is_next && rUrl.indexOf('artist=') === -1 && mp3State.lastArtist) {
          rUrl += '&artist=' + encodeURIComponent(mp3State.lastArtist);
        }
      }
      if (q) mp3State.lastQuery = q;
      if (action.artist) mp3State.lastArtist = action.artist;
      if (dom.mp3PlayerBar) dom.mp3PlayerBar.hidden = false;
      setMp3Badge('loading', 'ĐANG TÌM');
      if (dom.mp3TrackTitle) {
        dom.mp3TrackTitle.textContent = 'Đang tìm luồng MP3: ' + (action.title || q || 'nhạc') + '...';
      }
      // Pause current track while resolving next one so audio stays clean
      if (dom.lumiMp3Audio && !dom.lumiMp3Audio.paused) {
        try { dom.lumiMp3Audio.pause(); } catch (_e) {}
      }
      return {
        kind: 'open',
        seq: seq,
        promise: resolveAndPlayMp3Url(rUrl, action.title, q, seq)
      };
    }

    return null;
  }

  async function finalizeMp3Action(pending) {
    if (!pending) return;
    if (pending.kind === 'resume') {
      if (dom.lumiMp3Audio && dom.lumiMp3Audio.src) {
        applyEffectiveMp3Volume();
        const p = dom.lumiMp3Audio.play();
        if (p && typeof p.then === 'function') {
          p.then(function () {
            setMp3Badge('playing', 'ĐANG PHÁT');
            if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
              fsm.setInternalMediaPlaying(true);
            }
          }).catch(function () {
            setMp3Badge('paused', 'BẤM PHÁT');
            if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
              fsm.setInternalMediaPlaying(false);
            }
          });
        }
      }
      return;
    }
    if (pending.kind === 'open' && pending.promise) {
      const track = await pending.promise;
      if (track && pending.seq === mp3State.reqSeq) {
        startMp3TrackElement(track);
      }
    }
  }

  async function playNextMp3Track() {
    const seq = ++mp3State.reqSeq;
    const baseQ = mp3State.lastQuery || 'nhạc việt hay';
    const excl = mp3State.playedIds.slice(-12).join(',');
    const exclTitles = mp3State.playedTitles.slice(-8).join('||');
    const pick = (mp3State.playedIds.length + 1) % 6;
    let url = '/api/media/resolve?q=' + encodeURIComponent(baseQ) + '&next=1&pick=' + pick;
    if (mp3State.lastArtist) url += '&artist=' + encodeURIComponent(mp3State.lastArtist);
    if (excl) url += '&exclude=' + encodeURIComponent(excl);
    if (exclTitles) url += '&exclude_titles=' + encodeURIComponent(exclTitles);
    if (dom.mp3PlayerBar) dom.mp3PlayerBar.hidden = false;
    setMp3Badge('loading', 'ĐỔI BÀI');
    if (dom.mp3TrackTitle) dom.mp3TrackTitle.textContent = 'Đang tìm bài tiếp theo...';
    const track = await resolveAndPlayMp3Url(url, 'bài tiếp theo', baseQ, seq);
    if (track && seq === mp3State.reqSeq) {
      startMp3TrackElement(track);
    }
  }

  if (dom.lumiMp3Audio) {
    dom.lumiMp3Audio.addEventListener('play', function () {
      setMp3Badge('playing', 'ĐANG PHÁT');
      if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
        fsm.setInternalMediaPlaying(true);
      }
    });
    dom.lumiMp3Audio.addEventListener('pause', function () {
      if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
        fsm.setInternalMediaPlaying(false);
      }
      if (mp3State.active && !dom.lumiMp3Audio.ended) {
        setMp3Badge('paused', 'TẠM DỪNG');
      }
    });
    dom.lumiMp3Audio.addEventListener('ended', function () {
      if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
        fsm.setInternalMediaPlaying(false);
      }
      setMp3Badge('paused', 'HẾT BÀI');
    });
    dom.lumiMp3Audio.addEventListener('volumechange', function () {
      if (!mp3State.duckedForSpeech && !mp3State.duckedForUserVoice && dom.lumiMp3Audio) {
        const rawVol = Number(dom.lumiMp3Audio.volume);
        if (dom.lumiMp3Audio.muted || (Number.isFinite(rawVol) && rawVol <= 0.001)) {
          mp3State.normalVolume = 0.0;
        } else if (Number.isFinite(rawVol)) {
          mp3State.normalVolume = Math.max(0.05, Math.min(1.0, rawVol));
        }
      }
    });
    dom.lumiMp3Audio.addEventListener('error', function () {
      if (typeof fsm !== 'undefined' && fsm && typeof fsm.setInternalMediaPlaying === 'function') {
        fsm.setInternalMediaPlaying(false);
      }
      if (dom.lumiMp3Audio.getAttribute('src')) {
        setMp3Badge('error', 'LỖI LUỒNG');
      }
    });
  }
  if (dom.mp3NextBtn) {
    dom.mp3NextBtn.addEventListener('click', function () {
      playNextMp3Track();
    });
  }
  if (dom.mp3CloseBtn) {
    dom.mp3CloseBtn.addEventListener('click', function () {
      stopMp3Bar(true);
    });
  }

  /* ==========================================================================
     AI CONVERSATIONAL PERSONA STYLE (SUPER-INTELLIGENT ADAPTIVE LANGUAGE)
     ========================================================================== */
  const AI_PERSONA_OPTIONS = [
    { id: 'adaptive', label: 'Tự thích ứng siêu thông minh (Khuyên dùng - biến hóa theo ngữ cảnh)' },
    { id: 'witty_friend', label: 'Bạn thân sắc sảo, dí dỏm (Đời thường, có muối, không sáo rỗng)' },
    { id: 'sharp_expert', label: 'Chuyên gia phân tích sắc bén (Đi thẳng bản chất, logic sâu)' },
    { id: 'warm_companion', label: 'Ấm áp, tinh tế & sâu sắc (Thấu cảm chân thật, nhẹ nhàng)' },
    { id: 'concise_direct', label: 'Ngắn gọn, dứt khoát (1-2 câu trúng đích, không dài dòng)' }
  ];
  let aiPersonaStyle = localStorage.getItem('lumi_ai_persona_style') || 'adaptive';

  function buildPersonaOptionsHtml(currentVal) {
    return AI_PERSONA_OPTIONS.map(function (opt) {
      return '<option value="' + escHtml(opt.id) + '"' + (opt.id === currentVal ? ' selected' : '') + '>' + escHtml(opt.label) + '</option>';
    }).join('');
  }

  async function saveAiPersonaStyle(nextStyle, silent) {
    const val = String(nextStyle || 'adaptive').trim().toLowerCase();
    const valid = AI_PERSONA_OPTIONS.some(function (o) { return o.id === val; }) ? val : 'adaptive';
    aiPersonaStyle = valid;
    localStorage.setItem('lumi_ai_persona_style', valid);
    const r = await apiJson('/api/config/tuning', {
      method: 'POST',
      headers: adminHeaders(),
      body: JSON.stringify({ tuning: { ai_persona_style: valid } })
    });
    if (!silent) {
      const found = AI_PERSONA_OPTIONS.find(function (o) { return o.id === valid; });
      showToast('Đã chuyển phong cách trả lời: ' + (found ? found.label.split(' (')[0] : valid) + (r.ok ? ' (đã lưu).' : '.'));
    }
    return r.ok;
  }

  /* ==========================================================================
     ACOUSTIC ISOLATION UI HELPERS (LAPTOP MUSIC VS. EXTERNAL VOICE)
     ========================================================================== */
  function formatAcousticState(info) {
    if (!info) return { cls: 'SILENCE', label: 'YÊN TĨNH' };
    if (info.activeMicIsLoopback) {
      return { cls: 'LOOPBACK_WARN', label: 'LỖI: LOOPBACK' };
    }
    if (info.sourceClass === 'LAPTOP_MUSIC') {
      return {
        cls: 'LAPTOP_MUSIC',
        label: acousticPrefs.musicGuard ? 'NHẠC LAPTOP [CHẶN]' : 'NHẠC LAPTOP'
      };
    }
    if (info.sourceClass === 'HUMAN_VOICE') {
      return { cls: 'HUMAN_VOICE', label: 'GIỌNG NGOÀI' };
    }
    if (info.sourceClass === 'AMBIENT_NOISE') {
      return { cls: 'AMBIENT_NOISE', label: 'Tiếng ồn' };
    }
    return { cls: 'SILENCE', label: 'Yên tĩnh' };
  }

  function syncAcousticButtons() {
    const guardOn = Boolean(acousticPrefs.musicGuard);
    const sysOn = Boolean(typeof fsm !== 'undefined' && fsm && fsm.systemAudioLinked);
    if (dom.musicGuardToggleBtn) {
      dom.musicGuardToggleBtn.setAttribute('data-live', guardOn ? 'true' : 'false');
      dom.musicGuardToggleBtn.textContent = guardOn ? 'Lọc nhạc: Bật' : 'Lọc nhạc: Tắt';
    }
    if (dom.sysAudioRefBtn) {
      dom.sysAudioRefBtn.setAttribute('data-live', sysOn ? 'true' : 'false');
      dom.sysAudioRefBtn.textContent = sysOn ? 'Loa: Đang đo' : 'Đo loa máy';
    }
    const tab2SysBtn = document.getElementById('tab2SysAudioRefBtn');
    if (tab2SysBtn) {
      tab2SysBtn.textContent = sysOn ? 'Ngắt đo loa máy tính' : 'Liên kết đo loa máy tính để chống nhiễu';
    }
  }

  function updateAcousticUi(info) {
    if (!info) return;
    acousticPrefs.lastTelemetry = info;
    const st = formatAcousticState(info);
    if (dom.acousticSourceBadge) {
      dom.acousticSourceBadge.setAttribute('data-cls', st.cls);
      dom.acousticSourceBadge.textContent = st.label;
      dom.acousticSourceBadge.title =
        (info.activeMicLabel ? ('Mic: ' + info.activeMicLabel + ' | ') : '') +
        'Vocal: ' + Math.round((info.vocalRatio || 0) * 100) + '% | Bass: ' + Math.round((info.bassRatio || 0) * 100) + '%';
    }
    if (dom.sysAudioRefBtn) {
      const sysOn = Boolean(info.sysRefActive);
      const prevLive = dom.sysAudioRefBtn.getAttribute('data-live') === 'true';
      if (prevLive !== sysOn) {
        syncAcousticButtons();
      }
    }

    const micBar = document.getElementById('tab2MicBar');
    const sysBar = document.getElementById('tab2SysBar');
    if (micBar && sysBar) {
      const micPct = Math.min(100, Math.round(Number(info.rms || 0) * 450));
      const sysPct = info.sysRefActive ? Math.min(100, Math.round(Number(info.sysRms || 0) * 450)) : 0;
      micBar.style.width = micPct + '%';
      sysBar.style.width = sysPct + '%';
      const micOut = document.getElementById('tab2MicPct');
      const sysOut = document.getElementById('tab2SysPct');
      const verdictEl = document.getElementById('tab2AcousticVerdict');
      const blockedEl = document.getElementById('tab2BlockedCount');
      const loopAlert = document.getElementById('tab2LoopbackAlert');
      const activeMicEl = document.getElementById('tab2ActiveMicLabel');
      if (micOut) micOut.textContent = micPct + '%';
      if (sysOut) sysOut.textContent = info.sysRefActive ? (sysPct + '% (Đang đo)') : 'Chưa liên kết';
      if (verdictEl) {
        verdictEl.setAttribute('data-cls', st.cls);
        verdictEl.textContent = st.label;
      }
      if (blockedEl) blockedEl.textContent = String(info.musicBlockedCount || 0);
      if (loopAlert) loopAlert.hidden = !info.activeMicIsLoopback;
      if (activeMicEl && info.activeMicLabel) activeMicEl.textContent = info.activeMicLabel;
    }
  }

  async function toggleSystemAudioReference() {
    if (fsm.systemAudioLinked) {
      fsm.stopSystemAudioReference();
      syncAcousticButtons();
      showToast('Đã ngắt đo luồng loa Laptop. Bộ lọc phổ FFT vẫn tiếp tục hoạt động tự động.');
      return;
    }
    showToast('Chọn cửa sổ/màn hình và TÍCH Ô "Chia sẻ âm thanh hệ thống" để Lumi đo trực tiếp tiếng loa Laptop.');
    const res = await fsm.startSystemAudioReference();
    syncAcousticButtons();
    if (res && res.ok) {
      showToast('Đã liên kết đo loa Laptop thành công - Lumi phân tách 100% nhạc Laptop và giọng nói ngoài.');
    } else if (res && res.error) {
      showToast(res.error);
    }
  }

  /* ==========================================================================
     AUTONOMOUS VOICE FSM INITIALIZATION
     ========================================================================== */
  const fsm = new AutonomousVoiceFSM({
    lang: store.getState().activeLang,
    sessionId: store.getState().sessionId,
    onStateChange: function (nextState) {
      store.setState({ fsmState: nextState }, 'fsm');
      notifyParentBusy(nextState === 'PROCESSING' || nextState === 'SPEAKING' || nextState === 'DEBOUNCING');
    },
    onAcousticUpdate: function (info) {
      updateAcousticUi(info);
      if (sensorsHub && typeof sensorsHub.pushAcousticTelemetry === 'function') {
        sensorsHub.pushAcousticTelemetry(info);
      }
    },
    onUserVoiceOverMusic: function () {
      duckMp3ForUserVoice(2800);
    },
    onVoiceError: function (evt) {
      const msg = (evt && evt.message) || 'Không thể kích hoạt Micro nhận giọng nói.';
      const nowMs = Date.now();
      if (nowMs - lastMusicBlockToastMs > 6000) {
        lastMusicBlockToastMs = nowMs;
        showToast(msg);
      }
      pushOverviewActivity('Âm thanh', msg, 'warn');
    },
    onAcousticBlock: function (evt) {
      const count = (evt && evt.blockedCount) || 1;
      const blockedEl = document.getElementById('tab2BlockedCount');
      if (blockedEl) blockedEl.textContent = String(count);
      const nowMs = Date.now();
      if (nowMs - lastMusicBlockToastMs > 18000) {
        lastMusicBlockToastMs = nowMs;
        showToast('Đã chặn âm thanh nhạc từ Laptop (' + count + ' lần). Hãy gọi "Lumi..." nếu muốn ra lệnh khi đang mở nhạc.');
      }
    },
    onInterimTranscript: function (text) {
      notifyParentActivity();
      if (!dom.interimBar) return;
      if (text && text.trim()) {
        dom.interimBar.hidden = false;
        dom.interimBar.textContent = 'Đang nghe: ' + text;
      } else {
        dom.interimBar.hidden = true;
        dom.interimBar.textContent = '';
      }
    },
    onFinalUtterance: function (evt) {
      notifyParentActivity();
      if (dom.interimBar) {
        dom.interimBar.hidden = true;
        dom.interimBar.textContent = '';
      }
      sendUserTurn(evt.text, {
        turnId: evt.turnId,
        sessionId: evt.sessionId,
        signal: evt.signal,
        source: evt.source || 'voice'
      });
    },
    onUnclearSpeech: function () {
      notifyParentActivity();
      showToast('Lumi chưa nghe rõ câu lệnh, vui lòng nói lại gần micro hơn một chút.');
    },
    onAudioLevel: function (level) {
      const ratio = Math.max(0, Math.min(1, Number(level || 0)));
      const st = store.getState().fsmState;
      const active = ratio > 0.04 && st === 'LISTENING';
      if (dom.audioMeterFill) {
        dom.audioMeterFill.style.transform = 'scaleX(' + (active ? ratio.toFixed(3) : '0') + ')';
        dom.audioMeterFill.setAttribute('data-active', active ? 'true' : 'false');
      }
      if (dom.voiceWaveBars && st !== 'SPEAKING') {
        const weights = [0.55, 0.85, 1.0, 0.8, 0.5];
        const bars = dom.voiceWaveBars.children;
        for (let i = 0; i < bars.length; i++) {
          bars[i].style.transform = active
            ? ('scaleY(' + Math.max(0.28, Math.min(1, ratio * 1.45 * (weights[i] || 0.7))).toFixed(2) + ')')
            : '';
        }
      }
      if (dom.heroScopeBars && st !== 'SPEAKING') {
        const sw = [0.35, 0.55, 0.75, 0.92, 1.0, 0.92, 0.75, 0.55, 0.35];
        const sbars = dom.heroScopeBars.children;
        for (let i = 0; i < sbars.length; i++) {
          sbars[i].style.transform = active
            ? ('scaleY(' + Math.max(0.24, Math.min(1, ratio * 1.55 * (sw[i] || 0.6))).toFixed(2) + ')')
            : '';
        }
      }
    }
  });

  /* ==========================================================================
     THEME, CONTRAST & I18N RENDERING
     ========================================================================== */
  function applyThemeAndContrast(theme, contrast, opts) {
    const o = opts || {};
    const t = theme === 'light' ? 'light' : 'dark';
    const c = contrast === 'sunlight' ? 'sunlight' : 'standard';
    if (sceneManager && !o.fromSceneManager) {
      sceneManager.toggleLightDark(t, c);
      return;
    }
    document.documentElement.setAttribute('data-theme', t);
    document.documentElement.setAttribute('data-contrast', c);
    if (!IS_KIOSK) {
      safeStorageSet(localStorage, 'lumi_theme', t);
      safeStorageSet(localStorage, 'lumi_contrast', c);
    }
    const label = t === 'dark' ? 'Sáng' : 'Tối';
    if (dom.themeSwitchBtn) dom.themeSwitchBtn.textContent = label;
    if (dom.sidebarThemeBtn) dom.sidebarThemeBtn.textContent = label;
    store.setState({ theme: t, contrast: c }, 'appearance');
  }

  function switchActiveMode(mode) {
    store.setState({ activeMode: mode }, 'mode');
    if (mode === 'pronounce') {
      openDrawer('pronounce');
    } else if (store.getState().activeDrawer === 'pronounce') {
      closeDrawer();
    }
  }

  function renderI18n() {
    const dict = store.getDict();
    const curLang = store.getState().activeLang || 'vi';
    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      const k = el.getAttribute('data-i18n');
      if (k && dict[k]) el.textContent = dict[k];
    });
    if (dom.heroKicker) dom.heroKicker.textContent = dict.hero_kicker;
    if (dom.heroTitle) dom.heroTitle.textContent = dict.hero_title;
    if (dom.heroSubtitle) dom.heroSubtitle.textContent = dict.hero_subtitle;
    if (dom.chatInput) dom.chatInput.placeholder = dict.input_placeholder;
    if (dom.newReplyPill) dom.newReplyPill.textContent = dict.new_reply_pill;
    if (dom.langMenuBtn) dom.langMenuBtn.textContent = curLang.toUpperCase();

    if (dom.quickChips) {
      dom.quickChips.innerHTML = '';
      (dict.chips || []).forEach(function (item, idx) {
        const label = typeof item === 'string' ? item : (item.label || item.text || '');
        const badge = typeof item === 'string' ? 'Gợi ý' : (item.badge || 'Gợi ý');
        const num = (typeof item === 'object' && item.idx) ? item.idx : ('0' + (idx + 1));
        const hint = typeof item === 'string' ? '' : (item.hint || '');
        const prompt = typeof item === 'string' ? item : (item.prompt || item.text || '');
        const modeTarget = typeof item === 'string' ? '' : (item.mode || '');
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'lumi-starter-tile';
        b.innerHTML =
          '<span class="lumi-starter-top">' +
            '<span class="lumi-starter-idx">' + escHtml(num) + '</span>' +
            '<span class="lumi-starter-badge">' + escHtml(badge) + '</span>' +
          '</span>' +
          '<span class="lumi-starter-label">' + escHtml(label) + '</span>' +
          (hint ? '<span class="lumi-starter-hint">' + escHtml(hint) + '</span>' : '');
        b.addEventListener('click', function () {
          if (modeTarget) {
            switchActiveMode(modeTarget);
            if (dom.chatInput) dom.chatInput.focus();
          } else if (prompt) {
            submitManualText(prompt);
          }
        });
        dom.quickChips.appendChild(b);
      });
    }
    dom.langOptBtns.forEach(function (btn) {
      const active = btn.getAttribute('data-lang-opt') === curLang;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
    });
  }

  /* ==========================================================================
     REAL DESKTOP CONVERSATION HISTORY (localStorage - DISABLED IN KIOSK MODE)
     ========================================================================== */
  const HISTORY_KEY = 'lumi_session_history_v1';

  function loadSessionHistory() {
    if (IS_KIOSK) return [];
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch (_e) {
      return [];
    }
  }

  function saveCurrentSessionToHistory() {
    if (IS_KIOSK) return;
    const st = store.getState();
    if (!st.turns || !st.turns.length) return;
    const firstUser = st.turns.find(function (t) { return t.role === 'user'; });
    const title = (firstUser && firstUser.text ? firstUser.text : 'Hội thoại Lumi').slice(0, 56);
    const list = loadSessionHistory().filter(function (item) { return item.sessionId !== st.sessionId; });
    list.unshift({
      sessionId: st.sessionId,
      title: title,
      lang: st.activeLang,
      mode: st.activeMode,
      turnCount: st.turns.length,
      updatedAt: new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }),
      turns: st.turns.slice(-40)
    });
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, 15)));
    } catch (_e) {}
    renderSessionHistory();
  }

  function renderSidebarHistory() {
    if (IS_KIOSK || !dom.sidebarHistoryList) return;
    const list = loadSessionHistory();
    const curId = store.getState().sessionId;
    if (dom.sidebarHistoryCount) {
      dom.sidebarHistoryCount.textContent = String(list.length);
    }
    if (!list.length) {
      dom.sidebarHistoryList.innerHTML = '<div class="lumi-sidebar-empty">Chưa có bản ghi phiên.</div>';
      return;
    }
    dom.sidebarHistoryList.innerHTML = '';
    list.slice(0, 14).forEach(function (item, idx) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'lumi-sidebar-item' + (item.sessionId === curId ? ' is-active' : '');
      btn.title = item.title;
      const num = (idx + 1 < 10 ? '0' : '') + (idx + 1);
      btn.innerHTML =
        '<span class="lumi-sidebar-item-idx">' + num + '</span>' +
        '<span class="lumi-sidebar-item-title">' + escHtml(item.title) + '</span>';
      btn.addEventListener('click', function () {
        saveCurrentSessionToHistory();
        store.setState({
          sessionId: item.sessionId,
          activeLang: item.lang || 'vi',
          activeMode: item.mode || 'qa',
          turns: Array.isArray(item.turns) ? item.turns : [],
          userScrolledUp: false,
          hasUnreadReply: false
        }, 'turn_added');
        fsm.setSessionId(item.sessionId);
        renderI18n();
        renderSidebarHistory();
      });
      dom.sidebarHistoryList.appendChild(btn);
    });
  }

  function renderSessionHistory() {
    if (IS_KIOSK) return;
    renderSidebarHistory();
    if (store.getState().activeDrawer === 'history' && dom.drawerBody) {
      renderHistoryDrawer();
    }
  }

  function renderHistoryDrawer() {
    if (!dom.drawerBody) return;
    const list = loadSessionHistory();
    const curId = store.getState().sessionId;
    dom.drawerBody.innerHTML =
      '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">' +
        '<span class="lumi-eyebrow">PHIÊN GẦN ĐÂY (' + list.length + ')</span>' +
        '<button type="button" id="drawerClearHistoryBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Xóa toàn bộ</button>' +
      '</div>' +
      '<div id="drawerHistoryList" style="display:flex;flex-direction:column;gap:8px;"></div>';

    const clearBtn = document.getElementById('drawerClearHistoryBtn');
    const listEl = document.getElementById('drawerHistoryList');
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        localStorage.removeItem(HISTORY_KEY);
        renderHistoryDrawer();
        showToast('Đã xóa toàn bộ lịch sử phiên cục bộ.');
      });
    }
    if (!list.length) {
      listEl.innerHTML = '<div class="lumi-notice">Chưa có phiên hội thoại nào được lưu trên máy này.</div>';
      return;
    }
    list.forEach(function (item) {
      const card = document.createElement('div');
      card.className = 'lumi-dir-card' + (item.sessionId === curId ? ' is-highlighted' : '');
      card.innerHTML =
        '<div class="lumi-dir-name">' + escHtml(item.title) + '</div>' +
        '<div class="lumi-dir-meta">' + escHtml((item.lang || 'vi').toUpperCase()) + ' | ' + escHtml(item.turnCount || 0) + ' lượt | ' + escHtml(item.updatedAt || '') + '</div>';
      const acts = document.createElement('div');
      acts.className = 'lumi-dir-actions';
      const openBtn = document.createElement('button');
      openBtn.type = 'button';
      openBtn.className = 'lumi-btn lumi-btn-sm';
      openBtn.textContent = 'Mở lại phiên';
      openBtn.addEventListener('click', function () {
        saveCurrentSessionToHistory();
        store.setState({
          sessionId: item.sessionId,
          activeLang: item.lang || 'vi',
          activeMode: item.mode || 'qa',
          turns: Array.isArray(item.turns) ? item.turns : [],
          userScrolledUp: false,
          hasUnreadReply: false
        }, 'turn_added');
        fsm.setSessionId(item.sessionId);
        renderI18n();
        closeDrawer();
      });
      acts.appendChild(openBtn);
      card.appendChild(acts);
      listEl.appendChild(card);
    });
  }

  function renderStateTruthfulHero(state) {
    if (!dom.heroTitle) return;
    const dict = store.getDict();
    const lg = state.activeLang || 'vi';
    const fsmState = state.fsmState;

    if (lg !== 'vi') {
      dom.heroTitle.textContent = dict.hero_title;
      if (dom.heroSubtitle) {
        dom.heroSubtitle.textContent = dict.hero_subtitle;
        dom.heroSubtitle.hidden = false;
      }
      return;
    }

    const hr = new Date().getHours();
    const viGreet = hr < 11 ? 'Chào buổi sáng' : (hr < 14 ? 'Chào buổi trưa' : (hr < 18 ? 'Chào buổi chiều' : 'Chào buổi tối'));
    const viHero = {
      LISTENING: [viGreet + ', Lumi đang lắng nghe.', 'Nói trực tiếp bằng tiếng Việt, Anh, Trung, Hàn hoặc Nhật - không cần chạm nút.'],
      DEBOUNCING: ['Đang tiếp nhận câu lệnh...', 'Hãy nói trọn câu, bộ máy tự hành sẽ xử lý ngay sau khi bạn ngừng lời.'],
      PROCESSING: ['Đang phân tích và thực thi...', 'Đang tra cứu tri thức HPC hoặc gửi lệnh trực tiếp tới Robot Lumi 3D.'],
      SPEAKING: ['Lumi đang phát phản hồi.', 'Nhấn Ngắt lời hoặc đặt câu hỏi mới bất cứ lúc nào.'],
      PAUSED_MANUAL: [viGreet + ', Lumi sẵn sàng nhận lệnh.', 'Nói trực tiếp bằng 5 ngôn ngữ, điều khiển Robot 3D, quét LiDAR hoặc tra cứu học vụ HPC.'],
      DEGRADED_TEXT_ONLY: [viGreet + ', Lumi sẵn sàng qua lệnh văn bản.', 'Chưa phát hiện micro trên thiết bị này - chọn tác vụ bên dưới hoặc nhập lệnh trực tiếp.'],
      ESTOP_LOCKED: ['Khóa an toàn dừng khẩn cấp đang bật.', 'Toàn bộ động cơ và micro đã được ngắt an toàn cho tới khi kỹ thuật viên mở khóa.']
    };
    const pair = viHero[fsmState] || viHero.PAUSED_MANUAL;
    dom.heroTitle.textContent = pair[0];
    if (dom.heroSubtitle) {
      dom.heroSubtitle.textContent = pair[1];
      dom.heroSubtitle.hidden = false;
    }
  }

  function renderModeContextBar(state) {
    if (!dom.modeContextBar) return;
    const mode = state.activeMode || 'qa';
    if (mode === 'qa') {
      dom.modeContextBar.hidden = true;
      dom.modeContextBar.innerHTML = '';
      return;
    }
    dom.modeContextBar.hidden = false;

    if (mode === 'translate') {
      const opts = [
        ['vi', 'Tiếng Việt (VI)'],
        ['en', 'English (EN)'],
        ['zh', 'Tiếng Trung (ZH)'],
        ['ko', 'Tiếng Hàn (KO)'],
        ['ja', 'Tiếng Nhật (JA)']
      ];
      const mkOpts = function (selected) {
        return opts.map(function (o) {
          return '<option value="' + o[0] + '"' + (o[0] === selected ? ' selected' : '') + '>' + o[1] + '</option>';
        }).join('');
      };
      dom.modeContextBar.innerHTML =
        '<div>' +
          '<div class="lumi-mode-bar-title">CHẾ ĐỘ PHIÊN DỊCH SONG NGỮ TỨC THÌ</div>' +
          '<div style="font-size:13px;color:var(--text-secondary);">Nói hoặc nhập bằng ngôn ngữ nguồn, Lumi sẽ dịch và đọc ra loa bằng giọng bản ngữ đích.</div>' +
        '</div>' +
        '<div class="lumi-mode-bar-controls">' +
          '<select id="transSrcSelect" class="lumi-select-compact" aria-label="Ngôn ngữ nguồn">' + mkOpts(state.activeLang) + '</select>' +
          '<button type="button" id="swapTransLangBtn" class="lumi-btn lumi-btn-sm">Đổi chiều</button>' +
          '<select id="transDstSelect" class="lumi-select-compact" aria-label="Ngôn ngữ đích">' + mkOpts(translateTargetLang) + '</select>' +
        '</div>';

      const srcSel = document.getElementById('transSrcSelect');
      const dstSel = document.getElementById('transDstSelect');
      const swapBtn = document.getElementById('swapTransLangBtn');
      if (srcSel) {
        srcSel.addEventListener('change', function () {
          const lg = srcSel.value;
          localStorage.setItem('lumi_lang', lg);
          store.setState({ activeLang: lg }, 'lang');
          fsm.setLanguage(lg);
          renderI18n();
        });
      }
      if (dstSel) {
        dstSel.addEventListener('change', function () {
          translateTargetLang = dstSel.value;
          localStorage.setItem('lumi_translate_to', translateTargetLang);
        });
      }
      if (swapBtn) {
        swapBtn.addEventListener('click', function () {
          const prevSrc = store.getState().activeLang;
          const prevDst = translateTargetLang;
          translateTargetLang = prevSrc;
          localStorage.setItem('lumi_translate_to', translateTargetLang);
          localStorage.setItem('lumi_lang', prevDst);
          store.setState({ activeLang: prevDst }, 'lang');
          fsm.setLanguage(prevDst);
          renderI18n();
          renderModeContextBar(store.getState());
        });
      }
      return;
    }

    if (mode === 'roleplay') {
      const scOpts = [
        ['library_card', 'Đăng ký thẻ Thư viện HPC'],
        ['academic_office', 'Thủ tục Phòng Đào tạo A2-102'],
        ['job_interview', 'Phỏng vấn thực tập CNTT / Robotics'],
        ['campus_guest', 'Đón tiếp khách quốc tế HPC'],
        ['cafe_order', 'Gọi đồ uống tại quán Cà phê'],
        ['airport_checkin', 'Làm thủ tục Sân bay Quốc tế']
      ];
      const scHtml = scOpts.map(function (o) {
        return '<option value="' + o[0] + '"' + (o[0] === roleplayScenario ? ' selected' : '') + '>' + o[1] + '</option>';
      }).join('');
      dom.modeContextBar.innerHTML =
        '<div>' +
          '<div class="lumi-mode-bar-title">CHẾ ĐỘ NHẬP VAI GIAO TIẾP THỰC TẾ</div>' +
          '<div style="font-size:13px;color:var(--text-secondary);">Chọn tình huống và trò chuyện tự nhiên nhiều lượt với Lumi.</div>' +
        '</div>' +
        '<div class="lumi-mode-bar-controls">' +
          '<select id="roleplayScenarioSelect" class="lumi-select-compact" aria-label="Tình huống nhập vai">' + scHtml + '</select>' +
          '<button type="button" id="startRoleplayBtn" class="lumi-btn lumi-btn-sm">Bắt đầu tình huống</button>' +
        '</div>';

      const scSel = document.getElementById('roleplayScenarioSelect');
      const startBtn = document.getElementById('startRoleplayBtn');
      if (scSel) {
        scSel.addEventListener('change', function () {
          roleplayScenario = scSel.value;
          localStorage.setItem('lumi_roleplay_scenario', roleplayScenario);
        });
      }
      if (startBtn) {
        startBtn.addEventListener('click', function () {
          const starter = store.getState().activeLang === 'vi'
            ? 'Xin chào, tôi muốn bắt đầu tình huống này.'
            : 'Hello, I would like to start this scenario.';
          submitManualText(starter);
        });
      }
      return;
    }

    if (mode === 'pronounce') {
      dom.modeContextBar.innerHTML =
        '<div>' +
          '<div class="lumi-mode-bar-title">CHẾ ĐỘ LUYỆN PHÁT ÂM CHUẨN QUỐC TẾ</div>' +
          '<div style="font-size:13px;color:var(--text-secondary);">Đọc câu mẫu ở bảng bên phải; hệ thống sẽ gạch liền từ đúng và gạch đứt từ cần sửa.</div>' +
        '</div>' +
        '<div class="lumi-mode-bar-controls">' +
          '<button type="button" id="reopenPronounceDrawerBtn" class="lumi-btn lumi-btn-sm">Mở bảng bài tập</button>' +
        '</div>';
      const rb = document.getElementById('reopenPronounceDrawerBtn');
      if (rb) rb.addEventListener('click', function () { openDrawer('pronounce'); });
    }
  }

  function renderTopAndComposer(state) {
    document.documentElement.setAttribute('data-fsm-state', state.fsmState || 'BOOTING');
    if (dom.estopBanner) {
      dom.estopBanner.hidden = !state.estopLocked;
    }
    if (dom.fsmBadge) {
      dom.fsmBadge.setAttribute('data-state', state.fsmState);
    }
    if (dom.voiceWaveBars) {
      dom.voiceWaveBars.setAttribute('data-state', state.fsmState || 'PAUSED_MANUAL');
      if (state.fsmState !== 'SPEAKING' && state.fsmState !== 'LISTENING') {
        Array.from(dom.voiceWaveBars.children).forEach(function (bar) {
          bar.style.transform = '';
        });
      }
    }
    if (dom.heroScopeBars) {
      dom.heroScopeBars.setAttribute('data-state', state.fsmState || 'PAUSED_MANUAL');
      if (state.fsmState !== 'SPEAKING' && state.fsmState !== 'LISTENING') {
        Array.from(dom.heroScopeBars.children).forEach(function (bar) {
          bar.style.transform = '';
        });
      }
    }
    if (dom.sidebarVisorPanel) {
      dom.sidebarVisorPanel.setAttribute('data-state', state.fsmState || 'PAUSED_MANUAL');
    }
    const drawerVisor = document.getElementById('sim3dVisorPanel');
    if (drawerVisor) {
      drawerVisor.setAttribute('data-state', state.fsmState || 'PAUSED_MANUAL');
    }
    if (dom.fsmBadgeLabel) {
      dom.fsmBadgeLabel.textContent = store.getFsmLabel(state.fsmState);
    }
    const isMicOn = (state.fsmState === 'LISTENING' || state.fsmState === 'DEBOUNCING');
    const isMicBusy = (state.fsmState === 'PROCESSING' || state.fsmState === 'SPEAKING' || state.fsmState === 'COOLDOWN');
    const micLiveFlag = (isMicOn || isMicBusy) ? 'true' : 'false';
    const micIconName = (isMicOn || isMicBusy) ? 'mic' : 'micOff';
    const iconsApi = window.LumiIcons;

    const compMicBtn = document.getElementById('composerMicToggleBtn');
    const compMicLbl = document.getElementById('composerMicLabel');
    const compMicIco = document.getElementById('composerMicIcon');
    if (compMicBtn) {
      compMicBtn.setAttribute('data-mic-live', micLiveFlag);
      compMicBtn.setAttribute('aria-pressed', isMicOn ? 'true' : 'false');
      compMicBtn.disabled = Boolean(state.estopLocked);
    }
    if (compMicLbl) {
      compMicLbl.textContent = isMicOn ? 'Micro: Đang nghe' : (isMicBusy ? 'Micro: Đang xử lý' : 'Bật Micro');
    }
    if (compMicIco && iconsApi && typeof iconsApi.svg === 'function') {
      compMicIco.innerHTML = iconsApi.svg(micIconName, 14);
    }

    const sbMicBtn = document.getElementById('sidebarMicToggleBtn');
    const sbMicLbl = document.getElementById('sidebarMicLabel');
    const sbMicIco = document.getElementById('sidebarMicIcon');
    if (sbMicBtn) {
      sbMicBtn.setAttribute('data-mic-live', micLiveFlag);
      sbMicBtn.setAttribute('aria-pressed', isMicOn ? 'true' : 'false');
      sbMicBtn.disabled = Boolean(state.estopLocked);
    }
    if (sbMicLbl) {
      sbMicLbl.textContent = isMicOn ? 'Tắt Micro (Đang nghe)' : (isMicBusy ? 'Micro đang hoạt động' : 'Bật Micro');
    }
    if (sbMicIco && iconsApi && typeof iconsApi.svg === 'function') {
      sbMicIco.innerHTML = iconsApi.svg(micIconName, 14);
    }

    const sensMicBtn = document.getElementById('sensToggleMicTestBtn');
    if (sensMicBtn) {
      sensMicBtn.textContent = isMicOn ? 'Tắt đo Micro' : 'Bật đo Micro';
      sensMicBtn.setAttribute('data-live', isMicOn ? 'true' : 'false');
    }
    const showingWelcome = state.turns.length === 0 && !isThinking;
    if (dom.welcomeHero) {
      dom.welcomeHero.hidden = !showingWelcome;
    }
    if (dom.starterPillsWrap) {
      dom.starterPillsWrap.hidden = !showingWelcome;
    }
    if (dom.streamWrap) {
      dom.streamWrap.classList.toggle('is-welcome', showingWelcome);
    }
    if (dom.workspace) {
      dom.workspace.setAttribute('data-empty', showingWelcome ? 'true' : 'false');
    }
    if (dom.activeThreadBar && !IS_KIOSK) {
      dom.activeThreadBar.hidden = showingWelcome || activeWorkspaceView !== 'dialogue';
    }
    if (dom.activeThreadTitle && !IS_KIOSK) {
      if (showingWelcome) {
        dom.activeThreadTitle.textContent = '';
      } else {
        const firstUser = (state.turns || []).find(function (t) { return t.role === 'user'; });
        dom.activeThreadTitle.textContent = (firstUser && firstUser.text ? firstUser.text : 'Phiên điều khiển Robot Lumi').slice(0, 72);
      }
    }
    if (dom.sidebarDirectoryBtn) {
      dom.sidebarDirectoryBtn.classList.toggle('is-active', state.activeDrawer === 'directory');
    }
    renderStateTruthfulHero(state);
    renderModeContextBar(state);

    if (dom.newReplyPill) {
      dom.newReplyPill.hidden = !state.hasUnreadReply;
    }
    if (dom.sessionMetaText) {
      const kPart = (IS_KIOSK && kioskRemainingSec !== null) ? ('Tự làm mới sau ' + kioskRemainingSec + ' giây') : 'Sẵn sàng';
      dom.sessionMetaText.textContent = kPart;
      dom.sessionMetaText.hidden = false;
    }

    const modeLabels = { qa: 'Hỏi đáp', pronounce: 'Phát âm', roleplay: 'Nhập vai', translate: 'Phiên dịch' };
    dom.modeButtons.forEach(function (btn) {
      const active = btn.getAttribute('data-mode') === state.activeMode;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
      btn.setAttribute('tabindex', active ? '0' : '-1');
    });
    if (dom.kioskModeBtn) {
      dom.kioskModeBtn.textContent = modeLabels[state.activeMode] || 'Hội thoại';
    }
    if (dom.composerModeLabel) {
      dom.composerModeLabel.textContent = modeLabels[state.activeMode] || 'Hỏi đáp';
    }
    dom.modeOptBtns.forEach(function (btn) {
      const active = btn.getAttribute('data-mode-opt') === state.activeMode;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
    });

    const cta = store.getPrimaryCtaAction();
    if (dom.primaryCtaBtn) {
      dom.primaryCtaBtn.textContent = cta.label;
      dom.primaryCtaBtn.disabled = cta.disabled;
      dom.primaryCtaBtn.setAttribute('data-cta-action', cta.action);
    }
  }

  /* ==========================================================================
     CONVERSATION STREAM RENDERER
     ========================================================================== */
  function matchDestinationInText(text) {
    const low = String(text || '').toLowerCase();
    for (let i = 0; i < navDestinations.length; i++) {
      const d = navDestinations[i];
      if (low.indexOf(String(d.name || '').toLowerCase()) !== -1) return d;
      const aliases = d.aliases || [];
      for (let j = 0; j < aliases.length; j++) {
        if (aliases[j] && low.indexOf(String(aliases[j]).toLowerCase()) !== -1) return d;
      }
    }
    return null;
  }

  const SOURCE_LABELS = {
    campus_kb: 'Tri thức HPC',
    campus_directory: 'Danh bạ HPC',
    robot_motion_control: 'Điều khiển 3D',
    sim3d_motion: 'Điều khiển 3D',
    sim3d_vision: 'Thị giác Robot',
    robot_vision: 'Thị giác Robot',
    robot_expression: 'Biểu cảm 3D',
    robot_smart_mode: 'Chế độ tự chủ',
    robot_capability: 'Năng lực Robot',
    offline_rules: 'Trợ lý Lumi',
    local_rules: 'Trợ lý Lumi',
    offline_persona: 'Trí tuệ Cục bộ',
    cognitive_persona_engine: 'Trí tuệ Cục bộ',
    offline_fallback: 'Trí tuệ Cục bộ',
    live_llm: 'AI Trực tuyến',
    cloud_llm: 'AI Trực tuyến',
    gemini: 'AI Trực tuyến',
    local_llm: 'AI Cục bộ',
    translate: 'Phiên dịch 5 ngôn ngữ',
    roleplay: 'Nhập vai thực hành',
    pronounce: 'Đánh giá phát âm',
    vision: 'Phân tích hình ảnh',
    cognitive_skills_engine: 'Trí tuệ Đa chiều',
    reminder_timer_engine: 'Hẹn giờ & Nhắc nhở',
    user_memory_store: 'Bộ nhớ Cá nhân',
    smart_converter_engine: 'Quy đổi & GPA',
    quiz_flashcard_engine: 'Đố vui & Từ vựng 5 ngôn ngữ',
    daily_briefing_engine: 'Bản tin Hôm nay',
    polyglot_tutor_engine: 'Gia sư 5 Ngôn ngữ',
    smart_task_manager: 'Danh sách Việc cần làm',
    study_streak_tracker: 'Thống kê Chuỗi Học tập',
    dev_and_life_skills: 'Trợ lý CNTT, Sức khỏe & Tài chính',
    dev_and_life_skills_engine: 'Trợ lý CNTT, Sức khỏe & Tài chính',
    personal_flashcard_store: 'Thẻ ghi nhớ thông minh',
    translator_coach_engine: 'Dịch 5 Ngôn ngữ, Ngữ pháp & Ôn thi',
    stem_robotics_engine: 'Khoa học STEM, Hóa học & Động học Robot',
    roleplay_scenario: 'Nhập vai 5 Ngôn ngữ',
    roleplay_llm: 'Nhập vai AI Trực tuyến',
    translate_offline_phrasebook: 'Phiên dịch 5 Ngôn ngữ',
    translate_llm: 'Phiên dịch AI Trực tuyến',
    embodied_routine_engine: 'Kịch bản Tự động',
    autonomous_mission_orchestrator: 'Điều phối Nhiệm vụ',
    live_interpreter_bridge: 'Cầu nối Phiên dịch 2 Chiều',
    instant_voice_learner: 'Tự học Tức thì',
    astar_path_planner: 'Thuật toán Đường đi A*',
    hybrid_rag_engine: 'Truy xuất Hybrid RAG',
    kinematics_digital_twin: 'Digital Twin Động học PID',
    robot_flight_recorder: 'Hộp Đen SHA-256',
    error: 'Thông báo'
  };

  function formatSourceLabel(src, modelName) {
    if (!src) return '';
    const key = String(src).toLowerCase().trim();
    if (key === 'live_llm' || key === 'cloud_llm' || key === 'local_llm') {
      const base = SOURCE_LABELS[key];
      return modelName ? (base + ' / ' + modelName) : base;
    }
    if (SOURCE_LABELS[key]) return SOURCE_LABELS[key];
    if (key.indexOf('media') !== -1 || key.indexOf('mp3') !== -1) return 'Nhạc MP3';
    if (key.indexOf('motion') !== -1 || key.indexOf('nav') !== -1 || key.indexOf('heritage') !== -1) return 'Điều khiển 3D';
    if (key.indexOf('vision') !== -1 || key.indexOf('lidar') !== -1 || key.indexOf('obstacle') !== -1) return 'Thị giác Robot';
    if (key.indexOf('expr') !== -1) return 'Biểu cảm 3D';
    if (key.indexOf('mode') !== -1) return 'Chế độ tự chủ';
    if (key.indexOf('cap') !== -1) return 'Năng lực Robot';
    if (key.indexOf('kb') !== -1 || key.indexOf('campus') !== -1) return 'Tri thức HPC';
    if (key.indexOf('temporal') !== -1 || key.indexOf('datetime') !== -1 || key.indexOf('clock') !== -1) return 'Lịch & Thời gian';
    if (key.indexOf('weather') !== -1) return 'Thời tiết';
    if (key.indexOf('math') !== -1 || key.indexOf('calc') !== -1 || key.indexOf('convert') !== -1) return 'Tính toán & Quy đổi';
    if (key.indexOf('reminder') !== -1 || key.indexOf('timer') !== -1) return 'Hẹn giờ & Nhắc nhở';
    if (key.indexOf('memory') !== -1) return 'Bộ nhớ Cá nhân';
    if (key.indexOf('quiz') !== -1 || key.indexOf('flashcard') !== -1) return 'Đố vui & Thẻ học';
    if (key.indexOf('tutor') !== -1 || key.indexOf('polyglot') !== -1 || key.indexOf('grammar') !== -1) return 'Gia sư 5 Ngôn ngữ';
    if (key.indexOf('stem') !== -1 || key.indexOf('chem') !== -1) return 'Khoa học & Kỹ thuật';
    if (key.indexOf('translate') !== -1) return 'Phiên dịch 5 Ngôn ngữ';
    if (key.indexOf('roleplay') !== -1) return 'Nhập vai 5 Ngôn ngữ';
    if (key.indexOf('wikipedia') !== -1 || key.indexOf('duckduckgo') !== -1 || key.indexOf('search') !== -1 || key.indexOf('knowledge_lookup') !== -1) return 'Tra cứu trực tuyến';
    if (key.indexOf('persona') !== -1 || key.indexOf('offline') !== -1 || key.indexOf('fallback') !== -1) return 'Trí tuệ Cục bộ';
    if (key.indexOf('conv') !== -1 || key.indexOf('inquiry') !== -1 || key.indexOf('chat') !== -1 || key.indexOf('smalltalk') !== -1 || key.indexOf('greet') !== -1) return 'Trợ lý Lumi';
    if (key.indexOf('llm') !== -1 || key.indexOf('ai') !== -1) return 'AI Trực tuyến';
    return 'Trợ lý Lumi';
  }

  function isExplicitSim3dAction(act) {
    if (!act || !act.dispatched) return false;
    const t = String(act.type || '').toLowerCase();
    return (
      t === 'nav_goal' ||
      t === 'move' ||
      t === 'expression' ||
      t === 'smart_mode' ||
      t === 'vision_scan' ||
      t === 'capability'
    );
  }

  function formatSim3dActionText(act) {
    if (!act || !act.dispatched) return '';
    if (act.type === 'nav_goal' && act.destination && act.destination.name) {
      return 'Robot 3D đang dẫn đường tới: ' + act.destination.name;
    }
    if (act.type === 'move' && act.action) {
      return 'Robot 3D đang thực thi di chuyển: ' + act.action;
    }
    if (act.type === 'expression' && act.expression) {
      const ek = String(act.expression).toUpperCase();
      return 'Khuôn mặt 3D đã chuyển biểu cảm: ' + (EXPR_VI_SHORT[ek] || act.expression);
    }
    if (act.type === 'smart_mode' && act.mode) {
      const mk = String(act.mode).toUpperCase();
      return 'Chế độ tự chủ 3D đang bật: ' + (MODE_VI_SHORT[mk] || act.mode);
    }
    if (act.type === 'capability' && act.name_vi) {
      return 'Đã kích hoạt năng lực Robot: ' + act.name_vi;
    }
    return 'Đã đồng bộ lệnh trực tiếp tới Robot Lumi 3D';
  }

  function formatStructuredReply(rawText) {
    const safe = escHtml(rawText || '');
    const lines = safe.split(/\r?\n/);
    let html = '';
    let listTag = '';

    const closeList = function () {
      if (listTag) {
        html += '</' + listTag + '>';
        listTag = '';
      }
    };

    const decorateInline = function (line) {
      return line
        .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`]+)`/g, '<span class="lumi-code-chip">$1</span>')
        .replace(/\b([A-Z]\d-\d{3})\b/g, '<span class="lumi-code-chip">$1</span>');
    };

    for (let i = 0; i < lines.length; i++) {
      const ln = lines[i].trim();
      if (!ln) {
        closeList();
        continue;
      }
      if (/^#{1,3}\s+/.test(ln)) {
        closeList();
        html += '<h4>' + decorateInline(ln.replace(/^#{1,3}\s+/, '')) + '</h4>';
      } else if (/^[-*]\s+/.test(ln)) {
        if (listTag !== 'ul') {
          closeList();
          html += '<ul>';
          listTag = 'ul';
        }
        html += '<li>' + decorateInline(ln.replace(/^[-*]\s+/, '')) + '</li>';
      } else if (/^\d+[.)]\s+/.test(ln)) {
        if (listTag !== 'ol') {
          closeList();
          html += '<ol>';
          listTag = 'ol';
        }
        html += '<li>' + decorateInline(ln.replace(/^\d+[.)]\s+/, '')) + '</li>';
      } else {
        closeList();
        html += '<p>' + decorateInline(ln) + '</p>';
      }
    }
    closeList();
    return html || '<p></p>';
  }

  function renderChatStream(state) {
    if (!dom.chatStream) return;
    const dict = store.getDict();
    const turns = state.turns || [];
    dom.chatStream.innerHTML = '';

    turns.forEach(function (turn, idx) {
      const isBot = turn.role === 'bot';
      const isLatest = idx === turns.length - 1;
      const article = document.createElement('article');
      article.className = 'lumi-turn ' + (isBot ? 'lumi-turn-bot' : 'lumi-turn-user') + (isLatest ? ' is-latest' : '');
      if (turn.source) {
        article.setAttribute('data-source', turn.source);
        if (isBot && /offline|fallback/i.test(String(turn.source))) {
          article.setAttribute('data-offline', 'true');
        }
        if (isBot && /error|security|blocked/i.test(String(turn.source))) {
          article.setAttribute('data-error', 'true');
        }
      }

      if (!isBot) {
        // User message block (pure plain text)
        const uHead = document.createElement('div');
        uHead.className = 'lumi-turn-header';
        uHead.innerHTML =
          '<span class="lumi-turn-header-left"><span class="lumi-turn-role-tag">Bạn</span></span>' +
          '<span>' + escHtml(turn.timestamp || '') + '</span>';
        article.appendChild(uHead);

        const body = document.createElement('div');
        body.className = 'lumi-turn-body';
        body.textContent = turn.text || '';
        article.appendChild(body);

        if (turn.imageDataUrl) {
          const img = document.createElement('img');
          img.className = 'lumi-turn-image';
          img.src = turn.imageDataUrl;
          img.alt = 'Ảnh gửi hỏi Lumi';
          article.appendChild(img);
        }

        dom.chatStream.appendChild(article);
        return;
      }

      // Tin nhắn phản hồi phát/điều khiển nhạc MP3: tối giản tuyệt đối, chỉ hiện đúng nội dung tin nhắn liên quan
      if (turn.isMediaTurn || String(turn.source || '').indexOf('media_') === 0) {
        article.classList.add('lumi-turn-minimal');
        const body = document.createElement('div');
        body.className = 'lumi-turn-body';
        body.innerHTML = formatStructuredReply(turn.text || '');
        article.appendChild(body);
        dom.chatStream.appendChild(article);
        return;
      }

      // Robot Lumi response block (pure plain Vietnamese)
      const bHead = document.createElement('div');
      bHead.className = 'lumi-turn-header';
      bHead.innerHTML =
        '<span class="lumi-turn-header-left">' +
          '<span class="lumi-status-dot" aria-hidden="true"></span>' +
          '<span class="lumi-turn-role-tag">Lumi</span>' +
        '</span>' +
        '<span>' + escHtml(turn.timestamp || '') + '</span>';
      article.appendChild(bHead);

      const body = document.createElement('div');
      body.className = 'lumi-turn-body';
      body.innerHTML = formatStructuredReply(turn.text || '');
      article.appendChild(body);

      // Chỉ hiển thị thẻ khi có lệnh 3D thật hoặc hỏi phòng học liên quan
      if (isExplicitSim3dAction(turn.sim3dAction)) {
        const card = document.createElement('button');
        card.type = 'button';
        card.className = 'lumi-artifact-card';
        card.innerHTML =
          '<span class="lumi-artifact-left">' +
            '<span class="lumi-artifact-icon" aria-hidden="true">3D</span>' +
            '<span class="lumi-artifact-info">' +
              '<span class="lumi-artifact-title">' + escHtml(formatSim3dActionText(turn.sim3dAction)) + '</span>' +
              '<span class="lumi-artifact-sub">Mô phỏng Robot 3D</span>' +
            '</span>' +
          '</span>' +
          (!IS_KIOSK ? '<span class="lumi-artifact-cta">Mở bảng 3D</span>' : '');
        if (!IS_KIOSK) {
          card.addEventListener('click', function () { setActiveWorkspaceView('robotics'); });
        }
        article.appendChild(card);
      } else if (turn.matchedRoom) {
        const roomCard = document.createElement('button');
        roomCard.type = 'button';
        roomCard.className = 'lumi-artifact-card';
        roomCard.innerHTML =
          '<span class="lumi-artifact-left">' +
            '<span class="lumi-artifact-icon" aria-hidden="true">Phòng</span>' +
            '<span class="lumi-artifact-info">' +
              '<span class="lumi-artifact-title">' + escHtml(turn.matchedRoom.name) + '</span>' +
              '<span class="lumi-artifact-sub">' + escHtml(dict.action_location) + '</span>' +
            '</span>' +
          '</span>' +
          '<span class="lumi-artifact-cta">Xem phòng</span>';
        roomCard.addEventListener('click', function () {
          lastMatchedRoomId = turn.matchedRoom.id;
          openDrawer('directory');
        });
        article.appendChild(roomCard);
      }

      // Footer actions
      const footer = document.createElement('div');
      footer.className = 'lumi-turn-footer';

      const actions = document.createElement('div');
      actions.className = 'lumi-turn-actions';

      const replayBtn = document.createElement('button');
      replayBtn.type = 'button';
      replayBtn.className = 'lumi-text-action';
      replayBtn.textContent = dict.action_replay;
      replayBtn.addEventListener('click', function () {
        const segs = turn.speechSegments && turn.speechSegments.length
          ? turn.speechSegments
          : [{ text: turn.spokenText || turn.text, lang: turn.lang || store.getState().activeLang }];
        fsm.speakSegments(segs, {
          lang: turn.lang || store.getState().activeLang,
          gender: voicePrefs.gender,
          style: voicePrefs.style
        });
      });
      actions.appendChild(replayBtn);

      const copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'lumi-text-action';
      copyBtn.textContent = 'Sao chép';
      copyBtn.addEventListener('click', function () {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(turn.text || '').then(function () {
            showToast('Đã sao chép câu trả lời vào bộ nhớ tạm.');
          }).catch(function () {});
        }
      });
      actions.appendChild(copyBtn);

      const reportBtn = document.createElement('button');
      reportBtn.type = 'button';
      reportBtn.className = 'lumi-text-action';
      reportBtn.textContent = dict.action_report;
      reportBtn.addEventListener('click', function () {
        flagTurnForTraining(turn);
      });
      actions.appendChild(reportBtn);

      footer.appendChild(actions);
      article.appendChild(footer);

      // Follow-up suggestion keys ONLY on latest bot turn
      if (isLatest && !isThinking && Array.isArray(turn.suggestions) && turn.suggestions.length) {
        const sugRow = document.createElement('div');
        sugRow.className = 'lumi-followups';
        turn.suggestions.slice(0, 3).forEach(function (sug) {
          const p = document.createElement('button');
          p.type = 'button';
          p.className = 'lumi-followup-btn';
          p.textContent = sug;
          p.addEventListener('click', function () {
            submitManualText(sug);
          });
          sugRow.appendChild(p);
        });
        article.appendChild(sugRow);
      }

      dom.chatStream.appendChild(article);
    });

    if (isThinking) {
      const skel = document.createElement('div');
      skel.className = 'lumi-thinking-card';
      skel.setAttribute('role', 'status');
      skel.innerHTML =
        '<span class="lumi-status-dot" aria-hidden="true"></span>' +
        '<span>Lumi đang suy nghĩ...</span>';
      dom.chatStream.appendChild(skel);
    }

    if (store.shouldAutoScroll() && dom.dialogueStage) {
      dom.dialogueStage.scrollTop = dom.dialogueStage.scrollHeight;
    }
  }

  async function flagTurnForTraining(turn) {
    const res = await apiJson('/api/training/review_queue', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        session_id: store.getState().sessionId,
        turn_id: turn.turnId || '',
        lang: turn.lang || store.getState().activeLang,
        user_text: turn.userQuestion || '',
        bot_reply: turn.text || '',
        reason: 'USER_REPORTED'
      })
    });
    if (res.ok) {
      showToast('Đã gửi phản hồi vào hàng đợi duyệt huấn luyện.');
    } else {
      showToast('Đã ghi nhận phản hồi lỗi để cải thiện độ chính xác.');
    }
  }

  /* ==========================================================================
     TURN SUBMISSION & SERVER INTERACTION
     ========================================================================== */
  function submitManualText(rawText) {
    const text = String(rawText || '').trim();
    const attached = store.getState().attachedImage;
    if (!text && !attached) return;
    if (store.getState().estopLocked) {
      showToast('Hệ thống đang khóa Dừng khẩn cấp (E-Stop).');
      return;
    }
    // Rapid double-submit debounce guard (#85)
    const nowSubmit = Date.now();
    if (!attached && text && text === lastManualSubmitText && (nowSubmit - lastManualSubmitMs) < 350) {
      return;
    }
    lastManualSubmitText = text;
    lastManualSubmitMs = nowSubmit;
    notifyParentActivity();
    if (dom.chatInput) dom.chatInput.value = '';
    store.setState({ hasUserTyped: false }, 'input');
    fsm.beginProcessingTurn(text || 'Mô tả hình ảnh này giúp tôi.', { source: 'manual' });
  }

  async function sendUserTurn(userText, opts) {
    const state = store.getState();
    const turnId = opts.turnId || ('turn_' + Date.now());
    const sessionId = opts.sessionId || state.sessionId;
    const explicitAttached = state.attachedImage || null;
    const liveCamFrame = !explicitAttached ? getActiveLiveCameraFrameDataUrl() : null;
    const liveDockCamOpen = Boolean(cameraStream && dom.cameraVideo && !dom.cameraVideo.hidden);
    const sensCamEl = document.getElementById('sensCamVideo');
    const liveSensCamOpen = Boolean(sensCamEl && !sensCamEl.hidden && sensCamEl.srcObject);
    let attachedImage = explicitAttached;
    if (!attachedImage && liveCamFrame) {
      const isMusicOrSysCmd = /(cảm ơn|cam on|bài trước|bai truoc|bài tiếp|bai tiep|phát tiếp|phat tiep|dừng nhạc|dung nhac|tắt nhạc|tat nhac|mở nhạc|mo nhac|phát nhạc|phat nhac)/i.test(userText);
      if ((liveDockCamOpen && !isMusicOrSysCmd) || (liveSensCamOpen && activeWorkspaceView === 'sensors' && !isMusicOrSysCmd) || looksLikeVisualPrompt(userText)) {
        attachedImage = liveCamFrame;
      }
    }

    // If user is in Pronounce mode and has a target drill, evaluate pronunciation cleanly
    if (state.activeMode === 'pronounce' && state.activeDrawer === 'pronounce' && window._activePronounceTarget) {
      evaluatePronunciation(window._activePronounceTarget, userText);
      fsm.setState('LISTENING');
      return;
    }

    isThinking = true;
    const nowStamp = new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
    store.addTurn({
      role: 'user',
      turnId: turnId,
      text: userText,
      lang: state.activeLang,
      timestamp: nowStamp,
      imageDataUrl: attachedImage || null
    });

    if (explicitAttached) {
      clearAttachedSnapshotOnly();
    }

    const endpoint = attachedImage ? '/api/vision/chat' : '/api/chat';
    const payload = {
      text: userText,
      session_id: sessionId,
      turn_id: turnId,
      lang: state.activeLang,
      mode: state.activeMode,
      gender: voicePrefs.gender,
      style: voicePrefs.style,
      speed: voicePrefs.speed,
      persona_style: aiPersonaStyle
    };
    if (mp3State.active || (dom.lumiMp3Audio && dom.lumiMp3Audio.src)) {
      payload.mp3_context = {
        active: Boolean(mp3State.active),
        playing: Boolean(dom.lumiMp3Audio && !dom.lumiMp3Audio.paused && !dom.lumiMp3Audio.ended),
        track_id: mp3State.currentTrackId || '',
        title: mp3State.currentTitle || '',
        artist: mp3State.lastArtist || '',
        query: mp3State.lastQuery || '',
        played_ids: mp3State.playedIds.slice(-12),
        played_titles: mp3State.playedTitles.slice(-8)
      };
    }
    if (state.activeMode === 'translate') {
      payload.translate_to = translateTargetLang;
      payload.support_lang = translateTargetLang;
    }
    if (state.activeMode === 'roleplay') {
      payload.scenario = roleplayScenario;
    }
    if (attachedImage) payload.image = attachedImage;

    try {
      let respOk = true;
      let respStatus = 200;
      let data = null;

      if (!attachedImage && window.LumiSSEModule && typeof window.LumiSSEModule.streamChat === 'function') {
        let streamEl = null;
        try {
          data = await window.LumiSSEModule.streamChat(payload, {
            url: '/api/chat/stream',
            signal: opts.signal,
            onChunk: function (ch) {
              if (!dom.chatStream || !ch || !ch.text) return;
              if (!streamEl) {
                const thinkEl = dom.chatStream.querySelector('.lumi-thinking-card');
                if (thinkEl) thinkEl.remove();
                streamEl = document.createElement('article');
                streamEl.className = 'lumi-turn lumi-turn-bot';
                streamEl.id = 'streamingBotPreview';
                streamEl.innerHTML =
                  '<div class="lumi-turn-head"><span class="lumi-turn-brand"><span class="lumi-status-dot is-safe" aria-hidden="true"></span><span class="lumi-turn-role-tag">Lumi</span></span><span class="lumi-mono">Streaming</span></div>' +
                  '<div class="lumi-turn-body is-streaming"></div>';
                dom.chatStream.appendChild(streamEl);
              }
              const bodyEl = streamEl.querySelector('.lumi-turn-body');
              if (bodyEl) bodyEl.innerHTML = formatStructuredReply(ch.text);
              if (dom.dialogueStage && store.shouldAutoScroll()) {
                dom.dialogueStage.scrollTop = dom.dialogueStage.scrollHeight;
              }
            }
          });
        } catch (streamErr) {
          if (streamErr && streamErr.name === 'AbortError') throw streamErr;
          if (streamErr && streamErr.status) {
            respOk = false;
            respStatus = streamErr.status;
            data = streamErr.data || { error: streamErr.message };
          } else {
            // Transparent fallback to standard /api/chat JSON endpoint
            const resp = await fetch(endpoint, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify(payload),
              signal: opts.signal
            });
            respOk = resp.ok;
            respStatus = resp.status;
            data = await resp.json();
          }
        } finally {
          if (streamEl && streamEl.parentNode) streamEl.parentNode.removeChild(streamEl);
        }
      } else {
        const resp = await fetch(endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
          signal: opts.signal
        });
        respOk = resp.ok;
        respStatus = resp.status;
        data = await resp.json();
      }

      if (!fsm.isTurnCurrent(sessionId, turnId)) {
        isThinking = false;
        renderChatStream(store.getState());
        return;
      }

      isThinking = false;
      if (!respOk) {
        const errMsg = (data && data.error && (data.error.message || data.error)) || ('Máy chủ tạm bận (mã ' + respStatus + '), vui lòng thử lại sau giây lát.');
        store.addTurn({
          role: 'bot',
          turnId: turnId,
          userQuestion: userText,
          text: errMsg,
          lang: state.activeLang,
          source: 'error'
        });
        fsm.playEarcon('error');
        fsm.setState('LISTENING');
        return;
      }

      const replyText = data.display_text || data.reply || data.text || '';
      const detectedLang = data.detected_lang || data.language || state.activeLang;
      const mediaAction = data.action || data.action_data || null;
      const isMediaTurn = Boolean(
        (mediaAction && (
          mediaAction.type === 'OPEN_MEDIA' ||
          mediaAction.type === 'STOP_MEDIA' ||
          mediaAction.type === 'RESUME_MEDIA' ||
          mediaAction.player_mode === 'mp3_bar'
        )) ||
        String(data.intent || '').indexOf('media_') === 0 ||
        String(data.source || '').indexOf('media_') === 0
      );
      const isLocationQuery = /(ở đâu|o dau|tầng mấy|tang may|chỉ đường|chi duong|đường đến|duong den|phòng |phong |tòa |toa |thư viện|thu vien|canteen|nhà ăn|nha an|where is|room|campus|hpc|a2-|b1-|c1-)/i.test(userText)
        || /campus|kb|direction/i.test(String(data.source || ''));
      const matchedRoom = (state.activeMode === 'qa' && !isMediaTurn && isLocationQuery)
        ? matchDestinationInText(userText + ' ' + replyText)
        : null;
      const visibleSim3d = (!isMediaTurn && isExplicitSim3dAction(data.sim3d_action)) ? data.sim3d_action : null;

      if (state.activeMode === 'qa' && detectedLang && detectedLang !== state.activeLang) {
        store.setState({ activeLang: detectedLang }, 'lang_auto');
        fsm.setLanguage(detectedLang);
        renderI18n();
      }

      store.addTurn({
        role: 'bot',
        turnId: turnId,
        userQuestion: userText,
        text: replyText,
        spokenText: data.spoken_text || replyText,
        speechSegments: data.speech_segments || [],
        suggestions: isMediaTurn ? [] : (Array.isArray(data.suggestions) ? data.suggestions : []),
        lang: detectedLang,
        source: data.source || 'offline_rules',
        model: data.model || '',
        latencyMs: data.latency_ms,
        timestamp: new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }),
        sim3dAction: visibleSim3d,
        matchedRoom: matchedRoom,
        isMediaTurn: isMediaTurn
      });
      saveCurrentSessionToHistory();

      const sensResBox = document.getElementById('sensCamResult');
      const sensVisMeta = document.getElementById('sensVisionMetaVal');
      const cvTelem = data.cv_telemetry || (data.vision && data.vision.telemetry) || null;
      if (sensVisMeta && cvTelem) {
        const pCount = Number(cvTelem.people_count || cvTelem.entity_count || 0);
        sensVisMeta.innerHTML =
          '<span>Camera trực tiếp · ' + escapeHtml(String(cvTelem.resolution || '640x360')) + '</span>' +
          '<span>OpenCV: ' + pCount + ' người · ' + escapeHtml(String(cvTelem.brightness || 0)) + '/255</span>';
      }
      if (sensResBox && !IS_KIOSK && (activeWorkspaceView === 'sensors' || data.vision || cvTelem)) {
        sensResBox.hidden = false;
        sensResBox.textContent = replyText;
      }
      if (!IS_KIOSK && activeWorkspaceView !== 'dialogue' && replyText) {
        showToast('Lumi: ' + replyText.slice(0, 140));
      }

      if (visibleSim3d) {
        if (visibleSim3d.type === 'nav_goal' && visibleSim3d.destination) {
          showToast('Robot 3D: Đang dẫn đường tới ' + visibleSim3d.destination.name);
        } else if (visibleSim3d.type === 'move') {
          showToast('Robot 3D: Đang thực thi lệnh ' + visibleSim3d.action);
        } else if (visibleSim3d.type === 'expression') {
          showToast('Mặt Robot 3D: Biểu cảm ' + visibleSim3d.expression);
        } else if (visibleSim3d.type === 'smart_mode') {
          showToast('Chế độ thông minh 3D: ' + visibleSim3d.mode);
        }
      }

      // LUMI Hyper-Core v11.0: Execute Routine Actions & Affective Synesthesia Sync
      if (Array.isArray(data.routine_actions) && data.routine_actions.length) {
        executeRoutineActions(data.routine_actions);
      }
      if (data.synesthesia && typeof data.synesthesia === 'object') {
        applySynesthesiaSync(data.synesthesia);
      }
      if (!IS_KIOSK) {
        const sigPane = document.querySelector('[data-subpane="signature"]');
        if (sigPane && !sigPane.hidden) {
          refreshSignaturePanel();
        }
      }

      const pendingMp3 = prepareMp3Action(mediaAction);

      const segs = Array.isArray(data.speech_segments) && data.speech_segments.length
        ? data.speech_segments
        : [{ text: data.spoken_text || replyText, lang: detectedLang }];

      duckMp3ForSpeech(true);
      try {
        await fsm.speakSegments(segs, {
          lang: detectedLang,
          gender: voicePrefs.gender || data.gender || '',
          style: voicePrefs.style || data.style || ''
        });
      } finally {
        duckMp3ForSpeech(false);
      }

      if (pendingMp3) {
        await finalizeMp3Action(pendingMp3);
      }
    } catch (err) {
      isThinking = false;
      if (err && err.name === 'AbortError') {
        renderChatStream(store.getState());
        return;
      }
      if (!fsm.isTurnCurrent(sessionId, turnId)) return;
      store.addTurn({
        role: 'bot',
        turnId: turnId,
        userQuestion: userText,
        text: 'Không thể kết nối tới máy chủ xử lý. Vui lòng thử lại sau giây lát.',
        lang: state.activeLang,
        source: 'offline_fallback'
      });
      fsm.playEarcon('error');
      fsm.setState('LISTENING');
    }
  }

  /* ==========================================================================
     CONDITIONAL LIVE MEDIA DOCK (ZERO EMPTY CAMERA PLACEHOLDERS)
     ========================================================================== */
  function looksLikeVisualPrompt(text) {
    const raw = String(text || '').toLowerCase();
    if (!raw) return false;
    if (/(cảm ơn|cam on|bài trước|bai truoc|bài tiếp|bai tiep|dừng lại|dung lai|mở nhạc|mo nhac|phát nhạc|phat nhac)/i.test(raw)) {
      return false;
    }
    return /(camera|qua cam|trong cam|trước cam|truoc cam|máy ảnh|may anh|ống kính|ong kinh|mấy người|may nguoi|bao nhiêu người|bao nhieu nguoi|đếm người|dem nguoi|đếm|có mấy|co may|có người|co nguoi|có ai|co ai|thấy ai|thay ai|nhìn thấy|nhin thay|trông thấy|trong thay|nhìn xem|nhin xem|bạn thấy|ban thay|em thấy|em thay|lumi thấy|thấy gì|thay gi|ai đây|ai day|ai đang|ai dang|khuôn mặt|khuon mat|gương mặt|guong mat|nhận diện|nhan dien|trước mặt|truoc mat|trong phòng|trong phong|trong ảnh|trong anh|trong hình|trong hinh|mấy ngón|may ngon|ngón tay|ngon tay|cái này|cai nay|cái gì|cai gi|trên tay|tren tay|màu gì|mau gi|mặc gì|mac gi|áo gì|ao gi|đang làm gì|dang lam gi|đọc chữ|doc chu|chữ gì|chu gi|cự ly|cu ly|khoảng cách|khoang cach|how many people|who is|what is this|what do you see|can you see|look at)/i.test(raw);
  }

  function grabLiveVideoFrameDataUrl(videoEl) {
    if (!videoEl || videoEl.hidden || !videoEl.srcObject) return null;
    const tracks = typeof videoEl.srcObject.getVideoTracks === 'function' ? videoEl.srcObject.getVideoTracks() : [];
    const hasLiveTrack = tracks.some(function (t) { return t && t.readyState === 'live' && t.enabled !== false; });
    if (!hasLiveTrack || videoEl.readyState < 2) return null;
    const vw = videoEl.videoWidth || 640;
    const vh = videoEl.videoHeight || 480;
    if (!vw || !vh) return null;
    const maxW = 960;
    const scale = vw > maxW ? (maxW / vw) : 1;
    const w = Math.max(160, Math.round(vw * scale));
    const h = Math.max(120, Math.round(vh * scale));
    const offscreen = document.createElement('canvas');
    offscreen.width = w;
    offscreen.height = h;
    const ctx = offscreen.getContext('2d');
    if (!ctx) return null;
    ctx.drawImage(videoEl, 0, 0, w, h);
    return offscreen.toDataURL('image/jpeg', 0.85);
  }

  function getActiveLiveCameraFrameDataUrl() {
    return (
      grabLiveVideoFrameDataUrl(dom.cameraVideo) ||
      grabLiveVideoFrameDataUrl(document.getElementById('sensCamVideo'))
    );
  }

  function clearAttachedSnapshotOnly() {
    if (dom.attachedImageThumb) {
      dom.attachedImageThumb.src = '';
      dom.attachedImageThumb.hidden = true;
    }
    if (cameraStream && dom.cameraVideo) {
      dom.cameraVideo.hidden = false;
      if (dom.captureFrameBtn) dom.captureFrameBtn.hidden = false;
      if (dom.mediaDockLabel) dom.mediaDockLabel.textContent = 'Camera trực tiếp đang hoạt động';
      if (dom.mediaDockSub) dom.mediaDockSub.textContent = 'Hỏi trực tiếp hoặc nhấn Chụp ảnh để phân tích khung hình';
      if (dom.liveMediaDock) dom.liveMediaDock.hidden = false;
      store.setState({ attachedImage: null, cameraActive: true }, 'media');
    } else {
      clearAttachedMedia();
    }
  }

  function clearAttachedMedia() {
    if (cameraStream) {
      cameraStream.getTracks().forEach(function (t) { t.stop(); });
      cameraStream = null;
    }
    if (dom.cameraVideo) {
      dom.cameraVideo.srcObject = null;
      dom.cameraVideo.hidden = true;
    }
    if (dom.attachedImageThumb) {
      dom.attachedImageThumb.src = '';
      dom.attachedImageThumb.hidden = true;
    }
    if (dom.captureFrameBtn) dom.captureFrameBtn.hidden = true;
    if (dom.liveMediaDock) dom.liveMediaDock.hidden = true;
    store.setState({ attachedImage: null, cameraActive: false }, 'media');
  }

  async function toggleCameraStream() {
    if (cameraStream) {
      clearAttachedMedia();
      return;
    }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      showToast('Thiết bị không hỗ trợ truy cập camera trình duyệt.');
      return;
    }
    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      dom.cameraVideo.srcObject = cameraStream;
      dom.cameraVideo.hidden = false;
      try { await dom.cameraVideo.play(); } catch (_e) {}
      dom.attachedImageThumb.hidden = true;
      dom.captureFrameBtn.hidden = false;
      dom.mediaDockLabel.textContent = 'Camera trực tiếp đang hoạt động';
      dom.mediaDockSub.textContent = 'Hỏi trực tiếp (VD: có mấy người?) — Lumi sẽ tự chụp từ Camera';
      dom.liveMediaDock.hidden = false;
      store.setState({ cameraActive: true }, 'media');
    } catch (_e) {
      showToast('Không thể mở camera phần cứng (chưa cấp quyền hoặc không có thiết bị).');
    }
  }

  function captureCameraFrame() {
    if (!dom.cameraVideo || !cameraStream) return;
    const w = dom.cameraVideo.videoWidth || 640;
    const h = dom.cameraVideo.videoHeight || 480;
    const offscreen = document.createElement('canvas');
    offscreen.width = w;
    offscreen.height = h;
    const ctx = offscreen.getContext('2d');
    ctx.drawImage(dom.cameraVideo, 0, 0, w, h);
    const dataUrl = offscreen.toDataURL('image/jpeg', 0.82);

    // Stop camera immediately after capture
    cameraStream.getTracks().forEach(function (t) { t.stop(); });
    cameraStream = null;
    dom.cameraVideo.srcObject = null;
    dom.cameraVideo.hidden = true;
    dom.captureFrameBtn.hidden = true;

    dom.attachedImageThumb.src = dataUrl;
    dom.attachedImageThumb.hidden = false;
    dom.mediaDockLabel.textContent = 'Đã chụp khung hình camera';
    dom.mediaDockSub.textContent = 'Nhập câu hỏi hoặc nói trực tiếp để phân tích ảnh';
    dom.liveMediaDock.hidden = false;
    store.setState({ attachedImage: dataUrl, cameraActive: false }, 'media');
  }

  /* ==========================================================================
     CONTEXTUAL SLIDE-OVER DRAWER (DIRECTORY / PRONUNCIATION / HISTORY)
     Note: 3D Control uses the pure Full-Canvas Gazebo Fortress 3D Studio view.
     ========================================================================== */
  function closeDrawer() {
    if (dom.drawer) {
      dom.drawer.hidden = true;
      dom.drawer.setAttribute('data-open', 'false');
    }
    if (dom.drawerBackdrop) dom.drawerBackdrop.hidden = true;
    window._activePronounceTarget = null;
    store.setState({ activeDrawer: null }, 'drawer');
  }

  async function openDrawer(kind) {
    if (kind === 'sim3d') {
      closeDrawer();
      setActiveWorkspaceView('robotics');
      return;
    }
    if (kind === 'directory' && !IS_KIOSK) {
      closeDrawer();
      setActiveWorkspaceView('directory');
      return;
    }
    if (kind === 'history' && !IS_KIOSK) {
      closeDrawer();
      setActiveWorkspaceView('activity');
      const sessTab = document.querySelector('[data-subtab-group="activity"] [data-subtab="sessions"]');
      if (sessTab) sessTab.click();
      return;
    }
    if (!dom.drawer || !dom.drawerBody) return;
    store.setState({ activeDrawer: kind }, 'drawer');
    dom.drawer.hidden = false;
    dom.drawer.setAttribute('data-open', 'true');
    if (dom.drawerBackdrop) dom.drawerBackdrop.hidden = false;
    if (kind === 'directory') {
      if (dom.drawerBadge) dom.drawerBadge.textContent = 'Danh bạ';
      dom.drawerTitle.textContent = 'Danh bạ phòng ban';
      await renderDirectoryDrawer();
    } else if (kind === 'pronounce') {
      if (dom.drawerBadge) dom.drawerBadge.textContent = 'Phát âm';
      dom.drawerTitle.textContent = 'Luyện phát âm chuẩn quốc tế';
      await renderPronounceDrawer();
    } else if (kind === 'history') {
      if (dom.drawerBadge) dom.drawerBadge.textContent = 'Lịch sử';
      dom.drawerTitle.textContent = 'Lịch sử trò chuyện';
      renderHistoryDrawer();
    }
  }

  const EXPR_VI_SHORT = {
    NEUTRAL: 'Bình thường',
    HAPPY: 'Vui vẻ',
    EXCITED: 'Hào hứng',
    GREETING: 'Chào đón',
    LISTENING: 'Lắng nghe',
    THINKING: 'Suy nghĩ',
    SPEAKING: 'Giao tiếp',
    SURPRISED: 'Ngạc nhiên',
    CURIOUS: 'Tò mò',
    WINK: 'Nháy mắt',
    LOVE: 'Thân thiện',
    SHY: 'Ngại ngùng',
    SAD: 'Đồng cảm',
    ANGRY: 'Nghiêm nghị',
    SLEEPY: 'Nghỉ ngơi',
    ALERT: 'Cảnh giác',
    PROUD: 'Tự hào',
    DANCING: 'Nhảy múa'
  };

  const MODE_VI_SHORT = {
    CONCIERGE_GREET: 'Lễ tân',
    SMART_EXPLORE: 'Thám hiểm',
    GUIDED_TOUR: 'Hướng dẫn tour',
    FOLLOW_PERSON: 'Đi theo khách',
    SECURITY_PATROL: 'An ninh',
    OBSTACLE_SHIELD: 'Khiên an toàn',
    ECO_STANDBY: 'Tiết kiệm pin',
    SHOWCASE_DEMO: 'Trình diễn'
  };

  function updateSidebarRobotCard(d) {
    if (IS_KIOSK || !d) return;
    const running = Boolean(d.running);
    const liveVal = running ? 'true' : 'false';
    const tel = d.telemetry || null;

    if (dom.sim3dDrawerBtn) dom.sim3dDrawerBtn.setAttribute('data-live', liveVal);
    if (dom.sidebarOpen3dBtn) dom.sidebarOpen3dBtn.setAttribute('data-live', liveVal);
    if (dom.sidebarSim3dBadge) dom.sidebarSim3dBadge.setAttribute('data-live', liveVal);
    if (dom.sidebarSim3dText) {
      dom.sidebarSim3dText.textContent = running ? 'Bật' : 'Chờ';
    }
    if (dom.sidebarCamImg && dom.sidebarVisorPanel) {
      if (running && d.camera_available) {
        dom.sidebarCamImg.onerror = function () {
          dom.sidebarCamImg.hidden = true;
          dom.sidebarVisorPanel.hidden = false;
        };
        dom.sidebarCamImg.src = '/api/robot/sim3d/camera.jpg?t=' + Date.now();
        dom.sidebarCamImg.hidden = false;
        dom.sidebarVisorPanel.hidden = true;
      } else {
        dom.sidebarCamImg.hidden = true;
        dom.sidebarVisorPanel.hidden = false;
      }
    }
    if (tel) {
      const exKey = String(tel.expression || 'NEUTRAL').toUpperCase();
      const mdKey = String(tel.smart_mode || 'CONCIERGE_GREET').toUpperCase();
      if (dom.sidebarExprVal) dom.sidebarExprVal.textContent = EXPR_VI_SHORT[exKey] || 'Thân thiện';
      if (dom.sidebarModeVal) dom.sidebarModeVal.textContent = MODE_VI_SHORT[mdKey] || 'Lễ tân';
      if (dom.sidebarObstacleVal) {
        const frontM = tel.front_min !== undefined && tel.front_min !== null ? (tel.front_min + ' m') : '';
        const alertMap = { SAFE: 'An toàn', CAUTION: 'Chú ý', DANGER: 'Rất gần' };
        const al = alertMap[String(tel.obstacle_alert || 'SAFE').toUpperCase()] || 'An toàn';
        dom.sidebarObstacleVal.textContent = frontM ? (al + ' (' + frontM + ')') : al;
      }
      if (dom.sidebarLidarBars) {
        const toLvl = function (v) {
          const n = Number(v);
          if (!isFinite(n)) return 'safe';
          return n < 0.65 ? 'danger' : (n < 1.25 ? 'warn' : 'safe');
        };
        const vals = [tel.left_min, tel.left_min, tel.front_min, tel.right_min, tel.right_min];
        Array.from(dom.sidebarLidarBars.children).forEach(function (bar, i) {
          bar.setAttribute('data-level', toLvl(vals[i]));
        });
      }
    } else if (dom.sidebarObstacleVal && !running) {
      dom.sidebarObstacleVal.textContent = 'Sẵn sàng';
      if (dom.sidebarLidarBars) {
        Array.from(dom.sidebarLidarBars.children).forEach(function (bar) {
          bar.setAttribute('data-level', 'safe');
        });
      }
    }
  }

  async function pollSidebarRobotStatus() {
    if (IS_KIOSK) return;
    try {
      const res = await apiJson('/api/robot/sim3d/status');
      if (res.ok && res.data) {
        updateSidebarRobotCard(res.data);
      }
    } catch (_e) {}
  }

  async function loadNavDestinations() {
    const res = await apiJson('/api/robot/nav_destinations');
    if (res.ok && Array.isArray(res.data.destinations)) {
      navDestinations = res.data.destinations;
    }
  }

  async function renderDirectoryDrawer() {
    if (!navDestinations.length) await loadNavDestinations();
    const lang = store.getState().activeLang;
    dom.drawerBody.innerHTML =
      '<div class="lumi-field">' +
        '<label for="dirSearchInput">Tìm kiếm phòng ban hoặc tòa nhà</label>' +
        '<input type="search" id="dirSearchInput" placeholder="Ví dụ: Thư viện, A2-102, Canteen...">' +
      '</div>' +
      '<div id="dirCardsList" style="display:flex;flex-direction:column;gap:10px;"></div>';

    const listEl = document.getElementById('dirCardsList');
    const searchEl = document.getElementById('dirSearchInput');

    function drawList(filterText) {
      const q = String(filterText || '').trim().toLowerCase();
      listEl.innerHTML = '';
      const filtered = navDestinations.filter(function (d) {
        if (!q) return true;
        const hay = (d.name + ' ' + d.building + ' ' + d.desc + ' ' + (d.aliases || []).join(' ')).toLowerCase();
        return hay.indexOf(q) !== -1;
      });
      if (!filtered.length) {
        listEl.innerHTML = '<div class="lumi-notice">Không tìm thấy phòng ban phù hợp.</div>';
        return;
      }
      filtered.forEach(function (d) {
        const card = document.createElement('div');
        card.className = 'lumi-dir-card' + (lastMatchedRoomId === d.id ? ' is-highlighted' : '');
        const descText = (d.translations && d.translations[lang]) || d.desc || '';
        card.innerHTML =
          '<div class="lumi-dir-name">' + escHtml(d.name) + '</div>' +
          '<div class="lumi-dir-meta">' + escHtml(d.building) + '</div>' +
          '<div class="lumi-dir-meta">Giờ làm việc: ' + escHtml(d.hours || '07:30 - 17:00') + '</div>' +
          '<div style="font-size:13px;margin-top:4px;">' + escHtml(descText) + '</div>';

        const acts = document.createElement('div');
        acts.className = 'lumi-dir-actions';
        const askBtn = document.createElement('button');
        askBtn.type = 'button';
        askBtn.className = 'lumi-btn lumi-btn-sm';
        askBtn.textContent = 'Hỏi chi tiết';
        askBtn.addEventListener('click', function () {
          closeDrawer();
          submitManualText(d.name + ' ở đâu và mở cửa giờ nào?');
        });
        acts.appendChild(askBtn);

        if (!IS_KIOSK) {
          const navBtn = document.createElement('button');
          navBtn.type = 'button';
          navBtn.className = 'lumi-btn lumi-btn-sm lumi-btn-ghost';
          navBtn.textContent = 'Dẫn đường 3D';
          navBtn.addEventListener('click', async function () {
            const res = await apiJson('/api/robot/move', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ action: 'nav_goal', id: d.id, name: d.name, x: d.x, y: d.y })
            });
            closeDrawer();
            if (res && res.ok) {
              showToast(res.data && res.data.dispatched
                ? ('Đã gửi lệnh dẫn đường Gazebo 3D tới: ' + d.name)
                : ('Đã ghi nhận điểm đến ' + d.name + ' trên bản đồ 3D.'));
              setActiveWorkspaceView('robotics');
            }
          });
          acts.appendChild(navBtn);
        }

        card.appendChild(acts);
        listEl.appendChild(card);
      });
    }

    searchEl.addEventListener('input', function () { drawList(searchEl.value); });
    drawList('');
  }

  async function renderPronounceDrawer() {
    const lang = store.getState().activeLang === 'vi' ? 'en' : store.getState().activeLang;
    const res = await apiJson('/api/pedagogy/drills?lang=' + encodeURIComponent(lang));
    drillsCache = (res.ok && Array.isArray(res.data.drills)) ? res.data.drills : [
      { id: 1, target_text: 'Where is the Central Library located?', phonetic_guide: '/weər ɪz ðə ˈsentrəl ˈlaɪbrəri/' },
      { id: 2, target_text: 'Could you guide me to Academic Affairs room A2-102?', phonetic_guide: '/kʊd juː ɡaɪd miː/' }
    ];
    const current = drillsCache[0];
    window._activePronounceTarget = current.target_text || current.text;

    dom.drawerBody.innerHTML =
      '<div class="lumi-card">' +
        '<div class="lumi-kpi-label">CÂU MẪU CẦN ĐỌC</div>' +
        '<div id="pronounceTargetText" style="font-size:17px;font-weight:700;margin:6px 0;">' + escHtml(window._activePronounceTarget) + '</div>' +
        '<div class="lumi-mono" style="font-size:12px;color:var(--text-muted);">' + escHtml(current.phonetic_guide || '') + '</div>' +
        '<div style="display:flex;gap:8px;margin-top:10px;">' +
          '<button type="button" id="listenSampleBtn" class="lumi-btn lumi-btn-sm">Nghe mẫu</button>' +
          '<button type="button" id="nextDrillBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Đổi câu khác</button>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-field">' +
        '<label for="pronounceSpokenInput">Câu bạn vừa đọc (hoặc nói trực tiếp vào micro)</label>' +
        '<input type="text" id="pronounceSpokenInput" placeholder="Nhập hoặc đọc thành tiếng câu mẫu trên...">' +
        '<button type="button" id="evalPronounceBtn" class="lumi-btn lumi-btn-sm" style="margin-top:6px;">Chấm điểm phát âm</button>' +
      '</div>' +
      '<div id="pronounceResultBox"></div>';

    let drillIdx = 0;
    document.getElementById('listenSampleBtn').addEventListener('click', function () {
      fsm.speakSegments([{ text: window._activePronounceTarget, lang: lang }], { lang: lang });
    });
    document.getElementById('nextDrillBtn').addEventListener('click', function () {
      drillIdx = (drillIdx + 1) % drillsCache.length;
      const d = drillsCache[drillIdx];
      window._activePronounceTarget = d.target_text || d.text;
      document.getElementById('pronounceTargetText').textContent = window._activePronounceTarget;
    });
    document.getElementById('evalPronounceBtn').addEventListener('click', function () {
      const spoken = document.getElementById('pronounceSpokenInput').value.trim();
      if (spoken) evaluatePronunciation(window._activePronounceTarget, spoken, lang);
    });
  }

  async function evaluatePronunciation(targetText, spokenText, lang) {
    const res = await apiJson('/api/pronunciation/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        target_text: targetText,
        spoken_text: spokenText,
        lang: lang || store.getState().activeLang
      })
    });
    const box = document.getElementById('pronounceResultBox');
    if (!box) return;
    if (!res.ok) {
      box.innerHTML = '<div class="lumi-notice lumi-notice-danger">Không thể chấm điểm phát âm lúc này.</div>';
      return;
    }
    const score = res.data.accuracy_score ?? res.data.score ?? res.data.overall_score ?? 0;
    const targetWords = String(targetText).split(/\s+/);
    const spokenSet = new Set(String(spokenText).toLowerCase().replace(/[^\p{L}\p{N}\s]/gu, '').split(/\s+/));
    const diffHtml = targetWords.map(function (w) {
      const clean = w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');
      const ok = spokenSet.has(clean);
      return '<span class="' + (ok ? 'lumi-word-ok' : 'lumi-word-err') + '">' + escHtml(w) + '</span>';
    }).join(' ');

    box.innerHTML =
      '<div class="lumi-card">' +
        '<div class="lumi-kpi-label">ĐIỂM CHÍNH XÁC PHÁT ÂM</div>' +
        '<div class="lumi-kpi-value">' + escHtml(score) + ' / 100</div>' +
        '<div style="font-size:12px;color:var(--text-muted);margin-top:4px;">Gạch liền: Đúng | Gạch đứt: Cần đọc rõ hơn</div>' +
        '<div class="lumi-word-diff">' + diffHtml + '</div>' +
      '</div>';
  }

  /* ==========================================================================
     SESSION RESET & E-STOP SAFETY
     ========================================================================== */
  async function resetSession(silent) {
    if (!IS_KIOSK) saveCurrentSessionToHistory();
    fsm.abortActiveTurn('session_reset');
    fsm.stopAudioPlayback();
    clearAttachedMedia();
    isThinking = false;
    const res = await apiJson('/api/session/reset', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: store.getState().sessionId })
    });
    const newId = (res.ok && res.data.new_session_id) || ('sess_' + Date.now());
    store.clearTurns(newId);
    fsm.setSessionId(newId);
    if (!store.getState().estopLocked && fsm.state !== 'PAUSED_MANUAL') {
      fsm.setState('LISTENING');
      fsm._ensureListeningStarted();
    }
    renderSessionHistory();
    if (!silent) showToast('Đã làm sạch dữ liệu và mở phiên hội thoại mới.');
  }

  async function triggerEstop() {
    fsm.setEstopLocked(true);
    store.setState({ estopLocked: true }, 'estop');
    await apiJson('/api/robot/estop', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source: IS_KIOSK ? 'kiosk_ui' : 'desktop_ui', reason: 'Người vận hành bấm Dừng khẩn cấp' })
    });
    showToast('ĐÃ KÍCH HOẠT KHÓA DỪNG KHẨN CẤP (E-STOP).');
  }

  async function unlockEstop() {
    if (!adminToken) {
      openConfigModal('diagnostics');
      showToast('Vui lòng nhập mã xác thực quản trị để mở khóa an toàn.');
      return;
    }
    const res = await apiJson('/api/robot/estop/unlock', {
      method: 'POST',
      headers: adminHeaders(),
      body: JSON.stringify({ confirm_hardware_clear: true })
    });
    if (res.ok) {
      store.setState({ estopLocked: false }, 'estop');
      fsm.setEstopLocked(false);
      showToast('Đã mở khóa an toàn E-Stop thành công.');
    } else {
      showToast('Mở khóa thất bại: cần mã xác thực quản trị hợp lệ.');
    }
  }

  /* ==========================================================================
     LEFT-RAIL 2-COLUMN ADMIN MODAL (6 PANELS - 1 PANEL SHOWN AT A TIME)
     ========================================================================== */
  function syncAdminAuthUi(customState) {
    if (dom.adminAuthBadge) {
      if (customState === 'checking') {
        dom.adminAuthBadge.className = 'lumi-tag';
        dom.adminAuthBadge.textContent = 'Đang kiểm tra';
      } else if (customState === 'invalid') {
        dom.adminAuthBadge.className = 'lumi-tag lumi-tag-danger';
        dom.adminAuthBadge.textContent = 'Sai mã xác thực';
      } else if (adminVerified) {
        dom.adminAuthBadge.className = 'lumi-tag lumi-tag-safe';
        dom.adminAuthBadge.textContent = 'Đã xác thực';
      } else {
        dom.adminAuthBadge.className = 'lumi-tag lumi-tag-warn';
        dom.adminAuthBadge.textContent = 'Chưa xác thực';
      }
    }
    if (dom.adminTokenInput) {
      dom.adminTokenInput.hidden = adminVerified;
      if (!adminVerified && adminToken && !dom.adminTokenInput.value) {
        dom.adminTokenInput.value = adminToken;
      }
    }
    if (dom.toggleAdminTokenBtn) dom.toggleAdminTokenBtn.hidden = adminVerified;
    if (dom.verifyTokenBtn) dom.verifyTokenBtn.hidden = adminVerified;
    if (dom.logoutAdminTokenBtn) dom.logoutAdminTokenBtn.hidden = !adminVerified;
  }

  async function verifyAdminTokenNow(silent, overrideToken, rememberBrowser) {
    const raw = (overrideToken !== undefined)
      ? String(overrideToken || '').trim()
      : ((dom.adminTokenInput && !dom.adminTokenInput.hidden ? dom.adminTokenInput.value : adminToken) || '').trim();
    adminToken = raw;
    if (!adminToken) {
      adminVerified = false;
      syncAdminAuthUi();
      if (!silent) showToast('Vui lòng nhập mã xác thực quản trị.');
      return { ok: false, message: 'Vui lòng nhập mã xác thực quản trị.' };
    }
    syncAdminAuthUi('checking');
    if (dom.verifyTokenBtn) dom.verifyTokenBtn.disabled = true;
    const r = await apiJson('/api/autonomous/status', { headers: adminHeaders() });
    if (dom.verifyTokenBtn) dom.verifyTokenBtn.disabled = false;
    adminVerified = Boolean(r.ok);
    if (r.ok) {
      sessionStorage.setItem('lumi_admin_token', adminToken);
      const shouldRemember = (rememberBrowser === true) || (rememberBrowser === undefined && Boolean(localStorage.getItem('lumi_admin_token')));
      if (shouldRemember) {
        localStorage.setItem('lumi_admin_token', adminToken);
      } else if (rememberBrowser === false) {
        localStorage.removeItem('lumi_admin_token');
      }
      if (dom.adminTokenInput) dom.adminTokenInput.value = '';
      syncAdminAuthUi();
      if (!silent) showToast('Xác thực quản trị thành công.');
      if (dom.adminModalBackdrop && !dom.adminModalBackdrop.hidden) {
        renderAdminTab(activeAdminTab);
      }
      return { ok: true, message: '' };
    }
    const errMsg = extractApiError(r.data, 'Mã xác thực quản trị không chính xác hoặc đang tạm khóa.');
    if (silent) {
      adminToken = '';
      sessionStorage.removeItem('lumi_admin_token');
      localStorage.removeItem('lumi_admin_token');
      syncAdminAuthUi();
    } else {
      syncAdminAuthUi('invalid');
      showToast(errMsg);
    }
    return { ok: false, status: r.status, message: errMsg };
  }

  function logoutAdminToken() {
    adminToken = '';
    adminVerified = false;
    sessionStorage.removeItem('lumi_admin_token');
    localStorage.removeItem('lumi_admin_token');
    if (dom.adminTokenInput) {
      dom.adminTokenInput.value = '';
      dom.adminTokenInput.type = 'password';
    }
    if (dom.toggleAdminTokenBtn) dom.toggleAdminTokenBtn.textContent = 'Hiện';
    syncAdminAuthUi();
    showToast('Đã đăng xuất phiên quản trị.');
    if (dom.adminModalBackdrop && !dom.adminModalBackdrop.hidden) {
      renderAdminTab(activeAdminTab);
    }
  }

  function renderAdminAuthGate(opts) {
    const o = opts || {};
    const title = o.title || 'Xác thực quyền quản trị';
    const desc = o.description || 'Khu vực này bảo vệ dữ liệu huấn luyện và cấu hình hệ thống. Nhập mã xác thực quản trị một lần để mở khóa toàn bộ các mục quản trị.';
    const initErr = o.errorMsg || '';
    const rememberChecked = localStorage.getItem('lumi_admin_remember') !== '0';

    dom.adminModalContent.innerHTML =
      '<div class="lumi-auth-gate">' +
        '<div class="lumi-auth-gate-head">' +
          '<h3 class="lumi-auth-gate-title">' + escHtml(title) + '</h3>' +
          '<p class="lumi-auth-gate-desc">' + escHtml(desc) + '</p>' +
        '</div>' +
        '<div class="lumi-field">' +
          '<label for="inlineAdminTokenInput">Mã xác thực quản trị</label>' +
          '<div class="lumi-secret-row">' +
            '<input type="password" id="inlineAdminTokenInput" placeholder="Nhập mã ROBOT_ADMIN_TOKEN..." autocomplete="off">' +
            '<button type="button" id="inlineToggleTokenBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Hiện</button>' +
            '<button type="button" id="inlineVerifyTokenBtn" class="lumi-btn lumi-btn-sm">Xác thực và mở khóa</button>' +
          '</div>' +
        '</div>' +
        '<label class="lumi-check-row">' +
          '<input type="checkbox" id="inlineRememberTokenChk"' + (rememberChecked ? ' checked' : '') + '>' +
          '<span>Ghi nhớ phiên quản trị trên trình duyệt này</span>' +
        '</label>' +
        '<div id="inlineAuthErr" class="lumi-notice lumi-notice-danger"' + (initErr ? '' : ' hidden') + '>' + escHtml(initErr) + '</div>' +
        '<div class="lumi-auth-gate-meta">' +
          'Mã quản trị được cấu hình tại biến <span class="lumi-mono">ROBOT_ADMIN_TOKEN</span> trong tệp <span class="lumi-mono">.env</span> (hoặc cấu hình khởi tạo máy chủ). Sau khi xác thực thành công, toàn bộ mục Huấn luyện, Tệp cấu hình, Âm thanh và Chẩn đoán sẽ tự động mở khóa.' +
        '</div>' +
      '</div>';

    const inp = document.getElementById('inlineAdminTokenInput');
    const toggleBtn = document.getElementById('inlineToggleTokenBtn');
    const submitBtn = document.getElementById('inlineVerifyTokenBtn');
    const remChk = document.getElementById('inlineRememberTokenChk');
    const errBox = document.getElementById('inlineAuthErr');

    if (toggleBtn && inp) {
      toggleBtn.addEventListener('click', function () {
        const show = inp.type === 'password';
        inp.type = show ? 'text' : 'password';
        toggleBtn.textContent = show ? 'Ẩn' : 'Hiện';
      });
    }

    async function doInlineVerify() {
      const val = inp ? inp.value.trim() : '';
      if (!val) {
        if (errBox) {
          errBox.textContent = 'Vui lòng nhập mã xác thực quản trị trước khi xác nhận.';
          errBox.hidden = false;
        }
        if (inp) inp.focus();
        return;
      }
      const remember = remChk ? Boolean(remChk.checked) : true;
      localStorage.setItem('lumi_admin_remember', remember ? '1' : '0');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Đang xác thực...';
      }
      const res = await verifyAdminTokenNow(false, val, remember);
      if (!res.ok) {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Xác thực và mở khóa';
        }
        if (errBox) {
          errBox.textContent = res.message || 'Mã xác thực quản trị không chính xác.';
          errBox.hidden = false;
        }
        if (inp) inp.focus();
      }
    }

    if (submitBtn) submitBtn.addEventListener('click', doInlineVerify);
    if (inp) {
      inp.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') {
          e.preventDefault();
          doInlineVerify();
        }
      });
      setTimeout(function () { try { inp.focus(); } catch (_e) {} }, 20);
    }
  }

  function openConfigModal(tabName) {
    if (!dom.adminModalBackdrop) return;
    lastFocusBeforeModal = document.activeElement;
    if (tabName) activeAdminTab = tabName;
    syncAdminAuthUi();
    dom.adminModalBackdrop.hidden = false;
    if (adminToken && !adminVerified && !adminVerifyingPromise) {
      adminVerifyingPromise = verifyAdminTokenNow(true).finally(function () {
        adminVerifyingPromise = null;
      });
      adminVerifyingPromise.then(function () {
        if (dom.adminModalBackdrop && !dom.adminModalBackdrop.hidden) {
          renderAdminTab(activeAdminTab);
        }
      });
    } else {
      renderAdminTab(activeAdminTab);
    }
    if (dom.closeAdminModalBtn) dom.closeAdminModalBtn.focus();
  }

  function closeConfigModal() {
    if (dom.adminModalBackdrop) dom.adminModalBackdrop.hidden = true;
    if (lastFocusBeforeModal && typeof lastFocusBeforeModal.focus === 'function') {
      try { lastFocusBeforeModal.focus(); } catch (_e) {}
    }
    lastFocusBeforeModal = null;
  }

  window.openConfigModal = openConfigModal;

  async function renderAdminTab(tab) {
    activeAdminTab = tab;
    syncAdminAuthUi();
    if (dom.adminTokenControls) {
      dom.adminTokenControls.hidden = (tab === 'providers');
    }
    dom.adminRailItems.forEach(function (btn) {
      btn.classList.toggle('is-active', btn.getAttribute('data-admin-tab') === tab);
    });
    dom.adminModalContent.innerHTML = '<div class="lumi-notice">Đang tải dữ liệu...</div>';

    if (tab === 'tuning') return renderAdminTuningTab();
    if (tab === 'audio') return renderAdminAudioTab();
    if (tab === 'providers') return renderAdminProvidersTab();
    if (tab === 'training') return renderAdminTrainingTab();
    if (tab === 'configs') return renderAdminConfigsTab();
    if (tab === 'diagnostics') return renderAdminDiagnosticsTab();
  }

  /* TAB 1: EXACT 16 LIVE RUNTIME TUNING PARAMETERS (V9 MASTER SECTION 3.7) */
  async function renderAdminTuningTab() {
    const res = await apiJson('/api/config/tuning');
    const tuning = (res.ok && res.data.tuning) || Object.assign({}, DEFAULT_TUNING_RESET);
    const numFields = [
      ['followup_window_sec', 'Thời gian chờ hỏi tiếp sau khi gọi Lumi (giây)', 10, 120, 5],
      ['mic_rms_threshold_db', 'Ngưỡng chống ồn micro tầm gần', -55, -20, 1],
      ['utterance_debounce_ms', 'Độ trễ gộp câu khi người dùng ngập ngừng (mili giây)', 300, 1500, 50],
      ['echo_cooldown_ms', 'Khoảng lặng khử vọng loa (mili giây)', 200, 1200, 50],
      ['echo_similarity_pct', 'Độ tương đồng lọc giọng loa (phần trăm)', 50, 90, 5],
      ['filler_audio_delay_ms', 'Thời gian chờ trước khi phát câu đệm (mili giây)', 800, 5000, 100],
      ['tts_speaking_rate', 'Tốc độ đọc giọng nói mặc định', 0.75, 1.35, 0.05],
      ['tts_volume_pct', 'Âm lượng phát loa (phần trăm)', 0, 100, 5],
      ['privacy_reset_sec', 'Thời gian vắng người tự làm mới phiên (giây)', 30, 600, 10],
      ['kb_match_threshold', 'Độ chính xác khi khớp kho tri thức', 0.65, 0.98, 0.01],
      ['history_context_turns', 'Số lượt ghi nhớ ngữ cảnh trong phiên', 2, 12, 1],
      ['daily_cloud_llm_limit', 'Giới hạn lượt hỏi AI mỗi ngày', 0, 10000, 10],
      ['nav_max_linear_vel', 'Vận tốc di chuyển thẳng tối đa (mét trên giây)', 0.05, 0.50, 0.01],
      ['obstacle_stop_dist_m', 'Khoảng cách phanh dừng trước vật cản (mét)', 0.25, 1.20, 0.05]
    ];

    const listenMode = String(tuning.startup_listen_mode || 'AUTO_FREE').toUpperCase();
    const wakeStr = String(tuning.wake_words || DEFAULT_TUNING_RESET.wake_words);

    let html =
      '<div class="lumi-panel-head">' +
        '<h3>Tinh chỉnh thông số vận hành</h3>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;">' +
          '<button type="button" id="resetTuningBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Khôi phục mặc định</button>' +
          '<button type="button" id="saveTuningBtn" class="lumi-btn lumi-btn-sm">Lưu và áp dụng</button>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-grid-2">' +
        '<div class="lumi-field">' +
          '<label for="tune_startup_listen_mode">Chế độ lắng nghe khi khởi động</label>' +
          '<select id="tune_startup_listen_mode">' +
            '<option value="AUTO_FREE"' + (listenMode === 'AUTO_FREE' ? ' selected' : '') + '>Nghe tự do liên tục ngay khi bật máy</option>' +
            '<option value="WAKE_WORD"' + (listenMode === 'WAKE_WORD' ? ' selected' : '') + '>Chỉ nghe khi gọi từ khóa Lumi (nơi đông người)</option>' +
          '</select>' +
        '</div>' +
        '<div class="lumi-field">' +
          '<label for="tune_wake_words">Từ khóa gọi Lumi (ngăn cách bằng dấu phẩy)</label>' +
          '<input type="text" id="tune_wake_words" value="' + escHtml(wakeStr) + '">' +
        '</div>';

    numFields.forEach(function (f) {
      const key = f[0], label = f[1], min = f[2], max = f[3], step = f[4];
      const val = tuning[key] !== undefined ? tuning[key] : DEFAULT_TUNING_RESET[key];
      html +=
        '<div class="lumi-field">' +
          '<label for="tune_' + key + '">' + escHtml(label) + '</label>' +
          '<input type="number" id="tune_' + key + '" data-tune-key="' + key + '" value="' + escHtml(val) + '" min="' + min + '" max="' + max + '" step="' + step + '">' +
        '</div>';
    });
    html += '</div>';
    dom.adminModalContent.innerHTML = html;

    document.getElementById('saveTuningBtn').addEventListener('click', async function () {
      const next = {
        startup_listen_mode: document.getElementById('tune_startup_listen_mode').value,
        wake_words: document.getElementById('tune_wake_words').value.trim()
      };
      dom.adminModalContent.querySelectorAll('[data-tune-key]').forEach(function (inp) {
        next[inp.getAttribute('data-tune-key')] = Number(inp.value);
      });
      const r = await apiJson('/api/config/tuning', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify({ tuning: next })
      });
      if (r.ok) {
        const saved = r.data.tuning || next;
        fsm.applyTuning(saved);
        store.setState({ tuning: saved }, 'tuning');
        showToast('Đã lưu nguyên tử và áp dụng nóng 16 thông số vận hành.');
      } else {
        showToast('Không thể lưu: ' + ((r.data.error && r.data.error.message) || 'cần nhập mã xác thực quản trị hợp lệ.'));
      }
    });

    document.getElementById('resetTuningBtn').addEventListener('click', async function () {
      const r = await apiJson('/api/config/tuning', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify({ reset_defaults: true })
      });
      if (r.ok) {
        const saved = r.data.tuning || DEFAULT_TUNING_RESET;
        fsm.applyTuning(saved);
        store.setState({ tuning: saved }, 'tuning');
        showToast('Đã khôi phục toàn bộ 16 thông số mặc định chuẩn.');
        renderAdminTuningTab();
      } else {
        showToast('Cần nhập mã xác thực quản trị để khôi phục mặc định.');
      }
    });
  }

  /* TAB 2: 5-LANGUAGE VOICE MATRIX, 4 STYLE PRESETS, EARCONS & THEME / SUNLIGHT */
  async function renderAdminAudioTab() {
    const [profRes, voicesRes] = await Promise.all([
      apiJson('/api/audio/profile'),
      apiJson('/api/voices')
    ]);
    const ap = (profRes.ok && profRes.data.audio_profile) || {};
    voicesCatalog = (voicesRes.ok && voicesRes.data.voices) || {};
    const curLang = store.getState().activeLang || 'vi';
    const curVoices = Array.isArray(voicesCatalog[curLang]) ? voicesCatalog[curLang] : [];
    const earconsOn = !(ap.earcons && ap.earcons.enabled === false);
    const dualVoiceOn = !(ap.dual_voice_code_switching && ap.dual_voice_code_switching.enabled === false);
    const stylesCfg = ap.styles || {};

    const langs = [
      ['vi', 'Tiếng Việt (VI)', 'Xin chào, tôi là trợ lý Robot Lumi của Trường Cao đẳng Công nghệ Bách khoa Hà Nội.'],
      ['en', 'Tiếng Anh (EN)', 'Hello, I am Robot Lumi, your autonomous campus assistant at Hanoi Polytechnic College.'],
      ['zh', 'Tiếng Trung (ZH)', '您好，我是河内理工专科学校的智能语音助手 Lumi。'],
      ['ko', 'Tiếng Hàn (KO)', '안녕하세요, 하노이 폴리테크닉 대학의 자율 안내 로봇 Lumi입니다.'],
      ['ja', 'Tiếng Nhật (JA)', 'こんにちは、ハノイ工科専門学校の自律対話ロボット Lumi です。']
    ];

    let voiceOpts = curVoices.map(function (v) {
      const vid = v.id || v.style || '';
      const vlabel = v.label || v.name || vid;
      const vgender = v.gender || 'nu';
      return '<option value="' + escHtml(vid) + '" data-gender="' + escHtml(vgender) + '"' +
        (vid === voicePrefs.style ? ' selected' : '') + '>' + escHtml(vlabel) + '</option>';
    }).join('');
    if (!voiceOpts) {
      voiceOpts = '<option value="lumi_sweet" data-gender="nu">Lumi Hoài My (Nữ - Mặc định)</option>';
    }

    const stylePresets = [
      ['qa', 'Hội thoại lễ tân', (stylesCfg.qa && stylesCfg.qa.rate) || 1.0],
      ['pronounce', 'Luyện phát âm chậm rõ', (stylesCfg.pronounce && stylesCfg.pronounce.rate) || 0.85],
      ['roleplay', 'Nhập vai giao tiếp', (stylesCfg.roleplay && stylesCfg.roleplay.rate) || 1.03],
      ['alert', 'Cảnh báo và khẩn cấp', (stylesCfg.alert && stylesCfg.alert.rate) || 0.95]
    ];

    const lastAc = acousticPrefs.lastTelemetry || {
      sourceClass: 'SILENCE',
      rms: 0,
      sysRms: 0,
      sysRefActive: Boolean(fsm.systemAudioLinked),
      musicBlockedCount: Number(fsm.musicBlockedCount || 0),
      activeMicLabel: fsm.activeMicLabel || '',
      activeMicIsLoopback: Boolean(fsm.activeMicIsLoopback)
    };
    const acSt = formatAcousticState(lastAc);
    const micInitPct = Math.min(100, Math.round(Number(lastAc.rms || 0) * 450));
    const sysInitPct = lastAc.sysRefActive ? Math.min(100, Math.round(Number(lastAc.sysRms || 0) * 450)) : 0;

    let html =
      '<div class="lumi-panel-head">' +
        '<h3>Giọng đọc &amp; Micro</h3>' +
        '<button type="button" id="saveAudioProfileBtn" class="lumi-btn lumi-btn-sm">Lưu cấu hình âm thanh</button>' +
      '</div>' +
      '<div class="lumi-card">' +
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px;">' +
          '<div class="lumi-kpi-label">Lọc nhạc nền và cấu hình micro</div>' +
          '<span id="tab2AcousticVerdict" class="lumi-acoustic-badge" data-cls="' + escHtml(acSt.cls) + '">' + escHtml(acSt.label) + '</span>' +
        '</div>' +
        '<div id="tab2LoopbackAlert" class="lumi-notice" style="margin-bottom:10px;border-color:var(--status-danger);"' + (lastAc.activeMicIsLoopback ? '' : ' hidden') + '>' +
          '<strong>Cảnh báo nguồn thu nội bộ:</strong> Micro đang chọn có thể đang thu lại tiếng loa trong máy tính. Hãy đổi sang micro thật ở danh sách bên dưới.' +
        '</div>' +
        '<div class="lumi-grid-2">' +
          '<div class="lumi-field">' +
            '<label for="micDeviceSelect">Chọn thiết bị micro</label>' +
            '<select id="micDeviceSelect"><option value="">Mặc định của hệ thống</option></select>' +
          '</div>' +
          '<div class="lumi-field">' +
            '<label>Micro đang dùng và số lần lọc nhạc</label>' +
            '<div class="lumi-notice" style="padding:7px 10px;font-size:12.5px;">' +
              'Micro: <strong id="tab2ActiveMicLabel">' + escHtml(lastAc.activeMicLabel || 'Mặc định hệ thống') + '</strong>, ' +
              'đã lọc nhạc nền: <strong id="tab2BlockedCount" class="lumi-mono">' + escHtml(lastAc.musicBlockedCount || 0) + '</strong> lượt' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<div style="display:flex;flex-direction:column;gap:8px;margin-top:10px;">' +
          '<label style="display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;cursor:pointer;">' +
            '<input type="checkbox" id="acousticMusicGuardCheck"' + (acousticPrefs.musicGuard ? ' checked' : '') + ' style="width:auto;"> Tự động phân biệt và lọc bỏ nhạc phát từ loa máy tính' +
          '</label>' +
          '<label style="display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;cursor:pointer;">' +
            '<input type="checkbox" id="acousticWakeMusicCheck"' + (acousticPrefs.wakeDuringMusic ? ' checked' : '') + ' style="width:auto;"> Khi máy tính đang mở nhạc, chỉ nhận lệnh khi gọi Lumi' +
          '</label>' +
          '<label style="display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;cursor:pointer;">' +
            '<input type="checkbox" id="acousticDisableAgcCheck"' + (!acousticPrefs.autoGainControl ? ' checked' : '') + ' style="width:auto;"> Tắt tự động phóng đại micro để tránh thu tiếng nhạc nền' +
          '</label>' +
        '</div>' +
        '<div class="lumi-dual-meter-row">' +
          '<div class="lumi-meter-box">' +
            '<div class="lumi-lidar-head"><span>Âm lượng micro</span><span id="tab2MicPct" class="lumi-mono">' + micInitPct + '%</span></div>' +
            '<div class="lumi-meter-track"><div id="tab2MicBar" class="lumi-meter-bar" style="width:' + micInitPct + '%;"></div></div>' +
          '</div>' +
          '<div class="lumi-meter-box">' +
            '<div class="lumi-lidar-head"><span>Âm thanh loa máy tính</span><span id="tab2SysPct" class="lumi-mono">' + (lastAc.sysRefActive ? (sysInitPct + '% đang đo') : 'Chưa liên kết') + '</span></div>' +
            '<div class="lumi-meter-track"><div id="tab2SysBar" class="lumi-meter-bar lumi-meter-bar-sys" style="width:' + sysInitPct + '%;"></div></div>' +
          '</div>' +
        '</div>' +
        '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;">' +
          '<button type="button" id="applyAcousticIsolationBtn" class="lumi-btn lumi-btn-sm">Lưu cấu hình lọc âm</button>' +
          '<button type="button" id="tab2SysAudioRefBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">' +
            (fsm.systemAudioLinked ? 'Ngắt đo loa máy tính' : 'Liên kết đo loa máy tính') +
          '</button>' +
          '<button type="button" id="refreshMicListBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Quét lại micro</button>' +
        '</div>' +
        '<div style="font-size:12px;color:var(--text-muted);margin-top:8px;">' +
          'Mẹo: Chọn đúng micro thật của máy tính hoặc tai nghe để Lumi nghe rõ giọng nói và không bị nhiễu khi mở nhạc.' +
        '</div>' +
      '</div>' +
      '<div class="lumi-card">' +
        '<div class="lumi-kpi-label" style="margin-bottom:8px;">Phong cách ngôn ngữ trả lời</div>' +
        '<div class="lumi-field">' +
          '<label for="tab2PersonaStyleSel">Chọn phong cách nói chuyện</label>' +
          '<select id="tab2PersonaStyleSel">' + buildPersonaOptionsHtml(aiPersonaStyle) + '</select>' +
        '</div>' +
        '<div style="font-size:12px;color:var(--text-muted);margin-top:6px;">Thay đổi được áp dụng ngay cho câu trò chuyện tiếp theo.</div>' +
      '</div>' +
      '<div class="lumi-card">' +
        '<div class="lumi-kpi-label" style="margin-bottom:10px;">Giọng đọc hiện tại</div>' +
        '<div class="lumi-grid-3">' +
          '<div class="lumi-field">' +
            '<label for="activeVoiceStyleSel">Giọng đọc</label>' +
            '<select id="activeVoiceStyleSel">' + voiceOpts + '</select>' +
          '</div>' +
          '<div class="lumi-field">' +
            '<label for="activeVoiceGenderSel">Giới tính giọng</label>' +
            '<select id="activeVoiceGenderSel">' +
              '<option value="nu"' + (voicePrefs.gender === 'nu' ? ' selected' : '') + '>Giọng Nữ</option>' +
              '<option value="nam"' + (voicePrefs.gender === 'nam' ? ' selected' : '') + '>Giọng Nam</option>' +
            '</select>' +
          '</div>' +
          '<div class="lumi-field">' +
            '<label for="activeVoiceSpeedRange">Tốc độ đọc: <span id="speedValOut" class="lumi-mono">' + escHtml(voicePrefs.speed.toFixed(2)) + 'x</span></label>' +
            '<input type="range" id="activeVoiceSpeedRange" min="0.75" max="1.35" step="0.05" value="' + escHtml(voicePrefs.speed) + '">' +
          '</div>' +
        '</div>' +
        '<div class="lumi-grid-2" style="margin-top:10px;">' +
          '<div class="lumi-field">' +
            '<label for="activeVoiceVolRange">Âm lượng phát giọng nói: <span id="volValOut" class="lumi-mono">' + escHtml(Math.round(voicePrefs.volumePct)) + '%</span></label>' +
            '<input type="range" id="activeVoiceVolRange" min="30" max="100" step="5" value="' + escHtml(Math.round(voicePrefs.volumePct)) + '">' +
          '</div>' +
          '<div class="lumi-field" style="justify-content:center;">' +
            '<label style="display:flex;align-items:center;gap:6px;font-size:13px;font-weight:600;cursor:pointer;margin-top:16px;">' +
              '<input type="checkbox" id="audioClarityBoostCheck"' + (voicePrefs.clarityBoost ? ' checked' : '') + ' style="width:auto;"> Tăng độ rõ giọng nói' +
            '</label>' +
          '</div>' +
        '</div>' +
        '<div style="display:flex;flex-wrap:wrap;gap:14px;margin-top:10px;">' +
          '<label style="display:flex;align-items:center;gap:6px;font-size:13px;font-weight:600;cursor:pointer;">' +
            '<input type="checkbox" id="audioEarconsCheck"' + (earconsOn ? ' checked' : '') + ' style="width:auto;"> Bật âm báo phản hồi ngắn' +
          '</label>' +
          '<label style="display:flex;align-items:center;gap:6px;font-size:13px;font-weight:600;cursor:pointer;">' +
            '<input type="checkbox" id="audioDualVoiceCheck"' + (dualVoiceOn ? ' checked' : '') + ' style="width:auto;"> Tự động đổi giọng theo ngôn ngữ' +
          '</label>' +
        '</div>' +
        '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;">' +
          '<button type="button" id="applyVoicePrefsBtn" class="lumi-btn lumi-btn-sm">Áp dụng giọng đọc</button>' +
          '<button type="button" id="testActiveVoiceBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Nghe thử giọng đang chọn</button>' +
          '<button type="button" id="testRepeatVoiceBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Nghe thử câu nhắc lại</button>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-card">' +
        '<div class="lumi-kpi-label" style="margin-bottom:8px;">Tốc độ đọc theo từng chế độ</div>' +
        '<div class="lumi-grid-2">' +
          stylePresets.map(function (sp) {
            return '<div class="lumi-field">' +
              '<label for="styleRate_' + sp[0] + '">' + escHtml(sp[1]) + '</label>' +
              '<input type="number" id="styleRate_' + sp[0] + '" data-style-rate="' + sp[0] + '" value="' + escHtml(sp[2]) + '" min="0.70" max="1.35" step="0.02">' +
            '</div>';
          }).join('') +
        '</div>' +
      '</div>' +
      '<div class="lumi-table-card"><div class="lumi-table-wrap"><table class="lumi-table">' +
        '<thead><tr><th>Ngôn ngữ</th><th>Giọng đọc trực tuyến</th><th>Giọng dự phòng</th><th>Nghe thử</th></tr></thead><tbody>';

    const langVoices = ap.language_voices || {};
    langs.forEach(function (item) {
      const code = item[0], name = item[1], sample = item[2];
      const vp = langVoices[code] || {};
      const cloudPair = (vp.female_cloud || '--') + ' / ' + (vp.male_cloud || '--');
      const offModel = vp.offline_model || 'WAV cố định';
      html +=
        '<tr>' +
          '<td class="lumi-col-nowrap"><strong>' + escHtml(name) + '</strong></td>' +
          '<td class="lumi-mono lumi-col-desc">' + escHtml(cloudPair) + '</td>' +
          '<td class="lumi-mono lumi-col-nowrap">' + escHtml(offModel) + '</td>' +
          '<td class="lumi-col-nowrap"><button type="button" class="lumi-btn lumi-btn-sm preview-voice-btn" data-lang="' + code + '" data-sample="' + escHtml(sample) + '">Nghe thử</button></td>' +
        '</tr>';
    });
    html += '</tbody></table></div></div>';
    dom.adminModalContent.innerHTML = html;

    const micSel = document.getElementById('micDeviceSelect');
    const populateMicList = async function () {
      if (!micSel) return;
      const devices = await fsm.listAudioInputDevices();
      let optsHtml = '<option value="">Mặc định của hệ thống (Tự động chọn micro)</option>';
      devices.forEach(function (d) {
        if (!d.deviceId) return;
        const tag = d.isLoopback ? ' (Cảnh báo nguồn thu nội bộ)' : '';
        optsHtml += '<option value="' + escHtml(d.deviceId) + '"' +
          (acousticPrefs.micDeviceId && d.deviceId === acousticPrefs.micDeviceId ? ' selected' : '') + '>' +
          escHtml(d.label + tag) + '</option>';
      });
      micSel.innerHTML = optsHtml;
    };
    populateMicList();

    const refreshMicBtn = document.getElementById('refreshMicListBtn');
    if (refreshMicBtn) {
      refreshMicBtn.addEventListener('click', async function () {
        await populateMicList();
        showToast('Đã quét lại danh sách thiết bị Micro trên máy.');
      });
    }
    const tab2SysBtn = document.getElementById('tab2SysAudioRefBtn');
    if (tab2SysBtn) {
      tab2SysBtn.addEventListener('click', toggleSystemAudioReference);
    }
    const applyAcousticBtn = document.getElementById('applyAcousticIsolationBtn');
    if (applyAcousticBtn) {
      applyAcousticBtn.addEventListener('click', async function () {
        const guardChk = document.getElementById('acousticMusicGuardCheck');
        const wakeChk = document.getElementById('acousticWakeMusicCheck');
        const noAgcChk = document.getElementById('acousticDisableAgcCheck');
        acousticPrefs.musicGuard = guardChk ? Boolean(guardChk.checked) : true;
        acousticPrefs.wakeDuringMusic = wakeChk ? Boolean(wakeChk.checked) : true;
        acousticPrefs.autoGainControl = noAgcChk ? !Boolean(noAgcChk.checked) : false;
        acousticPrefs.micDeviceId = micSel ? String(micSel.value || '') : '';

        localStorage.setItem('lumi_music_guard', acousticPrefs.musicGuard ? '1' : '0');
        localStorage.setItem('lumi_wake_during_music', acousticPrefs.wakeDuringMusic ? '1' : '0');
        localStorage.setItem('lumi_mic_agc', acousticPrefs.autoGainControl ? '1' : '0');
        localStorage.setItem('lumi_mic_device_id', acousticPrefs.micDeviceId);

        const patch = {
          music_guard_enabled: acousticPrefs.musicGuard,
          require_wake_word_during_music: acousticPrefs.wakeDuringMusic,
          mic_auto_gain_control: acousticPrefs.autoGainControl,
          mic_device_id: acousticPrefs.micDeviceId
        };
        fsm.applyTuning(patch);
        await fsm.setMicDevice(acousticPrefs.micDeviceId);
        syncAcousticButtons();

        if (adminToken) {
          await apiJson('/api/config/tuning', {
            method: 'POST',
            headers: adminHeaders(),
            body: JSON.stringify({
              tuning: {
                music_guard_enabled: acousticPrefs.musicGuard,
                require_wake_word_during_music: acousticPrefs.wakeDuringMusic,
                mic_auto_gain_control: acousticPrefs.autoGainControl
              }
            })
          });
        }
        const activeMicEl = document.getElementById('tab2ActiveMicLabel');
        if (activeMicEl && fsm.activeMicLabel) activeMicEl.textContent = fsm.activeMicLabel;
        const loopAlert = document.getElementById('tab2LoopbackAlert');
        if (loopAlert) loopAlert.hidden = !fsm.activeMicIsLoopback;
        showToast(
          'Đã áp dụng cấu hình tách nhạc Laptop (' +
          (acousticPrefs.musicGuard ? 'BẬT lọc nhạc' : 'TẮT lọc nhạc') +
          ', AGC: ' + (acousticPrefs.autoGainControl ? 'BẬT' : 'TẮT') + ').'
        );
      });
    }

    const tab2PersonaSel = document.getElementById('tab2PersonaStyleSel');
    if (tab2PersonaSel) {
      tab2PersonaSel.addEventListener('change', function () {
        saveAiPersonaStyle(tab2PersonaSel.value, false);
      });
    }

    const speedInp = document.getElementById('activeVoiceSpeedRange');
    const speedOut = document.getElementById('speedValOut');
    const volInp = document.getElementById('activeVoiceVolRange');
    const volOut = document.getElementById('volValOut');
    const clarityChk = document.getElementById('audioClarityBoostCheck');
    const styleSel = document.getElementById('activeVoiceStyleSel');
    const genderSel = document.getElementById('activeVoiceGenderSel');

    if (speedInp && speedOut) {
      speedInp.addEventListener('input', function () {
        speedOut.textContent = Number(speedInp.value).toFixed(2) + 'x';
      });
    }
    if (volInp && volOut) {
      volInp.addEventListener('input', function () {
        volOut.textContent = Math.round(Number(volInp.value)) + '%';
      });
    }
    if (styleSel && genderSel) {
      styleSel.addEventListener('change', function () {
        const opt = styleSel.options[styleSel.selectedIndex];
        const g = opt && opt.getAttribute('data-gender');
        if (g) genderSel.value = g;
      });
    }
    document.getElementById('applyVoicePrefsBtn').addEventListener('click', function () {
      voicePrefs.style = styleSel ? styleSel.value : 'lumi_sweet';
      voicePrefs.gender = genderSel ? genderSel.value : 'nu';
      voicePrefs.speed = speedInp ? Number(speedInp.value) : 1.0;
      voicePrefs.volumePct = volInp ? Number(volInp.value) : 95;
      voicePrefs.clarityBoost = clarityChk ? Boolean(clarityChk.checked) : true;
      localStorage.setItem('lumi_voice_style', voicePrefs.style);
      localStorage.setItem('lumi_voice_gender', voicePrefs.gender);
      localStorage.setItem('lumi_voice_speed', String(voicePrefs.speed));
      localStorage.setItem('lumi_voice_volume', String(voicePrefs.volumePct));
      localStorage.setItem('lumi_voice_clarity', voicePrefs.clarityBoost ? '1' : '0');
      fsm.applyTuning({
        tts_speaking_rate: voicePrefs.speed,
        tts_volume_pct: voicePrefs.volumePct,
        vocal_clarity_boost: voicePrefs.clarityBoost
      });
      showToast('Đã áp dụng giọng đọc (' + voicePrefs.style + ' - ' + voicePrefs.speed.toFixed(2) + 'x - ' + Math.round(voicePrefs.volumePct) + '%).');
    });
    document.getElementById('saveAudioProfileBtn').addEventListener('click', async function () {
      const earOn = Boolean(document.getElementById('audioEarconsCheck').checked);
      const dualOn = Boolean(document.getElementById('audioDualVoiceCheck').checked);
      const nextStyles = Object.assign({}, stylesCfg);
      dom.adminModalContent.querySelectorAll('[data-style-rate]').forEach(function (inp) {
        const k = inp.getAttribute('data-style-rate');
        nextStyles[k] = Object.assign({}, nextStyles[k] || {}, { rate: Number(inp.value) || 1.0 });
      });
      const r = await apiJson('/api/audio/profile', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify({
          audio_profile: {
            default_gender: (genderSel && genderSel.value === 'nam') ? 'male' : 'female',
            earcons: Object.assign({}, ap.earcons || {}, { enabled: earOn }),
            dual_voice_code_switching: Object.assign({}, ap.dual_voice_code_switching || {}, { enabled: dualOn }),
            styles: nextStyles
          }
        })
      });
      if (r.ok) {
        fsm.applyTuning({ earcon_enabled: earOn, dual_voice_enabled: dualOn });
        showToast('Đã lưu cấu hình âm thanh 5 ngôn ngữ vào config/audio_params.json.');
      } else {
        showToast('Không thể lưu: ' + extractApiError(r.data, 'Cần xác thực mã quản trị ở góc trên.'));
        if (r.status === 401 && dom.adminTokenInput && !dom.adminTokenInput.hidden) {
          dom.adminTokenInput.focus();
        }
      }
    });
    document.getElementById('testActiveVoiceBtn').addEventListener('click', function () {
      const sampleRow = langs.find(function (l) { return l[0] === curLang; }) || langs[0];
      fsm.applyTuning({
        tts_speaking_rate: speedInp ? Number(speedInp.value) : voicePrefs.speed,
        tts_volume_pct: volInp ? Number(volInp.value) : voicePrefs.volumePct,
        vocal_clarity_boost: clarityChk ? Boolean(clarityChk.checked) : voicePrefs.clarityBoost
      });
      fsm.speakSegments([{ text: sampleRow[2], lang: curLang }], {
        lang: curLang,
        gender: genderSel ? genderSel.value : voicePrefs.gender,
        style: styleSel ? styleSel.value : voicePrefs.style
      });
    });
    const testRepeatBtn = document.getElementById('testRepeatVoiceBtn');
    if (testRepeatBtn) {
      testRepeatBtn.addEventListener('click', function () {
        fsm.applyTuning({
          tts_volume_pct: volInp ? Number(volInp.value) : voicePrefs.volumePct,
          vocal_clarity_boost: clarityChk ? Boolean(clarityChk.checked) : voicePrefs.clarityBoost
        });
        fsm.playRepeatPrompt(curLang, 'manual_test');
      });
    }

    dom.adminModalContent.querySelectorAll('.preview-voice-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const lg = btn.getAttribute('data-lang');
        const txt = btn.getAttribute('data-sample');
        fsm.speakSegments([{ text: txt, lang: lg }], { lang: lg });
      });
    });
  }

  function formatActiveModelName(caps) {
    const c = caps || {};
    const cloudReady = Boolean(c.cloud_llm && c.cloud_llm.ready);
    const localReady = Boolean(c.local_llm && c.local_llm.ready);
    if (cloudReady) {
      const raw = String((c.cloud_llm && c.cloud_llm.detail) || '').split('(')[0].trim();
      const low = raw.toLowerCase();
      if (low.indexOf('gemini-4-hydrogen') !== -1) return 'Gemini 4 Hydrogen';
      if (low.indexOf('gemini-3.8-flash') !== -1) return 'Gemini 3.8 Flash';
      if (low.indexOf('gemini-3.6-flash') !== -1) return 'Gemini 3.6 Flash';
      if (low.indexOf('gemini-3.5-flash-lite') !== -1) return 'Gemini 3.5 Flash-Lite';
      if (low.indexOf('gemini-2.5-flash') !== -1) return 'Gemini 2.5 Flash';
      if (low.indexOf('gemini-2.5-pro') !== -1) return 'Gemini 2.5 Pro';
      if (low.indexOf('gemini-2.0-flash') !== -1) return 'Gemini 2.0 Flash';
      if (low.indexOf('gemini-flash-lite') !== -1) return 'Gemini Flash-Lite';
      if (low.indexOf('gemini') !== -1) return 'Gemini AI';
      if (low.indexOf('gpt-4o-mini') !== -1) return 'GPT-4o mini';
      if (low.indexOf('gpt-4o') !== -1) return 'GPT-4o';
      if (low.indexOf('deepseek') !== -1) return 'DeepSeek V3';
      if (low.indexOf('claude') !== -1) return 'Claude';
      if (low.indexOf('llama') !== -1) return 'Llama 3.3';
      return raw ? raw.slice(0, 20) : 'Cloud AI';
    }
    if (localReady) return 'AI Cục bộ';
    return 'Lumi Tự chủ';
  }

  let lastCapabilitiesSnapshot = {};

  function syncAiProviderBadges(caps) {
    if (IS_KIOSK) return;
    const c = caps || {};
    lastCapabilitiesSnapshot = c;
    const cloudReady = Boolean(c.cloud_llm && c.cloud_llm.ready);
    const localReady = Boolean(c.local_llm && c.local_llm.ready);
    const anyReady = cloudReady || localReady;
    const liveVal = anyReady ? 'true' : 'false';
    const modelTitle = formatActiveModelName(c);

    if (dom.composerApiKeyBtn) {
      dom.composerApiKeyBtn.setAttribute('data-live', anyReady ? 'true' : 'local');
      dom.composerApiKeyBtn.title = anyReady
        ? ('Đang kết nối AI trực tuyến (' + modelTitle + ') — Nhấn để cấu hình')
        : 'Đang chạy trí tuệ Lumi Tự chủ cục bộ — Nhấn để kết nối thêm AI Đám mây';
    }
    if (dom.composerModelLabel) {
      dom.composerModelLabel.textContent = anyReady
        ? ('AI Trực tuyến · ' + modelTitle)
        : 'Lumi Tự chủ';
    }
    if (dom.sidebarApiKeyBtn) {
      dom.sidebarApiKeyBtn.setAttribute('data-live', liveVal);
    }
    if (dom.sidebarApiKeyPill) {
      dom.sidebarApiKeyPill.setAttribute('data-live', liveVal);
    }
    if (dom.sidebarApiKeyState) {
      dom.sidebarApiKeyState.textContent = anyReady ? 'Trực tuyến' : 'Cục bộ';
    }
    if (dom.attachBtn) {
      dom.attachBtn.hidden = !anyReady;
    }

    // Hydrate Executive Dashboard KPI cards from live capability snapshot
    const kpiAiModel = document.getElementById('kpiAiModel');
    const kpiAiSub = document.getElementById('kpiAiSub');
    if (kpiAiModel) kpiAiModel.textContent = anyReady ? modelTitle : 'Lumi Tự chủ';
    if (kpiAiSub) {
      kpiAiSub.textContent = anyReady ? 'Đã kết nối AI trực tuyến' : 'Vận hành AI cục bộ 5 ngôn ngữ';
      kpiAiSub.className = 'lumi-kpi-sub lumi-text-safe';
    }
    const capKeys = Object.keys(c);
    if (capKeys.length) {
      const readyCnt = capKeys.filter(function (k) { return c[k] && c[k].ready; }).length;
      const kpiCapReady = document.getElementById('kpiCapReady');
      const kpiCapSub = document.getElementById('kpiCapSub');
      if (kpiCapReady) kpiCapReady.textContent = readyCnt + ' / ' + capKeys.length;
      if (kpiCapSub) {
        kpiCapSub.textContent = readyCnt >= capKeys.length - 2 ? 'Hoạt động tối ưu' : 'Đang giám sát thành phần';
      }
    }
    const kbInfo = c.offline_kb && c.offline_kb.detail ? String(c.offline_kb.detail) : '';
    const kpiBudgetSub = document.getElementById('kpiBudgetSub');
    if (kpiBudgetSub && kbInfo) {
      const mKb = kbInfo.match(/(\d+)\s*mục/i);
      if (mKb) kpiBudgetSub.textContent = 'Kho tri thức: ' + mKb[1] + ' mục sẵn sàng';
    }
  }

  async function refreshCapabilitiesBadges() {
    if (IS_KIOSK) return;
    const capRes = await apiJson('/api/system/capabilities?refresh=1');
    if (capRes.ok && capRes.data && capRes.data.capabilities) {
      syncAiProviderBadges(capRes.data.capabilities);
    }
  }

  /* TAB 3: MINIMAL AI MODEL + API KEY + CHECK KEY */
  async function renderAdminProvidersTab(postNotice) {
    const res = await apiJson('/api/admin/providers', { headers: adminHeaders() });
    const authed = Boolean(res.ok);
    const data = authed ? (res.data || {}) : {};
    const p = data.providers || {};
    const gem = p.gemini || {};
    const oai = p.openai || {};
    const oll = p.ollama || {};
    const foList = Array.isArray(data.failover_order)
      ? data.failover_order
      : String(data.failover_order || 'kb,gemini,openai,ollama,offline_rules').split(',');

    const PRESETS = [
      { id: '9router:gh/gpt-4o-mini', group: '9Router cục bộ', label: '9Router - GPT-4o mini', provider: 'openai', model: 'gh/gpt-4o-mini', baseUrl: 'http://127.0.0.1:20128/v1', editableEndpoint: true, placeholder: 'Dán khóa API 9Router vào đây' },
      { id: '9router:ag/gemini-3-flash', group: '9Router cục bộ', label: '9Router - Gemini 3 Flash', provider: 'openai', model: 'ag/gemini-3-flash', baseUrl: 'http://127.0.0.1:20128/v1', editableEndpoint: true, placeholder: 'Dán khóa API 9Router vào đây' },
      { id: 'gemini:models/gemini-4-hydrogen', group: 'Google Gemini', label: 'Gemini 4 Hydrogen (Chuẩn mới nhất)', provider: 'gemini', model: 'models/gemini-4-hydrogen', baseUrl: '', editableEndpoint: false, placeholder: 'Dán khóa API Google Gemini vào đây' },
      { id: 'gemini:gemini-3.6-flash', group: 'Google Gemini', label: 'Gemini 3.6 Flash (Thông minh - Cân bằng)', provider: 'gemini', model: 'gemini-3.6-flash', baseUrl: '', editableEndpoint: false, placeholder: 'Dán khóa API Google Gemini vào đây' },
      { id: 'gemini:gemini-3.5-flash-lite', group: 'Google Gemini', label: 'Gemini 3.5 Flash-Lite (Rất nhanh)', provider: 'gemini', model: 'gemini-3.5-flash-lite', baseUrl: '', editableEndpoint: false, placeholder: 'Dán khóa API Google Gemini vào đây' },
      { id: 'gemini:gemini-flash-lite-latest', group: 'Google Gemini', label: 'Gemini Flash-Lite mới nhất', provider: 'gemini', model: 'gemini-flash-lite-latest', baseUrl: '', editableEndpoint: false, placeholder: 'Dán khóa API Google Gemini vào đây' },
      { id: 'openai:gpt-4o-mini', group: 'OpenAI', label: 'OpenAI GPT-4o mini', provider: 'openai', model: 'gpt-4o-mini', baseUrl: 'https://api.openai.com/v1', editableEndpoint: false, placeholder: 'Dán khóa API OpenAI vào đây' },
      { id: 'openai:gpt-4o', group: 'OpenAI', label: 'OpenAI GPT-4o', provider: 'openai', model: 'gpt-4o', baseUrl: 'https://api.openai.com/v1', editableEndpoint: false, placeholder: 'Dán khóa API OpenAI vào đây' },
      { id: 'openai:deepseek-chat', group: 'Nhà cung cấp khác', label: 'DeepSeek V3', provider: 'openai', model: 'deepseek-chat', baseUrl: 'https://api.deepseek.com/v1', editableEndpoint: false, placeholder: 'Dán khóa API DeepSeek vào đây' },
      { id: 'openai:anthropic/claude-3.5-sonnet', group: 'Nhà cung cấp khác', label: 'Claude 3.5 Sonnet (OpenRouter)', provider: 'openai', model: 'anthropic/claude-3.5-sonnet', baseUrl: 'https://openrouter.ai/api/v1', editableEndpoint: false, placeholder: 'Dán khóa API OpenRouter vào đây' },
      { id: 'openai:llama-3.3-70b-versatile', group: 'Nhà cung cấp khác', label: 'Llama 3.3 70B (Groq)', provider: 'openai', model: 'llama-3.3-70b-versatile', baseUrl: 'https://api.groq.com/openai/v1', editableEndpoint: false, placeholder: 'Dán khóa API Groq vào đây' },
      { id: 'ollama:qwen2.5:3b', group: 'Chạy cục bộ không cần khóa', label: 'Ollama cục bộ', provider: 'ollama', model: 'qwen2.5:3b', baseUrl: 'http://127.0.0.1:11434', editableEndpoint: true, placeholder: '' },
      { id: 'custom:openai', group: 'Tùy chỉnh riêng', label: 'Mô hình tùy chỉnh khác', provider: 'openai', model: '', baseUrl: 'https://api.openai.com/v1', editableEndpoint: true, placeholder: 'Dán khóa API vào đây' }
    ];

    function normBaseUrl(u) {
      return String(u || '').trim().replace(/\/+$/, '').replace(/\/chat\/completions$/i, '').toLowerCase();
    }

    // Pick currently active model from server config (khớp cả model lẫn Base URL để không ghi đè URL tùy chỉnh!)
    const firstCloud = foList.find(function (x) { return x === 'gemini' || x === 'openai' || x === 'ollama'; }) || 'gemini';
    let selectedId = 'gemini:models/gemini-4-hydrogen';
    if (firstCloud === 'openai' && oai.model) {
      const savedBaseNorm = normBaseUrl(oai.base_url);
      const mOai = PRESETS.find(function (it) {
        return it.provider === 'openai' && it.id !== 'custom:openai' && it.model === oai.model && normBaseUrl(it.baseUrl) === savedBaseNorm;
      });
      selectedId = mOai ? mOai.id : 'custom:openai';
    } else if (firstCloud === 'ollama') {
      selectedId = 'ollama:qwen2.5:3b';
    } else if (gem.model) {
      const normGem = String(gem.model || '').replace(/^models\//i, '');
      const mGem = PRESETS.find(function (it) {
        return it.provider === 'gemini' && (it.model === gem.model || String(it.model || '').replace(/^models\//i, '') === normGem);
      });
      if (mGem) {
        selectedId = mGem.id;
      } else {
        PRESETS.unshift({
          id: 'gemini:' + gem.model,
          group: 'Google Gemini',
          label: gem.model + ' (Đang chọn)',
          provider: 'gemini',
          model: gem.model,
          baseUrl: '',
          editableEndpoint: false,
          placeholder: 'Dán khóa API Google Gemini vào đây'
        });
        selectedId = 'gemini:' + gem.model;
      }
    }

    const activeSt = data.active_status || {};
    const statusBannerHtml =
      '<div class="lumi-check-result" data-state="' + (activeSt.ready ? 'ok' : 'error') + '" style="margin-bottom:4px;">' +
        escHtml(activeSt.detail || (activeSt.ready ? 'Đã kết nối AI.' : 'Chưa kết nối AI.')) +
      '</div>';

    const oaiPillText = oai.ready
      ? 'OpenAI / 9Router: Đã kết nối'
      : (oai.configured ? 'OpenAI / 9Router: Chưa kết nối' : 'OpenAI / 9Router: Chưa cài đặt');
    const gemPillText = gem.ready ? 'Google Gemini: Đã kết nối' : 'Google Gemini: Chưa cài đặt';
    const ollPillText = oll.ready ? 'Ollama cục bộ: Đã kết nối' : 'Ollama cục bộ: Chưa chạy';

    // Build optgroup HTML
    const groups = [];
    const byGroup = {};
    PRESETS.forEach(function (it) {
      if (!byGroup[it.group]) {
        byGroup[it.group] = [];
        groups.push(it.group);
      }
      byGroup[it.group].push(it);
    });
    const optionsHtml = groups.map(function (g) {
      return '<optgroup label="' + escHtml(g) + '">' +
        byGroup[g].map(function (it) {
          return '<option value="' + escHtml(it.id) + '"' + (it.id === selectedId ? ' selected' : '') + '>' + escHtml(it.label) + '</option>';
        }).join('') +
      '</optgroup>';
    }).join('');

    if (!authed && dom.adminTokenControls) {
      dom.adminTokenControls.hidden = false;
    }

    const initModelVal = (firstCloud === 'ollama') ? (oll.model || 'qwen2.5:3b') : (oai.model || 'gpt-4o-mini');
    const initBaseVal = (firstCloud === 'ollama') ? (oll.base_url || 'http://127.0.0.1:11434') : (oai.base_url || 'http://127.0.0.1:20128/v1');

    dom.adminModalContent.innerHTML =
      '<div class="lumi-panel-head" style="max-width:680px;">' +
        '<div>' +
          '<h3>Chọn mô hình AI và nhập khóa kết nối</h3>' +
          '<div style="font-size:12.5px;color:var(--text-muted);margin-top:2px;">Chọn mô hình, dán khóa API rồi bấm Kiểm tra khóa hoặc Lưu và áp dụng. Khi lưu mô hình mới, cấu hình cũ sẽ tự động được gỡ bỏ.</div>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-simple-key-card">' +
        statusBannerHtml +
        '<div class="lumi-field">' +
          '<label for="simpleModelSelect">Chọn mô hình AI</label>' +
          '<select id="simpleModelSelect">' + optionsHtml + '</select>' +
        '</div>' +
        '<div id="simpleCustomRow" class="lumi-grid-2" hidden>' +
          '<div class="lumi-field">' +
            '<label for="simpleCustomModel">Tên mô hình</label>' +
            '<input type="text" id="simpleCustomModel" value="' + escHtml(initModelVal) + '" placeholder="Nhập tên mô hình">' +
          '</div>' +
          '<div class="lumi-field">' +
            '<label for="simpleCustomBaseUrl">Địa chỉ máy chủ</label>' +
            '<input type="text" id="simpleCustomBaseUrl" value="' + escHtml(initBaseVal) + '" placeholder="Nhập địa chỉ máy chủ kết nối">' +
          '</div>' +
        '</div>' +
        '<div id="simpleKeyFieldWrap" class="lumi-field">' +
          '<label for="simpleApiKeyInput">Khóa API</label>' +
          '<div class="lumi-secret-row">' +
            '<input type="password" id="simpleApiKeyInput" placeholder="Dán khóa API vào đây" autocomplete="off">' +
            '<button type="button" id="simplePasteKeyBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Dán</button>' +
            '<button type="button" id="simpleToggleKeyBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Hiện</button>' +
          '</div>' +
          '<div id="simpleSavedKeyHint" class="lumi-provider-masked"></div>' +
        '</div>' +
        '<div id="simpleOllamaNote" class="lumi-notice" hidden>Ollama chạy trực tiếp trên máy tính, không cần nhập khóa API.</div>' +
        '<div class="lumi-field">' +
          '<label for="simplePersonaStyleSelect">Phong cách ngôn ngữ trả lời</label>' +
          '<select id="simplePersonaStyleSelect">' + buildPersonaOptionsHtml(aiPersonaStyle) + '</select>' +
        '</div>' +
        '<div class="lumi-simple-key-actions">' +
          '<button type="button" id="simpleCheckKeyBtn" class="lumi-btn">Kiểm tra khóa</button>' +
          '<button type="button" id="simpleSaveKeyBtn" class="lumi-btn is-active">Lưu và áp dụng</button>' +
        '</div>' +
        '<div id="simpleCheckResult" class="lumi-check-result" hidden></div>' +
        '<div class="lumi-simple-status-strip">' +
          '<span class="lumi-simple-status-pill" data-live="' + (gem.ready ? 'true' : 'false') + '">' + gemPillText + '</span>' +
          '<span class="lumi-simple-status-pill" data-live="' + (oai.ready ? 'true' : 'false') + '">' + oaiPillText + '</span>' +
          '<span class="lumi-simple-status-pill" data-live="' + (oll.ready ? 'true' : 'false') + '">' + ollPillText + '</span>' +
        '</div>' +
      '</div>';

    const modelSel = document.getElementById('simpleModelSelect');
    const customRow = document.getElementById('simpleCustomRow');
    const customModelInp = document.getElementById('simpleCustomModel');
    const customBaseInp = document.getElementById('simpleCustomBaseUrl');
    const keyWrap = document.getElementById('simpleKeyFieldWrap');
    const keyInp = document.getElementById('simpleApiKeyInput');
    const savedHint = document.getElementById('simpleSavedKeyHint');
    const ollamaNote = document.getElementById('simpleOllamaNote');
    const checkResult = document.getElementById('simpleCheckResult');
    const simplePersonaSel = document.getElementById('simplePersonaStyleSelect');
    if (simplePersonaSel) {
      simplePersonaSel.addEventListener('change', function () {
        saveAiPersonaStyle(simplePersonaSel.value, false);
      });
    }

    function getSelectedPreset() {
      const val = modelSel ? modelSel.value : selectedId;
      return PRESETS.find(function (it) { return it.id === val; }) || PRESETS[0];
    }

    function getEffectiveConfig() {
      const preset = getSelectedPreset();
      if (preset.editableEndpoint) {
        return {
          provider: preset.provider,
          model: (customModelInp && customModelInp.value.trim()) || preset.model || 'gpt-4o-mini',
          baseUrl: (customBaseInp && customBaseInp.value.trim()) || preset.baseUrl || 'https://api.openai.com/v1',
          preset: preset
        };
      }
      return {
        provider: preset.provider,
        model: preset.model,
        baseUrl: preset.baseUrl,
        preset: preset
      };
    }

    const toggleBtn = document.getElementById('simpleToggleKeyBtn');

    function getInputRawKey() {
      const val = (keyInp && keyInp.value.trim()) || '';
      if (!val || val.indexOf('****') !== -1) return '';
      return val;
    }

    function syncSimpleFormState(isUserSwitch, preserveTypedKey) {
      const preset = getSelectedPreset();
      const isOllama = preset.provider === 'ollama';
      const showEndpoint = Boolean(preset.editableEndpoint);
      if (customRow) customRow.hidden = !showEndpoint;
      if (showEndpoint && isUserSwitch) {
        if (customModelInp) {
          customModelInp.value = preset.model || (isOllama ? (oll.model || 'qwen2.5:3b') : (oai.model || 'gpt-4o-mini'));
        }
        if (customBaseInp) {
          customBaseInp.value = preset.baseUrl || (isOllama ? (oll.base_url || 'http://127.0.0.1:11434') : (oai.base_url || 'https://api.openai.com/v1'));
        }
      }
      if (keyWrap) keyWrap.hidden = isOllama;
      if (ollamaNote) ollamaNote.hidden = !isOllama;
      if (keyInp) keyInp.placeholder = preset.placeholder || 'Dán API Key vào đây...';
      if (checkResult) checkResult.hidden = true;

      // Luôn hiển thị key đã lưu ngay trong ô nhập (dạng che an toàn sk-a**********4c99) để không bị trắng ô sau khi Lưu
      const eff = getEffectiveConfig();
      let savedMasked = '';
      if (preset.provider === 'gemini') {
        savedMasked = gem.masked_key || '';
      } else if (preset.provider === 'openai') {
        const sameBase = !isUserSwitch || !oai.base_url || normBaseUrl(eff.baseUrl) === normBaseUrl(oai.base_url);
        savedMasked = sameBase ? (oai.masked_key || '') : '';
      }
      if (keyInp && !isOllama && !preserveTypedKey) {
        const curRaw = getInputRawKey();
        if (!curRaw || isUserSwitch) {
          keyInp.value = savedMasked;
          if (savedMasked) {
            keyInp.type = 'text';
            if (toggleBtn) toggleBtn.textContent = 'Ẩn';
          } else {
            keyInp.type = 'password';
            if (toggleBtn) toggleBtn.textContent = 'Hiện';
          }
        }
      }

      if (savedHint) {
        if (preset.provider === 'gemini') {
          savedHint.textContent = gem.masked_key
            ? ('Đã lưu an toàn trên máy chủ (' + gem.masked_key + ') — bấm vào ô để dán key mới nếu muốn thay thế.')
            : 'Chưa lưu API Key Google Gemini (lấy miễn phí tại aistudio.google.com/apikey).';
        } else if (preset.provider === 'openai') {
          savedHint.textContent = savedMasked
            ? ('Đã lưu an toàn trên máy chủ (' + savedMasked + ') — bấm vào ô để dán key mới nếu muốn thay thế.')
            : 'Chưa lưu API Key cho nhà cung cấp này — hãy dán key mới rồi bấm Lưu & Áp dụng.';
        } else {
          savedHint.textContent = '';
        }
      }
    }

    syncSimpleFormState(false, false);
    if (postNotice && checkResult) {
      checkResult.hidden = false;
      checkResult.setAttribute('data-state', postNotice.state || 'ok');
      checkResult.textContent = postNotice.text || '';
    }
    if (modelSel) {
      modelSel.addEventListener('change', function () { syncSimpleFormState(true, false); });
    }

    function autoSelectProviderFromKey(rawKey) {
      const k = String(rawKey || '').trim();
      if (!k || k.indexOf('****') !== -1 || !modelSel) return;
      const cur = getSelectedPreset();
      if (/^sk-[0-9a-f]{16}-[a-z0-9]{6}-[0-9a-f]{8}$/i.test(k) && cur.provider === 'gemini') {
        modelSel.value = '9router:gh/gpt-4o-mini';
        syncSimpleFormState(true, true);
        showToast('Phát hiện khóa 9Router — đã tự chuyển sang 9Router.');
      } else if (/^(?:AIza[0-9A-Za-z_-]{20,}|AQ\.[0-9A-Za-z_.-]{20,})$/.test(k) && cur.provider !== 'gemini') {
        modelSel.value = 'gemini:models/gemini-4-hydrogen';
        syncSimpleFormState(true, true);
        showToast('Phát hiện khóa Google Gemini — đã tự chuyển sang Gemini 4 Hydrogen.');
      } else if (/^gsk_[0-9A-Za-z_-]{16,}$/.test(k) && cur.id !== 'openai:llama-3.3-70b-versatile') {
        modelSel.value = 'openai:llama-3.3-70b-versatile';
        syncSimpleFormState(true, true);
        showToast('Phát hiện khóa Groq — đã tự chuyển sang Groq Llama 3.3 70B.');
      } else if (/^sk-or-[0-9A-Za-z_-]{16,}$/.test(k) && cur.id !== 'openai:anthropic/claude-3.5-sonnet') {
        modelSel.value = 'openai:anthropic/claude-3.5-sonnet';
        syncSimpleFormState(true, true);
        showToast('Phát hiện khóa OpenRouter — đã tự chuyển sang OpenRouter.');
      }
    }

    if (keyInp) {
      keyInp.addEventListener('focus', function () {
        if (keyInp.value && keyInp.value.indexOf('****') !== -1) {
          try { keyInp.select(); } catch (_e) {}
        }
      });
      keyInp.addEventListener('input', function () {
        autoSelectProviderFromKey(keyInp.value);
      });
    }

    const pasteBtn = document.getElementById('simplePasteKeyBtn');
    if (pasteBtn && keyInp) {
      pasteBtn.addEventListener('click', async function () {
        try {
          if (navigator.clipboard && navigator.clipboard.readText) {
            const clip = (await navigator.clipboard.readText() || '').trim();
            if (clip) {
              keyInp.value = clip;
              keyInp.type = 'text';
              if (toggleBtn) toggleBtn.textContent = 'Ẩn';
              autoSelectProviderFromKey(clip);
              keyInp.focus();
              showToast('Đã dán API Key từ bộ nhớ tạm.');
              return;
            }
          }
        } catch (_e) {}
        keyInp.focus();
        showToast('Nhấn Ctrl+V để dán API Key.');
      });
    }

    if (toggleBtn && keyInp) {
      toggleBtn.addEventListener('click', function () {
        const show = keyInp.type === 'password';
        keyInp.type = show ? 'text' : 'password';
        toggleBtn.textContent = show ? 'Ẩn' : 'Hiện';
      });
    }

    // CHECK KEY (kiểm tra trực tiếp key vừa dán hoặc key đã lưu — 1 chạm không cần token trên localhost)
    document.getElementById('simpleCheckKeyBtn').addEventListener('click', async function () {
      const cfg = getEffectiveConfig();
      const rawKey = getInputRawKey();
      if (checkResult) {
        checkResult.hidden = false;
        checkResult.removeAttribute('data-state');
        checkResult.textContent = 'Đang kiểm tra kết nối tới ' + cfg.model + '...';
      }
      const r = await apiJson('/api/admin/providers/test', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify({
          provider: cfg.provider,
          api_key: rawKey,
          model: cfg.model,
          base_url: cfg.baseUrl
        })
      });
      if (!r.ok) {
        if (r.status === 401 && dom.adminTokenControls) dom.adminTokenControls.hidden = false;
        const errMsg = (r.data && r.data.error && r.data.error.message) || 'Không thể kiểm tra kết nối máy chủ.';
        if (checkResult) {
          checkResult.setAttribute('data-state', 'error');
          checkResult.textContent = 'Không thể kiểm tra kết nối. ' + errMsg;
        }
        return;
      }
      const ok = Boolean(r.data.ok);
      const availList = Array.isArray(r.data.available_models) && r.data.available_models.length
        ? (' Mô hình hỗ trợ: ' + r.data.available_models.slice(0, 4).join(', ') + '.')
        : '';
      if (checkResult) {
        checkResult.setAttribute('data-state', ok ? 'ok' : 'error');
        checkResult.textContent =
          (ok ? 'Đã kết nối AI thành công. ' : 'Chưa kết nối được AI. ') +
          (r.data.detail || (ok ? 'Sẵn sàng sử dụng.' : 'Vui lòng kiểm tra lại khóa API.')) +
          availList;
      }
    });

    // LƯU & ÁP DỤNG NGAY (lưu độc quyền 1 model mới & tự động xóa sạch toàn bộ cấu hình/key của model cũ)
    const saveBtn = document.getElementById('simpleSaveKeyBtn');
    saveBtn.addEventListener('click', async function () {
      const cfg = getEffectiveConfig();
      const rawKey = getInputRawKey();
      if (cfg.provider === 'gemini' && rawKey && rawKey.indexOf('sk-') === 0) {
        if (checkResult) {
          checkResult.hidden = false;
          checkResult.setAttribute('data-state', 'error');
          checkResult.textContent = 'Khóa này không phải khóa Google Gemini. Hãy chọn 9Router, OpenAI, DeepSeek hoặc mô hình tùy chỉnh.';
        }
        return;
      }

      const sameGemini = cfg.provider === 'gemini' && Boolean(gem.configured);
      const sameOpenAi = cfg.provider === 'openai' && Boolean(oai.configured) && normBaseUrl(cfg.baseUrl) === normBaseUrl(oai.base_url);
      if (cfg.provider !== 'ollama' && !rawKey && !sameGemini && !sameOpenAi) {
        if (checkResult) {
          checkResult.hidden = false;
          checkResult.setAttribute('data-state', 'error');
          checkResult.textContent = 'Bạn vừa đổi sang nhà cung cấp mới. Hãy dán khóa API mới vào ô Khóa API trước khi bấm Lưu và áp dụng.';
        }
        if (keyInp) keyInp.focus();
        return;
      }

      const updates = {};
      if (cfg.provider === 'gemini') {
        if (rawKey) updates.GEMINI_API_KEY = rawKey;
        updates.GEMINI_MODEL = cfg.model;
        updates.GEMINI_VISION_MODEL = cfg.model;
        if (String(cfg.model || '').indexOf('gemini-4') !== -1) {
          updates.GEMINI_THINKING_LEVEL = 'high';
        }
        updates.LLM_FAILOVER_ORDER = 'kb,gemini,offline_rules';
      } else if (cfg.provider === 'openai') {
        const cleanBase = (cfg.baseUrl || 'https://api.openai.com/v1').replace(/\/+$/, '');
        if (rawKey) {
          updates.OPENAI_API_KEY = rawKey;
          updates.LLM_API_KEY = rawKey;
        }
        let endpointUrl = cleanBase;
        if (!endpointUrl.endsWith('/chat/completions')) {
          try {
            const parsed = new URL(endpointUrl);
            endpointUrl = (parsed.pathname && parsed.pathname !== '/')
              ? (endpointUrl + '/chat/completions')
              : (endpointUrl + '/v1/chat/completions');
          } catch (_e) {
            endpointUrl = endpointUrl + '/chat/completions';
          }
        }
        updates.OPENAI_BASE_URL = cleanBase;
        updates.LLM_ENDPOINT = endpointUrl;
        updates.LLM_MODEL = cfg.model;
        updates.LLM_FAILOVER_ORDER = 'kb,openai,offline_rules';
      } else if (cfg.provider === 'ollama') {
        updates.LOCAL_LLM_URL = (cfg.baseUrl || 'http://127.0.0.1:11434').replace(/\/+$/, '');
        updates.LOCAL_LLM_MODEL = cfg.model || 'qwen2.5:3b';
        updates.LLM_FAILOVER_ORDER = 'kb,ollama,offline_rules';
      }

      const prevLabel = saveBtn.textContent;
      saveBtn.disabled = true;
      saveBtn.textContent = 'Đang lưu...';
      if (checkResult) {
        checkResult.hidden = false;
        checkResult.removeAttribute('data-state');
        checkResult.textContent = 'Đang lưu cấu hình mới và gỡ bỏ mô hình cũ...';
      }

      const r = await apiJson('/api/admin/providers', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify({ updates: updates, replace_provider: cfg.provider })
      });
      saveBtn.disabled = false;
      saveBtn.textContent = prevLabel;

      if (r.ok) {
        const removed = Array.isArray(r.data.removed_keys) ? r.data.removed_keys : [];
        const removedNote = removed.length ? ' Đã tự động xóa cấu hình của mô hình cũ.' : '';
        await refreshCapabilitiesBadges();
        const probe = await apiJson('/api/admin/providers/test', {
          method: 'POST',
          headers: adminHeaders(),
          body: JSON.stringify({ provider: cfg.provider, model: cfg.model, base_url: cfg.baseUrl })
        });
        const probeOk = Boolean(probe.ok && probe.data && probe.data.ok);
        const probeDetail = (probe.data && probe.data.detail) || '';
        const noticeText = (probeOk ? 'Đã lưu và kết nối AI thành công. ' : 'Đã lưu cấu hình nhưng chưa kết nối được AI. ') +
          probeDetail + removedNote;
        showToast('Đã lưu mô hình AI thành công.');
        renderAdminProvidersTab({ state: probeOk ? 'ok' : 'error', text: noticeText });
      } else {
        if (r.status === 401 && dom.adminTokenControls) dom.adminTokenControls.hidden = false;
        const errMsg = (r.data && r.data.error && r.data.error.message) || 'Không thể lưu cấu hình.';
        if (checkResult) {
          checkResult.hidden = false;
          checkResult.setAttribute('data-state', 'error');
          checkResult.textContent = 'Không thể lưu cấu hình. ' + errMsg;
        }
        showToast('Không thể lưu cấu hình.');
      }
    });
  }

  /* TAB 4: CLOSED-LOOP ITERATIVE TRAINING & REVIEW QUEUE */
  async function renderAdminTrainingTab() {
    const [qRes, kbRes, runsRes] = await Promise.all([
      apiJson('/api/training/review_queue', { headers: adminHeaders() }),
      apiJson('/api/training/knowledge', { headers: adminHeaders() }),
      apiJson('/api/training/runs', { headers: adminHeaders() })
    ]);
    if (!qRes.ok) {
      if (qRes.status === 401) {
        adminVerified = false;
        syncAdminAuthUi();
      }
      renderAdminAuthGate({
        title: 'Mở khóa mục Huấn luyện và Duyệt lỗi',
        description: 'Nhập mã xác thực quản trị để xem hàng đợi lỗi tự động, dạy tri thức chuẩn mới cho Robot LUMI và chạy đánh giá độ chính xác.',
        errorMsg: qRes.status === 429 ? extractApiError(qRes.data, '') : ''
      });
      return;
    }
    if (!adminVerified) {
      adminVerified = true;
      syncAdminAuthUi();
    }
    const queue = qRes.data.items || [];
    const kbItems = (kbRes.ok && kbRes.data.items) || [];
    const runs = (runsRes.ok && runsRes.data.runs) || [];
    const latestFailed = (runsRes.ok && runsRes.data.latest_failed_items) || [];
    const latestRun = runs[0] || null;

    let queueRows = '';
    if (!queue.length) {
      queueRows = '<tr><td colspan="4" style="color:var(--text-muted);">Hàng đợi sạch - chưa có câu trả lời bị gắn cờ lỗi.</td></tr>';
    } else {
      queue.slice(0, 20).forEach(function (it) {
        const qText = it.user_text_clean || it.user_text || '';
        const reasonText = it.reason_code || it.reason || 'FLAGGED';
        queueRows +=
          '<tr>' +
            '<td class="lumi-col-nowrap"><span class="lumi-tag lumi-tag-warn">' + escHtml(reasonText) + '</span></td>' +
            '<td class="lumi-col-desc">' + escHtml(qText) + '</td>' +
            '<td class="lumi-col-desc">' + escHtml(it.bot_reply || '') + '</td>' +
            '<td class="lumi-col-nowrap">' +
              '<button type="button" class="lumi-btn lumi-btn-sm review-teach-btn" data-id="' + it.id + '" data-q="' + escHtml(qText) + '" data-lang="' + escHtml(it.lang || 'vi') + '">Duyệt và dạy</button> ' +
              '<button type="button" class="lumi-btn lumi-btn-sm lumi-btn-ghost review-dismiss-btn" data-id="' + it.id + '">Bỏ qua</button>' +
            '</td>' +
          '</tr>';
      });
    }

    let failedSectionHtml = '';
    if (latestFailed.length) {
      const failedRows = latestFailed.slice(0, 12).map(function (fc) {
        const exp = Array.isArray(fc.expected_keywords) ? fc.expected_keywords.join(', ') : '';
        return (
          '<tr>' +
            '<td class="lumi-mono lumi-col-nowrap">' + escHtml(String(fc.lang || 'vi').toUpperCase()) + '</td>' +
            '<td class="lumi-col-desc"><strong>' + escHtml(fc.input_text || '') + '</strong>' +
              (exp ? '<div style="font-size:12px;color:var(--text-muted);margin-top:2px;">Từ khóa kỳ vọng: ' + escHtml(exp) + '</div>' : '') +
            '</td>' +
            '<td class="lumi-col-desc">' + escHtml(fc.actual_reply || '') + '</td>' +
            '<td class="lumi-col-nowrap"><button type="button" class="lumi-btn lumi-btn-sm failed-teach-btn" data-q="' + escHtml(fc.input_text || '') + '" data-lang="' + escHtml(fc.lang || 'vi') + '" data-kw="' + escHtml(exp) + '">Dạy lại</button></td>' +
          '</tr>'
        );
      }).join('');
      failedSectionHtml =
        '<div class="lumi-modal-section-head">' +
          '<div class="lumi-kpi-label">Câu chưa đạt ở đợt đánh giá gần nhất (' + latestFailed.length + ')</div>' +
        '</div>' +
        '<div class="lumi-table-card"><div class="lumi-table-wrap"><table class="lumi-table">' +
          '<thead><tr><th>Ngôn ngữ</th><th>Câu hỏi kiểm thử</th><th>Câu trả lời thực tế</th><th>Thao tác</th></tr></thead>' +
          '<tbody>' + failedRows + '</tbody>' +
        '</table></div></div>';
    }

    function buildKbRowsHtml(filterText) {
      const q = String(filterText || '').trim().toLowerCase();
      const filtered = q
        ? kbItems.filter(function (it) {
            const blob = (String(it.question_norm || it.question_pattern || '') + ' ' +
              String(it.answer_text || it.approved_answer || '') + ' ' +
              String(it.keywords || '')).toLowerCase();
            return blob.indexOf(q) !== -1;
          })
        : kbItems;
      if (!filtered.length) {
        return '<tr><td colspan="4" style="color:var(--text-muted);">' +
          (q ? 'Không tìm thấy mục tri thức phù hợp với từ khóa.' : 'Chưa có tri thức nào được dạy thêm.') +
        '</td></tr>';
      }
      return filtered.slice(0, 40).map(function (it) {
        const qNorm = it.question_norm || it.question_pattern || '';
        const ans = it.answer_text || it.approved_answer || '';
        return (
          '<tr>' +
            '<td class="lumi-mono lumi-col-nowrap">#' + it.id + '</td>' +
            '<td class="lumi-mono lumi-col-nowrap">' + escHtml(String(it.lang || 'vi').toUpperCase()) + '</td>' +
            '<td class="lumi-col-desc"><strong>' + escHtml(qNorm) + '</strong>' +
              '<div style="font-size:12px;color:var(--text-muted);margin-top:2px;">' + escHtml(ans) + '</div>' +
              (it.valid_until ? '<div style="font-size:11.5px;color:var(--text-muted);margin-top:2px;">Hiệu lực đến: ' + escHtml(it.valid_until) + '</div>' : '') +
            '</td>' +
            '<td class="lumi-col-nowrap">' +
              '<button type="button" class="lumi-btn lumi-btn-sm lumi-btn-ghost kb-edit-btn" data-id="' + it.id + '">Sửa</button> ' +
              '<button type="button" class="lumi-btn lumi-btn-sm lumi-btn-ghost kb-del-btn" data-id="' + it.id + '">Xóa</button>' +
            '</td>' +
          '</tr>'
        );
      }).join('');
    }

    const corePct = latestRun ? (latestRun.accuracy_pct ?? latestRun.core_pass_rate ?? '--') : '--';
    const holdPct = latestRun ? (latestRun.holdout_accuracy_pct ?? latestRun.holdout_pass_rate ?? '--') : '--';

    dom.adminModalContent.innerHTML =
      '<div class="lumi-panel-head">' +
        '<h3>Huấn luyện và duyệt lỗi câu trả lời</h3>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;">' +
          '<button type="button" id="runTrainingRoundBtn" class="lumi-btn lumi-btn-sm">Chạy đợt đánh giá mới</button>' +
          '<button type="button" id="exportJsonlBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Xuất dữ liệu JSONL</button>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-kpi-row">' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Số đợt đã chạy</div><div class="lumi-kpi-value">' + runs.length + '</div></div>' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Tỷ lệ đạt bộ chuẩn</div><div class="lumi-kpi-value">' + escHtml(corePct) + (corePct === '--' ? '' : '%') + '</div></div>' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Tỷ lệ đạt kiểm thử</div><div class="lumi-kpi-value">' + escHtml(holdPct) + (holdPct === '--' ? '' : '%') + '</div></div>' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Tri thức đã dạy</div><div class="lumi-kpi-value">' + kbItems.length + '</div></div>' +
      '</div>' +
      '<div class="lumi-card" id="teachFormCard">' +
        '<div class="lumi-modal-section-head">' +
          '<div class="lumi-kpi-label" id="teachFormHeading">Dạy tri thức chuẩn mới cho Lumi</div>' +
          '<button type="button" id="resetTeachFormBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost" hidden>Hủy chỉnh sửa</button>' +
        '</div>' +
        '<div id="teachContextBanner" class="lumi-teach-banner" hidden>' +
          '<span id="teachContextText"></span>' +
          '<button type="button" id="clearTeachContextBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Bỏ liên kết</button>' +
        '</div>' +
        '<div class="lumi-grid-2">' +
          '<div class="lumi-field"><label for="teachQ">Mẫu câu hỏi</label><input type="text" id="teachQ" placeholder="Ví dụ: Học phí ngành công nghệ thông tin năm nay bao nhiêu?"></div>' +
          '<div class="lumi-field"><label for="teachLang">Ngôn ngữ</label><select id="teachLang"><option value="vi">Tiếng Việt</option><option value="en">Tiếng Anh</option><option value="zh">Tiếng Trung</option><option value="ko">Tiếng Hàn</option><option value="ja">Tiếng Nhật</option></select></div>' +
        '</div>' +
        '<div class="lumi-field"><label for="teachA">Câu trả lời chuẩn đã kiểm chứng</label><textarea id="teachA" rows="3" placeholder="Nhập thông tin chính xác cần dạy cho Lumi..."></textarea></div>' +
        '<div class="lumi-grid-3">' +
          '<div class="lumi-field"><label for="teachKw">Từ khóa khớp</label><input type="text" id="teachKw" placeholder="học phí, ngành học"></div>' +
          '<div class="lumi-field"><label for="teachNegKw">Từ khóa loại trừ</label><input type="text" id="teachNegKw" placeholder="ký túc xá, miễn giảm"></div>' +
          '<div class="lumi-field"><label for="teachValidUntil">Hạn hiệu lực (YYYY-MM-DD)</label><input type="text" id="teachValidUntil" placeholder="2027-06-30"></div>' +
        '</div>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;">' +
          '<button type="button" id="submitTeachBtn" class="lumi-btn lumi-btn-sm">Lưu và áp dụng</button>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-modal-section-head">' +
        '<div class="lumi-kpi-label">Hàng đợi duyệt lỗi tự động (' + queue.length + ')</div>' +
      '</div>' +
      '<div class="lumi-table-card"><div class="lumi-table-wrap"><table class="lumi-table">' +
        '<thead><tr><th>Lý do</th><th>Câu hỏi</th><th>Câu trả lời trước đó</th><th>Thao tác</th></tr></thead>' +
        '<tbody>' + queueRows + '</tbody>' +
      '</table></div></div>' +
      failedSectionHtml +
      '<div class="lumi-modal-section-head">' +
        '<div class="lumi-kpi-label">Kho tri thức đã dạy (' + kbItems.length + ')</div>' +
        '<input type="text" id="kbSearchInput" class="lumi-inline-input" placeholder="Tìm nhanh trong kho tri thức...">' +
      '</div>' +
      '<div class="lumi-table-card"><div class="lumi-table-wrap"><table class="lumi-table">' +
        '<thead><tr><th>Mã</th><th>Ngôn ngữ</th><th>Câu hỏi và câu trả lời chuẩn</th><th>Thao tác</th></tr></thead>' +
        '<tbody id="kbTableBody">' + buildKbRowsHtml('') + '</tbody>' +
      '</table></div></div>';

    let pendingReviewId = null;
    let editingKbId = null;

    const teachCard = document.getElementById('teachFormCard');
    const teachHeading = document.getElementById('teachFormHeading');
    const resetFormBtn = document.getElementById('resetTeachFormBtn');
    const ctxBanner = document.getElementById('teachContextBanner');
    const ctxText = document.getElementById('teachContextText');
    const submitTeachBtn = document.getElementById('submitTeachBtn');
    const kbBody = document.getElementById('kbTableBody');
    const kbSearch = document.getElementById('kbSearchInput');

    function syncTeachContextUi() {
      if (editingKbId) {
        if (teachHeading) teachHeading.textContent = 'Chỉnh sửa mục tri thức #' + editingKbId;
        if (submitTeachBtn) submitTeachBtn.textContent = 'Cập nhật mục #' + editingKbId;
        if (resetFormBtn) resetFormBtn.hidden = false;
        if (ctxBanner) ctxBanner.hidden = true;
      } else if (pendingReviewId) {
        if (teachHeading) teachHeading.textContent = 'Dạy tri thức chuẩn mới cho Lumi';
        if (submitTeachBtn) submitTeachBtn.textContent = 'Lưu và đánh dấu đã duyệt';
        if (resetFormBtn) resetFormBtn.hidden = false;
        if (ctxBanner && ctxText) {
          ctxText.textContent = 'Đang xử lý mục báo lỗi #' + pendingReviewId + ' — khi lưu sẽ tự động đánh dấu Đã xử lý khỏi hàng đợi.';
          ctxBanner.hidden = false;
        }
      } else {
        if (teachHeading) teachHeading.textContent = 'Dạy tri thức chuẩn mới cho Lumi';
        if (submitTeachBtn) submitTeachBtn.textContent = 'Lưu và áp dụng';
        if (resetFormBtn) resetFormBtn.hidden = true;
        if (ctxBanner) ctxBanner.hidden = true;
      }
    }

    function clearTeachForm() {
      pendingReviewId = null;
      editingKbId = null;
      document.getElementById('teachQ').value = '';
      document.getElementById('teachA').value = '';
      document.getElementById('teachKw').value = '';
      document.getElementById('teachNegKw').value = '';
      document.getElementById('teachValidUntil').value = '';
      document.getElementById('teachLang').value = 'vi';
      syncTeachContextUi();
    }

    if (resetFormBtn) resetFormBtn.addEventListener('click', clearTeachForm);
    const clearCtxBtn = document.getElementById('clearTeachContextBtn');
    if (clearCtxBtn) {
      clearCtxBtn.addEventListener('click', function () {
        pendingReviewId = null;
        syncTeachContextUi();
      });
    }

    submitTeachBtn.addEventListener('click', async function () {
      const q = document.getElementById('teachQ').value.trim();
      const a = document.getElementById('teachA').value.trim();
      if (!q || !a) {
        showToast('Cần nhập đủ mẫu câu hỏi và câu trả lời chuẩn.');
        return;
      }
      const prevLabel = submitTeachBtn.textContent;
      submitTeachBtn.disabled = true;
      submitTeachBtn.textContent = 'Đang lưu...';
      const payload = {
        question_pattern: q,
        approved_answer: a,
        lang: document.getElementById('teachLang').value,
        keywords: document.getElementById('teachKw').value.trim(),
        negative_keywords: document.getElementById('teachNegKw').value.trim(),
        valid_until: document.getElementById('teachValidUntil').value.trim() || null
      };
      if (editingKbId) payload.id = editingKbId;
      if (pendingReviewId) payload.review_id = pendingReviewId;
      const r = await apiJson('/api/training/knowledge', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify(payload)
      });
      submitTeachBtn.disabled = false;
      submitTeachBtn.textContent = prevLabel;
      if (r.ok) {
        showToast(editingKbId
          ? ('Đã cập nhật mục tri thức #' + editingKbId + ' thành công.')
          : (pendingReviewId
            ? ('Đã dạy tri thức mới và đóng mục báo lỗi #' + pendingReviewId + '.')
            : 'Đã dạy tri thức mới và đồng bộ kho tri thức thành công.'));
        renderAdminTrainingTab();
      } else {
        showToast('Lưu thất bại: ' + extractApiError(r.data, 'mã ' + r.status));
      }
    });

    const runBtn = document.getElementById('runTrainingRoundBtn');
    runBtn.addEventListener('click', async function () {
      const prevLabel = runBtn.textContent;
      runBtn.disabled = true;
      runBtn.textContent = 'Đang đánh giá...';
      showToast('Đang chạy đợt đánh giá bộ chuẩn và kiểm thử...');
      const r = await apiJson('/api/training/run', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify({ max_core: 40 })
      });
      runBtn.disabled = false;
      runBtn.textContent = prevLabel;
      if (r.ok) {
        const runObj = r.data.run || r.data;
        showToast('Đợt #' + runObj.round_number + ': Bộ chuẩn ' + (runObj.accuracy_pct ?? runObj.core_pass_rate) + '% | Kiểm thử ' + (runObj.holdout_accuracy_pct ?? runObj.holdout_pass_rate) + '%');
        renderAdminTrainingTab();
      } else {
        showToast('Chạy đánh giá thất bại: ' + extractApiError(r.data, 'mã ' + r.status));
      }
    });

    document.getElementById('exportJsonlBtn').addEventListener('click', async function () {
      const resp = await fetch('/api/training/export.jsonl', { headers: adminHeaders() });
      if (!resp.ok) {
        showToast('Không thể xuất dữ liệu huấn luyện (mã ' + resp.status + ').');
        return;
      }
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'lumi_training_dataset.jsonl';
      a.click();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      showToast('Đã tải xuống tệp lumi_training_dataset.jsonl.');
    });

    dom.adminModalContent.querySelectorAll('.review-teach-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        editingKbId = null;
        pendingReviewId = Number(btn.getAttribute('data-id')) || null;
        document.getElementById('teachQ').value = btn.getAttribute('data-q') || '';
        document.getElementById('teachLang').value = btn.getAttribute('data-lang') || 'vi';
        syncTeachContextUi();
        if (teachCard) teachCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
        document.getElementById('teachA').focus();
      });
    });

    dom.adminModalContent.querySelectorAll('.failed-teach-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        editingKbId = null;
        pendingReviewId = null;
        document.getElementById('teachQ').value = btn.getAttribute('data-q') || '';
        document.getElementById('teachLang').value = btn.getAttribute('data-lang') || 'vi';
        document.getElementById('teachKw').value = btn.getAttribute('data-kw') || '';
        syncTeachContextUi();
        if (teachCard) teachCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
        document.getElementById('teachA').focus();
      });
    });

    dom.adminModalContent.querySelectorAll('.review-dismiss-btn').forEach(function (btn) {
      btn.addEventListener('click', async function () {
        btn.disabled = true;
        const r = await apiJson('/api/training/review_queue/dismiss', {
          method: 'POST',
          headers: adminHeaders(),
          body: JSON.stringify({ id: Number(btn.getAttribute('data-id')) })
        });
        if (r.ok) {
          showToast('Đã bỏ qua mục báo lỗi.');
          renderAdminTrainingTab();
        } else {
          btn.disabled = false;
          showToast('Không thể bỏ qua: ' + extractApiError(r.data, 'mã ' + r.status));
        }
      });
    });

    function wireKbRowButtons() {
      if (!kbBody) return;
      kbBody.querySelectorAll('.kb-edit-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
          const recId = Number(btn.getAttribute('data-id'));
          const found = kbItems.find(function (x) { return Number(x.id) === recId; });
          if (!found) return;
          pendingReviewId = null;
          editingKbId = recId;
          document.getElementById('teachQ').value = found.question_norm || found.question_pattern || '';
          document.getElementById('teachA').value = found.answer_text || found.approved_answer || '';
          document.getElementById('teachLang').value = found.lang || 'vi';
          document.getElementById('teachKw').value = found.keywords || '';
          document.getElementById('teachNegKw').value = found.negative_keywords || '';
          document.getElementById('teachValidUntil').value = found.valid_until || '';
          syncTeachContextUi();
          if (teachCard) teachCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
          document.getElementById('teachA').focus();
        });
      });

      kbBody.querySelectorAll('.kb-del-btn').forEach(function (btn) {
        let armTimer = null;
        btn.addEventListener('click', async function () {
          if (btn.getAttribute('data-armed') !== '1') {
            btn.setAttribute('data-armed', '1');
            btn.textContent = 'Xác nhận xóa';
            btn.classList.add('lumi-btn-danger');
            armTimer = setTimeout(function () {
              btn.removeAttribute('data-armed');
              btn.textContent = 'Xóa';
              btn.classList.remove('lumi-btn-danger');
            }, 4000);
            return;
          }
          if (armTimer) clearTimeout(armTimer);
          btn.disabled = true;
          const r = await apiJson('/api/training/knowledge?id=' + encodeURIComponent(btn.getAttribute('data-id')), {
            method: 'DELETE',
            headers: adminHeaders()
          });
          if (r.ok) {
            showToast('Đã xóa mục tri thức #' + btn.getAttribute('data-id') + '.');
            renderAdminTrainingTab();
          } else {
            btn.disabled = false;
            showToast('Xóa thất bại: ' + extractApiError(r.data, 'mã ' + r.status));
          }
        });
      });
    }

    wireKbRowButtons();
    if (kbSearch && kbBody) {
      kbSearch.addEventListener('input', function () {
        kbBody.innerHTML = buildKbRowsHtml(kbSearch.value);
        wireKbRowButtons();
      });
    }
  }

  /* TAB 5: 6 REAL CONFIG FILES EDITOR */
  async function renderAdminConfigsTab() {
    const firstFile = CONFIG_FILES[0];
    const probeResp = await fetch('/api/config?file=' + encodeURIComponent(firstFile), { headers: adminHeaders() });
    if (probeResp.status === 401 || probeResp.status === 429) {
      let errData = {};
      try { errData = await probeResp.json(); } catch (_e) {}
      if (probeResp.status === 401) {
        adminVerified = false;
        syncAdminAuthUi();
      }
      renderAdminAuthGate({
        title: 'Mở khóa trình chỉnh sửa Tệp cấu hình',
        description: 'Nhập mã xác thực quản trị để xem và chỉnh sửa 6 tệp cấu hình hệ thống (JSON/YAML) kèm sao lưu an toàn tự động.',
        errorMsg: probeResp.status === 429 ? extractApiError(errData, '') : ''
      });
      return;
    }
    if (!adminVerified && probeResp.ok) {
      adminVerified = true;
      syncAdminAuthUi();
    }
    const initialText = probeResp.ok ? await probeResp.text() : '';

    const options = CONFIG_FILES.map(function (f) {
      return '<option value="' + f + '">' + f + '</option>';
    }).join('');
    dom.adminModalContent.innerHTML =
      '<div class="lumi-panel-head">' +
        '<h3>Chỉnh sửa tệp cấu hình hệ thống</h3>' +
        '<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">' +
          '<select id="cfgFileSelect" class="lumi-select-compact">' + options + '</select>' +
          '<button type="button" id="reloadCfgFileBtn" class="lumi-btn lumi-btn-sm lumi-btn-ghost">Tải lại</button>' +
          '<button type="button" id="saveCfgFileBtn" class="lumi-btn lumi-btn-sm">Lưu tệp cấu hình</button>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-field">' +
        '<div class="lumi-modal-section-head">' +
          '<label for="cfgFileEditor">Nội dung tệp cấu hình</label>' +
          '<span id="cfgFileMeta" class="lumi-mono" style="font-size:11.5px;color:var(--text-muted);"></span>' +
        '</div>' +
        '<textarea id="cfgFileEditor" class="mono-editor" spellcheck="false"></textarea>' +
      '</div>';

    const sel = document.getElementById('cfgFileSelect');
    const ed = document.getElementById('cfgFileEditor');
    const metaEl = document.getElementById('cfgFileMeta');
    const saveBtn = document.getElementById('saveCfgFileBtn');
    const reloadBtn = document.getElementById('reloadCfgFileBtn');

    function updateMeta(fname, text) {
      if (!metaEl) return;
      const lines = text ? text.split('\n').length : 0;
      metaEl.textContent = fname + ' · ' + lines + ' dòng';
    }

    async function loadCfg(fname) {
      ed.disabled = true;
      ed.value = 'Đang tải ' + fname + '...';
      const resp = await fetch('/api/config?file=' + encodeURIComponent(fname), { headers: adminHeaders() });
      ed.disabled = false;
      if (!resp.ok) {
        const d = await resp.json().catch(function () { return {}; });
        showToast('Không thể đọc tệp: ' + extractApiError(d, 'mã ' + resp.status));
        if (resp.status === 401 || resp.status === 429) {
          renderAdminConfigsTab();
        }
        return;
      }
      const txt = await resp.text();
      ed.value = txt;
      updateMeta(fname, txt);
    }

    ed.value = initialText;
    updateMeta(firstFile, initialText);

    sel.addEventListener('change', function () { loadCfg(sel.value); });
    reloadBtn.addEventListener('click', function () { loadCfg(sel.value); });
    saveBtn.addEventListener('click', async function () {
      const fname = sel.value;
      const prevLabel = saveBtn.textContent;
      saveBtn.disabled = true;
      saveBtn.textContent = 'Đang lưu...';
      const resp = await fetch('/api/config?file=' + encodeURIComponent(fname), {
        method: 'POST',
        headers: {
          'Content-Type': fname.endsWith('.json') ? 'application/json' : 'text/plain',
          'X-Robot-Token': adminToken
        },
        body: ed.value
      });
      saveBtn.disabled = false;
      saveBtn.textContent = prevLabel;
      if (resp.ok) {
        updateMeta(fname, ed.value);
        showToast('Đã lưu nguyên tử ' + fname + ' kèm bản sao lưu .bak.');
      } else {
        const d = await resp.json().catch(function () { return {}; });
        showToast('Lưu thất bại: ' + extractApiError(d, 'mã ' + resp.status));
      }
    });
  }

  /* TAB 6: 10-STEP POST, 9 CAPABILITIES, ARBITER SAFETY, TELEMETRY, BATTERY BMS & E-STOP */
  async function renderAdminDiagnosticsTab() {
    const [capRes, autoRes, metRes, arbRes] = await Promise.all([
      apiJson('/api/system/capabilities?refresh=1'),
      apiJson('/api/autonomous/status', { headers: adminHeaders() }),
      apiJson('/api/metrics', { headers: adminHeaders() }),
      apiJson('/api/robot/arbiter')
    ]);
    const caps = (capRes.ok && capRes.data.capabilities) || {};
    const autoData = autoRes.ok ? autoRes.data : null;
    if (autoRes.ok && !adminVerified) {
      adminVerified = true;
      syncAdminAuthUi();
    }
    const metrics = metRes.ok ? metRes.data : {};
    const arb = (arbRes.ok && (arbRes.data.status || arbRes.data)) || {};

    const capNameMap = {
      microphone: 'Micro thu âm',
      camera: 'Camera quan sát',
      cloud_llm: 'Mô hình AI trực tuyến',
      local_llm: 'Mô hình AI cục bộ',
      stt_server: 'Nhận dạng giọng nói máy chủ',
      ros2_bridge: 'Kết nối mô phỏng 3D',
      mqtt_broker: 'Kết nối máy chủ trung tâm',
      offline_kb: 'Kho tri thức nội bộ',
      offline_audio: 'Bộ âm thanh dự phòng'
    };
    let capRows = '';
    Object.keys(caps).forEach(function (k) {
      const c = caps[k] || {};
      const isReady = Boolean(c.ready);
      const cls = isReady ? 'lumi-tag-safe' : 'lumi-tag-warn';
      capRows +=
        '<tr>' +
          '<td class="lumi-col-nowrap">' + escHtml(capNameMap[k] || k) + '</td>' +
          '<td class="lumi-col-nowrap"><span class="lumi-tag ' + cls + '">' + (isReady ? 'Hoạt động' : 'Chưa kết nối') + '</span></td>' +
          '<td class="lumi-col-desc">' + escHtml(c.detail || '') + '</td>' +
        '</tr>';
    });

    const bat = (autoData && (autoData.battery || autoData.battery_policy)) || {};
    const budget = (autoData && (autoData.cloud_budget || autoData.daily_budget)) || {};
    const postReport = (autoData && (autoData.post || autoData.post_report)) || null;
    const postSteps = (postReport && Array.isArray(postReport.steps)) ? postReport.steps : [];

    let postRows = '';
    postSteps.forEach(function (s) {
      const cls = s.ok ? 'lumi-tag-safe' : 'lumi-tag-danger';
      postRows +=
        '<tr>' +
          '<td class="lumi-mono lumi-col-nowrap"><strong>' + escHtml(s.step) + '</strong></td>' +
          '<td class="lumi-col-nowrap">' + escHtml(s.name) + '</td>' +
          '<td class="lumi-col-nowrap"><span class="lumi-tag ' + cls + '">' + (s.ok ? 'Đạt' : 'Chưa đạt') + '</span></td>' +
          '<td class="lumi-col-desc">' + escHtml(s.detail || '') + '</td>' +
        '</tr>';
    });

    const callsUsed = budget.cloud_llm_calls ?? (autoData ? autoData.cloud_budget_used : null);
    const callsLimit = budget.daily_limit ?? (autoData ? autoData.cloud_budget_limit : null);
    const callsDisplay = (callsUsed !== undefined && callsUsed !== null)
      ? (callsUsed + (callsLimit ? (' / ' + callsLimit) : ''))
      : '--';
    const powerDisplay = (bat.pct !== undefined && bat.pct !== null)
      ? (escHtml(bat.pct) + '%')
      : (bat.mode === 'AC_POWER' || autoData ? 'Cắm điện' : '--');

    const authBannerHtml = autoRes.ok
      ? ''
      : ('<div class="lumi-notice" style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;">' +
          '<span>Nhập mã xác thực quản trị ở góc trên để xem báo cáo kiểm tra khởi động 10 bước, độ trễ chi tiết và thực hiện sao lưu.</span>' +
          '<button type="button" id="diagFocusTokenBtn" class="lumi-btn lumi-btn-sm">Nhập mã ngay</button>' +
        '</div>');

    dom.adminModalContent.innerHTML =
      '<div class="lumi-panel-head">' +
        '<h3>Chẩn đoán và an toàn hệ thống</h3>' +
        '<div style="display:flex;gap:8px;flex-wrap:wrap;">' +
          '<button type="button" id="diagBackupBtn" class="lumi-btn lumi-btn-sm">Sao lưu dữ liệu</button>' +
          '<button type="button" id="diagEstopBtn" class="lumi-btn lumi-btn-sm lumi-btn-danger">Dừng khẩn cấp</button>' +
          '<button type="button" id="diagUnlockBtn" class="lumi-btn lumi-btn-sm">Mở khóa an toàn</button>' +
        '</div>' +
      '</div>' +
      authBannerHtml +
      '<div class="lumi-kpi-row">' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Độ trễ trung bình</div><div class="lumi-kpi-value">' + (metRes.ok ? (escHtml(metrics.latency_p50_ms || 0) + ' ms') : '--') + '</div></div>' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Độ trễ cao nhất</div><div class="lumi-kpi-value">' + (metRes.ok ? (escHtml(metrics.latency_p95_ms || 0) + ' ms') : '--') + '</div></div>' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Lượt hỏi AI hôm nay</div><div class="lumi-kpi-value">' + escHtml(callsDisplay) + '</div></div>' +
        '<div class="lumi-kpi-box"><div class="lumi-kpi-label">Nguồn điện</div><div class="lumi-kpi-value">' + powerDisplay + '</div></div>' +
      '</div>' +
      '<div class="lumi-card">' +
        '<div class="lumi-modal-section-head">' +
          '<span class="lumi-kpi-label">Thông số an toàn di chuyển (Arbiter)</span>' +
          '<button type="button" id="saveArbiterBtn" class="lumi-btn lumi-btn-sm">Lưu thông số an toàn</button>' +
        '</div>' +
        '<div class="lumi-grid-2">' +
          '<div class="lumi-field"><label for="arbSafeDist">Khoảng cách an toàn (0.30 - 1.50 m)</label><input type="number" id="arbSafeDist" step="0.05" min="0.30" max="1.50" value="' + escHtml(arb.safe_distance ?? 0.85) + '"></div>' +
          '<div class="lumi-field"><label for="arbStopDist">Khoảng cách phanh dừng (0.15 - 0.80 m)</label><input type="number" id="arbStopDist" step="0.05" min="0.15" max="0.80" value="' + escHtml(arb.stop_distance ?? 0.45) + '"></div>' +
          '<div class="lumi-field"><label for="arbLinVel">Vận tốc đi thẳng tối đa (0.05 - 0.50 m/s)</label><input type="number" id="arbLinVel" step="0.02" min="0.05" max="0.50" value="' + escHtml(arb.linear_speed ?? 0.22) + '"></div>' +
          '<div class="lumi-field"><label for="arbAngVel">Vận tốc xoay tối đa (0.10 - 1.50 rad/s)</label><input type="number" id="arbAngVel" step="0.05" min="0.10" max="1.50" value="' + escHtml(arb.angular_speed ?? 0.65) + '"></div>' +
        '</div>' +
      '</div>' +
      '<div class="lumi-kpi-label">Kiểm tra khởi động hệ thống (10 bước POST)</div>' +
      '<div class="lumi-table-card"><div class="lumi-table-wrap"><table class="lumi-table">' +
        '<thead><tr><th>Bước</th><th>Hạng mục kiểm tra</th><th>Kết quả</th><th>Chi tiết</th></tr></thead>' +
        '<tbody>' + (postRows || '<tr><td colspan="4" style="color:var(--text-muted);">Chưa xác thực quản trị — nhập mã ở góc trên để xem báo cáo kiểm tra khởi động.</td></tr>') + '</tbody>' +
      '</table></div></div>' +
      '<div class="lumi-kpi-label">Trạng thái các thành phần hệ thống (9 năng lực)</div>' +
      '<div class="lumi-table-card"><div class="lumi-table-wrap"><table class="lumi-table">' +
        '<thead><tr><th>Thành phần</th><th>Trạng thái</th><th>Mô tả</th></tr></thead>' +
        '<tbody>' + (capRows || '<tr><td colspan="3">Không có dữ liệu trạng thái.</td></tr>') + '</tbody>' +
      '</table></div></div>';

    const focusTokBtn = document.getElementById('diagFocusTokenBtn');
    if (focusTokBtn) {
      focusTokBtn.addEventListener('click', function () {
        if (dom.adminTokenControls) dom.adminTokenControls.hidden = false;
        if (dom.adminTokenInput && !dom.adminTokenInput.hidden) dom.adminTokenInput.focus();
      });
    }

    document.getElementById('saveArbiterBtn').addEventListener('click', async function () {
      const payload = {
        safe_distance: Number(document.getElementById('arbSafeDist').value),
        stop_distance: Number(document.getElementById('arbStopDist').value),
        linear_speed: Number(document.getElementById('arbLinVel').value),
        angular_speed: Number(document.getElementById('arbAngVel').value)
      };
      const r = await apiJson('/api/robot/arbiter', {
        method: 'POST',
        headers: adminHeaders(),
        body: JSON.stringify(payload)
      });
      if (r.ok) {
        const st = (r.data && r.data.status) || {};
        if (st.safe_distance !== undefined) document.getElementById('arbSafeDist').value = st.safe_distance;
        if (st.stop_distance !== undefined) document.getElementById('arbStopDist').value = st.stop_distance;
        if (st.linear_speed !== undefined) document.getElementById('arbLinVel').value = st.linear_speed;
        if (st.angular_speed !== undefined) document.getElementById('arbAngVel').value = st.angular_speed;
        showToast('Đã cập nhật 4 tham số an toàn Arbiter thành công.');
      } else {
        showToast('Không thể lưu: ' + extractApiError(r.data, 'Cần nhập mã xác thực quản trị để lưu thông số an toàn.'));
      }
    });
    document.getElementById('diagBackupBtn').addEventListener('click', async function () {
      const btn = document.getElementById('diagBackupBtn');
      btn.disabled = true;
      const r = await apiJson('/api/admin/backup', { method: 'POST', headers: adminHeaders(), body: '{}' });
      btn.disabled = false;
      if (r.ok) {
        showToast('Đã tạo bản sao lưu dữ liệu tại ' + (r.data.path || 'data/backups/'));
      } else {
        showToast('Sao lưu thất bại: ' + extractApiError(r.data, 'Cần nhập mã xác thực quản trị để sao lưu dữ liệu.'));
      }
    });
    document.getElementById('diagEstopBtn').addEventListener('click', triggerEstop);
    document.getElementById('diagUnlockBtn').addEventListener('click', unlockEstop);
  }

  /* ==========================================================================
     EVENT WIRING & BOOTSTRAP
     ========================================================================== */
  function closePopovers() {
    if (dom.langMenuPopover) dom.langMenuPopover.hidden = true;
    if (dom.langMenuBtn) dom.langMenuBtn.setAttribute('aria-expanded', 'false');
    if (dom.sceneQuickPopover) dom.sceneQuickPopover.hidden = true;
    if (dom.sceneQuickBtn) dom.sceneQuickBtn.setAttribute('aria-expanded', 'false');
    if (dom.modeMenuPopover) dom.modeMenuPopover.hidden = true;
    if (dom.kioskModeBtn) dom.kioskModeBtn.setAttribute('aria-expanded', 'false');
    if (dom.composerModeBtn) dom.composerModeBtn.setAttribute('aria-expanded', 'false');
    if (dom.composerPlusPopover) dom.composerPlusPopover.hidden = true;
    if (dom.composerPlusBtn) dom.composerPlusBtn.setAttribute('aria-expanded', 'false');
  }

  function openPopoverAnchored(triggerEl, popEl, alignRight, preferUp) {
    if (!triggerEl || !popEl) return;
    const wasOpen = !popEl.hidden;
    closePopovers();
    if (wasOpen) return;
    const rect = triggerEl.getBoundingClientRect();
    popEl.hidden = false;
    const popH = popEl.offsetHeight || 220;
    const openUp = Boolean(preferUp) || (rect.bottom + popH + 14 > window.innerHeight && rect.top > popH + 14);
    if (openUp) {
      popEl.style.top = Math.max(12, Math.round(rect.top - popH - 8)) + 'px';
    } else {
      popEl.style.top = Math.round(rect.bottom + 6) + 'px';
    }
    if (alignRight) {
      popEl.style.left = 'auto';
      popEl.style.right = Math.max(12, Math.round(window.innerWidth - rect.right)) + 'px';
    } else {
      popEl.style.right = 'auto';
      popEl.style.left = Math.max(12, Math.min(window.innerWidth - 260, Math.round(rect.left))) + 'px';
    }
    triggerEl.setAttribute('aria-expanded', 'true');
  }

  function wireEvents() {
    document.documentElement.setAttribute('data-kiosk', IS_KIOSK ? 'true' : 'false');
    if (IS_KIOSK) {
      document.body.classList.add('kiosk-mode');
      if (dom.kioskModeBtn) dom.kioskModeBtn.hidden = false;
    }

    function changeLanguage(lg) {
      localStorage.setItem('lumi_lang', lg);
      store.setState({ activeLang: lg }, 'lang');
      fsm.setLanguage(lg);
      renderI18n();
      closePopovers();
    }

    if (dom.sceneQuickBtn && dom.sceneQuickPopover) {
      dom.sceneQuickBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        if (sceneManager) sceneManager.renderQuickPopover();
        openPopoverAnchored(dom.sceneQuickBtn, dom.sceneQuickPopover, true, false);
      });
    }

    // CompactLanguageMenu (5 bilingual dropdown rows)
    if (dom.langMenuBtn && dom.langMenuPopover) {
      dom.langMenuBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        openPopoverAnchored(dom.langMenuBtn, dom.langMenuPopover, true, false);
      });
      dom.langOptBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
          changeLanguage(btn.getAttribute('data-lang-opt'));
        });
      });
    }

    // Claude Composer "+" Attach & Tools Popover
    if (dom.composerPlusBtn && dom.composerPlusPopover) {
      dom.composerPlusBtn.addEventListener('click', function (e) {
        e.stopPropagation();
        openPopoverAnchored(dom.composerPlusBtn, dom.composerPlusPopover, false, true);
      });
    }

    // Mode Popover (Used by Claude Composer Mode Picker & Kiosk Topbar)
    if (dom.modeMenuPopover) {
      if (dom.kioskModeBtn) {
        dom.kioskModeBtn.addEventListener('click', function (e) {
          e.stopPropagation();
          openPopoverAnchored(dom.kioskModeBtn, dom.modeMenuPopover, false, false);
        });
      }
      if (dom.composerModeBtn) {
        dom.composerModeBtn.addEventListener('click', function (e) {
          e.stopPropagation();
          openPopoverAnchored(dom.composerModeBtn, dom.modeMenuPopover, false, true);
        });
      }
      dom.modeOptBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
          switchActiveMode(btn.getAttribute('data-mode-opt'));
          closePopovers();
        });
      });
    }

    document.addEventListener('click', function (e) {
      if (dom.langMenuPopover && !dom.langMenuPopover.hidden &&
          !dom.langMenuPopover.contains(e.target) && !dom.langMenuBtn.contains(e.target)) {
        closePopovers();
      }
      if (dom.sceneQuickPopover && !dom.sceneQuickPopover.hidden &&
          !dom.sceneQuickPopover.contains(e.target) &&
          (!dom.sceneQuickBtn || !dom.sceneQuickBtn.contains(e.target))) {
        closePopovers();
      }
      if (dom.modeMenuPopover && !dom.modeMenuPopover.hidden &&
          !dom.modeMenuPopover.contains(e.target) &&
          (!dom.kioskModeBtn || !dom.kioskModeBtn.contains(e.target)) &&
          (!dom.composerModeBtn || !dom.composerModeBtn.contains(e.target))) {
        closePopovers();
      }
      if (dom.composerPlusPopover && !dom.composerPlusPopover.hidden &&
          !dom.composerPlusPopover.contains(e.target) &&
          (!dom.composerPlusBtn || !dom.composerPlusBtn.contains(e.target))) {
        closePopovers();
      }
    });

    // Hidden Technician Gesture: 5 taps within 3 seconds on Lumi brand
    function bindTechGesture(el) {
      if (!el) return;
      el.addEventListener('click', function () {
        tapCount += 1;
        if (tapResetTimer) clearTimeout(tapResetTimer);
        tapResetTimer = setTimeout(function () { tapCount = 0; }, 3000);
        if (tapCount >= 5) {
          tapCount = 0;
          openConfigModal('diagnostics');
        }
      });
    }
    bindTechGesture(dom.brandTarget);
    bindTechGesture(dom.sidebarBrandTarget);

    dom.modeButtons.forEach(function (btn, idx) {
      btn.addEventListener('click', function () {
        switchActiveMode(btn.getAttribute('data-mode'));
      });
      btn.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          const delta = e.key === 'ArrowRight' ? 1 : -1;
          const next = dom.modeButtons[(idx + delta + dom.modeButtons.length) % dom.modeButtons.length];
          if (next) {
            next.focus();
            switchActiveMode(next.getAttribute('data-mode'));
          }
        }
      });
    });

    function toggleDirectoryDrawer() {
      if (store.getState().activeDrawer === 'directory') {
        closeDrawer();
      } else {
        openDrawer('directory');
      }
    }
    if (dom.sidebarDirectoryBtn) dom.sidebarDirectoryBtn.addEventListener('click', toggleDirectoryDrawer);

    function openGazeboStudioView() {
      closeDrawer();
      setActiveWorkspaceView('robotics');
    }
    if (dom.sidebarOpen3dBtn) {
      dom.sidebarOpen3dBtn.addEventListener('click', openGazeboStudioView);
    }
    if (dom.headerSim3dBtn) dom.headerSim3dBtn.addEventListener('click', openGazeboStudioView);

    if (dom.headerApiKeyBtn) dom.headerApiKeyBtn.addEventListener('click', function () { openConfigModal('providers'); });
    if (dom.composerApiKeyBtn) dom.composerApiKeyBtn.addEventListener('click', function () { openConfigModal('providers'); });

    if (dom.toggleSidebarBtn && dom.workspace) {
      const savedCollapsed = localStorage.getItem('lumi_sidebar_collapsed') === 'true';
      dom.workspace.setAttribute('data-sidebar-collapsed', savedCollapsed ? 'true' : 'false');
      dom.toggleSidebarBtn.setAttribute('aria-expanded', savedCollapsed ? 'false' : 'true');
      dom.toggleSidebarBtn.addEventListener('click', function () {
        const cur = dom.workspace.getAttribute('data-sidebar-collapsed') === 'true';
        const next = !cur;
        dom.workspace.setAttribute('data-sidebar-collapsed', next ? 'true' : 'false');
        dom.toggleSidebarBtn.setAttribute('aria-expanded', next ? 'false' : 'true');
        localStorage.setItem('lumi_sidebar_collapsed', next ? 'true' : 'false');
      });
    }
    if (dom.sidebarNewChatBtn) {
      dom.sidebarNewChatBtn.addEventListener('click', function () { resetSession(false); });
    }
    if (dom.musicGuardToggleBtn) {
      dom.musicGuardToggleBtn.addEventListener('click', function () {
        acousticPrefs.musicGuard = !acousticPrefs.musicGuard;
        localStorage.setItem('lumi_music_guard', acousticPrefs.musicGuard ? '1' : '0');
        fsm.applyTuning({ music_guard_enabled: acousticPrefs.musicGuard });
        syncAcousticButtons();
        showToast(
          acousticPrefs.musicGuard
            ? 'Đã BẬT lọc nhạc Laptop: Lumi sẽ bỏ qua lời bài hát và chỉ nghe giọng nói ngoài hoặc từ khóa "Lumi".'
            : 'Đã TẮT lọc nhạc Laptop: Lumi sẽ lắng nghe mọi nguồn âm thanh tự do.'
        );
      });
    }
    if (dom.sysAudioRefBtn) {
      dom.sysAudioRefBtn.addEventListener('click', toggleSystemAudioReference);
    }
    document.querySelectorAll('.sidebar-quick-cmd').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const cmd = btn.getAttribute('data-cmd');
        if (cmd) submitManualText(cmd);
      });
    });
    if (dom.sidebarThemeBtn) {
      dom.sidebarThemeBtn.addEventListener('click', function () {
        const cur = store.getState().theme === 'dark' ? 'light' : 'dark';
        applyThemeAndContrast(cur, 'standard');
      });
    }
    if (dom.sidebarSystemBtn) {
      dom.sidebarSystemBtn.addEventListener('click', function () { openConfigModal('tuning'); });
    }
    if (dom.sidebarProfileBtn) {
      dom.sidebarProfileBtn.addEventListener('click', function () { openConfigModal('diagnostics'); });
    }
    if (dom.drawerBackdrop) dom.drawerBackdrop.addEventListener('click', closeDrawer);
    if (dom.closeDrawerBtn) dom.closeDrawerBtn.addEventListener('click', closeDrawer);
    if (dom.closeAdminModalBtn) dom.closeAdminModalBtn.addEventListener('click', closeConfigModal);
    if (dom.adminModalBackdrop) {
      dom.adminModalBackdrop.addEventListener('click', function (e) {
        if (e.target === dom.adminModalBackdrop) closeConfigModal();
      });
    }
    if (dom.estopBtn) dom.estopBtn.addEventListener('click', triggerEstop);
    if (dom.bannerUnlockBtn) dom.bannerUnlockBtn.addEventListener('click', unlockEstop);
    if (dom.newSessionBtn) dom.newSessionBtn.addEventListener('click', function () { resetSession(false); });

    if (dom.toggleAdminTokenBtn && dom.adminTokenInput) {
      dom.toggleAdminTokenBtn.addEventListener('click', function () {
        const show = dom.adminTokenInput.type === 'password';
        dom.adminTokenInput.type = show ? 'text' : 'password';
        dom.toggleAdminTokenBtn.textContent = show ? 'Ẩn' : 'Hiện';
      });
    }
    if (dom.logoutAdminTokenBtn) {
      dom.logoutAdminTokenBtn.addEventListener('click', logoutAdminToken);
    }
    if (dom.verifyTokenBtn) {
      dom.verifyTokenBtn.addEventListener('click', function () {
        const rem = localStorage.getItem('lumi_admin_remember') !== '0';
        verifyAdminTokenNow(false, undefined, rem);
      });
    }
    if (dom.adminTokenInput) {
      dom.adminTokenInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') {
          e.preventDefault();
          const rem = localStorage.getItem('lumi_admin_remember') !== '0';
          verifyAdminTokenNow(false, undefined, rem);
        }
      });
    }

    dom.adminRailItems.forEach(function (btn) {
      btn.addEventListener('click', function () {
        renderAdminTab(btn.getAttribute('data-admin-tab'));
      });
    });

    // Media attach & Camera
    if (dom.attachBtn && dom.imageFileInput) {
      dom.attachBtn.addEventListener('click', function () {
        closePopovers();
        dom.imageFileInput.click();
      });
      dom.imageFileInput.addEventListener('change', function () {
        const file = dom.imageFileInput.files && dom.imageFileInput.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = function () {
          const dataUrl = String(reader.result || '');
          if (dataUrl.startsWith('data:image/')) {
            dom.attachedImageThumb.src = dataUrl;
            dom.attachedImageThumb.hidden = false;
            dom.cameraVideo.hidden = true;
            dom.captureFrameBtn.hidden = true;
            dom.mediaDockLabel.textContent = 'Ảnh đính kèm: ' + file.name;
            dom.mediaDockSub.textContent = 'Nhập câu hỏi để Lumi phân tích ảnh';
            dom.liveMediaDock.hidden = false;
            store.setState({ attachedImage: dataUrl }, 'media');
          }
        };
        reader.readAsDataURL(file);
        dom.imageFileInput.value = '';
      });
    }
    if (dom.cameraToggleBtn) {
      dom.cameraToggleBtn.addEventListener('click', function () {
        closePopovers();
        toggleCameraStream();
      });
    }
    if (dom.captureFrameBtn) dom.captureFrameBtn.addEventListener('click', captureCameraFrame);
    if (dom.clearMediaBtn) dom.clearMediaBtn.addEventListener('click', clearAttachedMedia);

    // Composer Multi-Line Auto-Grow Textarea + Enter to Submit (Shift+Enter for newline)
    if (dom.chatInput) {
      const resizeInput = function () {
        dom.chatInput.style.height = 'auto';
        dom.chatInput.style.height = Math.min(140, dom.chatInput.scrollHeight) + 'px';
      };
      dom.chatInput.addEventListener('input', function () {
        notifyParentActivity();
        resizeInput();
        store.setState({ hasUserTyped: dom.chatInput.value.trim().length > 0 }, 'input');
      });
      dom.chatInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          if (dom.chatInput.value.trim()) {
            submitManualText(dom.chatInput.value);
            dom.chatInput.style.height = 'auto';
          }
        }
      });
    }

    if (dom.composerForm) {
      dom.composerForm.addEventListener('submit', function (e) {
        e.preventDefault();
        const cta = store.getPrimaryCtaAction();
        if (cta.action === 'send') {
          submitManualText(dom.chatInput.value);
        } else if (cta.action === 'interrupt') {
          fsm.interruptSpeaking();
        } else if (cta.action === 'pause') {
          fsm.pauseListening();
        } else if (cta.action === 'resume') {
          fsm.resumeListening();
        }
      });
    }

    // Smart Auto-Scroll
    if (dom.dialogueStage) {
      dom.dialogueStage.addEventListener('scroll', function () {
        store.updateScrollPosition(
          dom.dialogueStage.scrollHeight,
          dom.dialogueStage.scrollTop,
          dom.dialogueStage.clientHeight
        );
      });
    }
    if (dom.newReplyPill) {
      dom.newReplyPill.addEventListener('click', function () {
        if (dom.dialogueStage) dom.dialogueStage.scrollTop = dom.dialogueStage.scrollHeight;
        store.setState({ userScrolledUp: false, hasUnreadReply: false }, 'scroll');
      });
    }

    // Keyboard shortcuts & Modal Focus Trap (UI-09): Escape closes popover/modal/drawer or interrupts speaking
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Tab' && dom.adminModalBackdrop && !dom.adminModalBackdrop.hidden) {
        const focusables = Array.from(dom.adminModalBackdrop.querySelectorAll(
          'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
        )).filter(function (el) { return !el.hidden && el.offsetParent !== null; });
        if (focusables.length) {
          const first = focusables[0];
          const last = focusables[focusables.length - 1];
          if (e.shiftKey && document.activeElement === first) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && document.activeElement === last) {
            e.preventDefault();
            first.focus();
          }
        }
        return;
      }
      if (e.key === 'Escape') {
        if ((dom.langMenuPopover && !dom.langMenuPopover.hidden) ||
            (dom.sceneQuickPopover && !dom.sceneQuickPopover.hidden) ||
            (dom.modeMenuPopover && !dom.modeMenuPopover.hidden) ||
            (dom.composerPlusPopover && !dom.composerPlusPopover.hidden)) {
          closePopovers();
        } else if (dom.adminModalBackdrop && !dom.adminModalBackdrop.hidden) {
          closeConfigModal();
        } else if (dom.drawer && !dom.drawer.hidden) {
          closeDrawer();
        } else if (fsm.state === 'SPEAKING') {
          fsm.interruptSpeaking();
        }
      } else if (e.key === '/' && document.activeElement !== dom.chatInput) {
        const tag = (document.activeElement && document.activeElement.tagName) || '';
        const paletteBackdrop = document.getElementById('cmdPaletteBackdrop');
        const paletteOpen = Boolean(paletteBackdrop && !paletteBackdrop.hidden);
        if (!paletteOpen && tag !== 'INPUT' && tag !== 'TEXTAREA' && tag !== 'SELECT') {
          e.preventDefault();
          if (dom.chatInput) dom.chatInput.focus();
        }
      }
    });

    // Kiosk Parent Messages (Privacy Reset, Live Countdown & Sunlight Contrast)
    window.addEventListener('message', function (ev) {
      if (ev.origin !== window.location.origin) return;
      const msg = ev.data || {};
      if (msg.type === 'LUMI_KIOSK_PRIVACY_RESET') {
        resetSession(true);
      } else if (msg.type === 'LUMI_KIOSK_COUNTDOWN') {
        kioskRemainingSec = Number(msg.remainingSec);
        renderTopAndComposer(store.getState());
      } else if (msg.type === 'LUMI_SET_CONTRAST') {
        applyThemeAndContrast(msg.theme || store.getState().theme, msg.contrast || 'standard');
      } else if (msg.type === 'LUMI_KIOSK_SET_LANG' && msg.lang) {
        const nextLang = String(msg.lang).slice(0, 2).toLowerCase();
        store.setState({ activeLang: nextLang }, 'lang');
        localStorage.setItem('lumi_lang', nextLang);
        fsm.setLanguage(nextLang);
        renderI18n();
      }
    });
  }

  /* ==========================================================================
     EXECUTIVE OPERATIONS DASHBOARD CONTROLLER (PURE TEXT BLACK-GREY EDITION)
     ========================================================================== */
  let activeWorkspaceView = IS_KIOSK ? 'dialogue' : 'overview';
  let overviewClockTimer = null;
  let overviewStatsTimer = null;
  const overviewActivityLog = [];

  function formatNowTimeSec() {
    const d = new Date();
    const pad = function (n) { return String(n).padStart(2, '0'); };
    return pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
  }

  function formatNowDateTime() {
    const d = new Date();
    const pad = function (n) { return String(n).padStart(2, '0'); };
    return pad(d.getDate()) + '/' + pad(d.getMonth() + 1) + '/' + d.getFullYear() + ' ' +
      pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
  }

  function pushOverviewActivity(category, content, stateKey) {
    overviewActivityLog.unshift({
      time: formatNowTimeSec(),
      category: category || 'Hệ thống',
      content: String(content || ''),
      state: stateKey || 'safe'
    });
    if (overviewActivityLog.length > 12) overviewActivityLog.length = 12;
    renderOverviewTasksAndLogs();
  }

  function syncViewSeoMeta(viewName) {
    if (IS_KIOSK) return;
    const seoMap = {
      overview: {
        title: 'Robot LUMI OS v10.0 - Bảng Điều Khiển Robot AI & Mô Phỏng Gazebo Fortress 3D',
        desc: 'Bảng điều khiển Robot LUMI OS v10.0 tích hợp hội thoại AI 5 ngôn ngữ, mô phỏng 3D Gazebo Fortress (ROS 2 Humble), cảm biến LiDAR 360 độ và điều hướng tự chủ.',
        canonical: 'https://lumi-robot.vn/dialogue_1on1.html'
      },
      sensors: {
        title: 'Trung tâm Cảm biến & Dữ liệu Thời gian thực - Robot LUMI OS v10.0',
        desc: 'Giám sát trực tiếp cảm biến LiDAR 360 độ 5 vùng, phổ tần âm thanh Micro FFT 16 dải, thị giác Camera, CPU/RAM/Ổ đĩa và kho dữ liệu SQLite WAL của Robot LUMI.',
        canonical: 'https://lumi-robot.vn/dialogue_1on1.html?view=sensors'
      },
      robotics: {
        title: 'Trung tâm Điều khiển Gazebo Fortress 3D - Robot LUMI OS v10.0',
        desc: 'Điều khiển trực tiếp Robot LUMI trong mô phỏng vật lý 3D thuần Gazebo Fortress (ROS 2 Humble), bản đồ 2D, lái WASD, 18 biểu cảm và 8 chế độ tự chủ.',
        canonical: 'https://lumi-robot.vn/dialogue_1on1.html?view=robotics'
      },
      dialogue: {
        title: 'Hội thoại AI 5 Ngôn ngữ Trực tiếp - Robot LUMI OS v10.0',
        desc: 'Trò chuyện bằng giọng nói và văn bản 5 ngôn ngữ (Việt, Anh, Trung, Hàn, Nhật), luyện phát âm IPA, nhập vai và phiên dịch song ngữ trên Robot LUMI.',
        canonical: 'https://lumi-robot.vn/dialogue_1on1.html?view=dialogue'
      },
      activity: {
        title: 'Trung tâm Nhật ký Hoạt động & Phiên Hội thoại - Robot LUMI OS v10.0',
        desc: 'Theo dõi luồng sự kiện thời gian thực SSE, độ trễ phản hồi AI (P50/P95) và quản lý các phiên hội thoại đã lưu của Robot LUMI OS v10.0.',
        canonical: 'https://lumi-robot.vn/dialogue_1on1.html?view=activity'
      },
      directory: {
        title: 'Danh bạ Khuôn viên HPC & Điểm mốc Dẫn đường 3D - Robot LUMI OS v10.0',
        desc: 'Tra cứu thông tin 13 phòng ban Trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC) và ra lệnh dẫn đường tự chủ tới Robot LUMI trên Gazebo Fortress 3D.',
        canonical: 'https://lumi-robot.vn/dialogue_1on1.html?view=directory'
      },
      scenes: {
        title: 'Studio 10 Phong cảnh Sáng & Tối - Robot LUMI OS v10.0',
        desc: 'Tùy biến 10 phong cảnh Sáng và Tối nghệ thuật (Trung thu ban đêm, Đêm Hội An, Cực quang, Bình minh Hồ Tây, Xuân Hoa Đào...) với lịch tự động theo giờ chuẩn WCAG 2.2 AAA.',
        canonical: 'https://lumi-robot.vn/dialogue_1on1.html?view=scenes'
      }
    };
    const meta = seoMap[viewName] || seoMap.overview;
    try {
      document.title = meta.title;
      const descEl = document.querySelector('meta[name="description"]');
      if (descEl) descEl.setAttribute('content', meta.desc);
      const ogTitle = document.querySelector('meta[property="og:title"]');
      if (ogTitle) ogTitle.setAttribute('content', meta.title);
      const ogDesc = document.querySelector('meta[property="og:description"]');
      if (ogDesc) ogDesc.setAttribute('content', meta.desc);
      const canEl = document.querySelector('link[rel="canonical"]');
      if (canEl) canEl.setAttribute('href', meta.canonical);
    } catch (_e) {}
  }

  function setActiveWorkspaceView(viewName) {
    const stageIds = {
      overview: 'overviewStage',
      robotics: 'roboticsStage',
      sensors: 'sensorsStage',
      activity: 'activityStage',
      directory: 'directoryStage',
      scenes: 'scenesStage'
    };
    if (IS_KIOSK) {
      activeWorkspaceView = 'dialogue';
      Object.values(stageIds).forEach(function (id) {
        const el = document.getElementById(id);
        if (el) el.hidden = true;
      });
      if (dom.dialogueStage) dom.dialogueStage.hidden = false;
      document.documentElement.setAttribute('data-view', 'dialogue');
      return;
    }
    const allowed = ['overview', 'dialogue', 'robotics', 'sensors', 'activity', 'directory', 'scenes'];
    const target = allowed.indexOf(viewName) !== -1 ? viewName : 'overview';
    activeWorkspaceView = target;
    document.documentElement.setAttribute('data-view', target);
    syncViewSeoMeta(target);

    Object.keys(stageIds).forEach(function (key) {
      const el = document.getElementById(stageIds[key]);
      if (el) el.hidden = (target !== key);
    });
    if (dom.dialogueStage) dom.dialogueStage.hidden = target !== 'dialogue';

    const navMap = {
      overview: 'navOverviewBtn',
      dialogue: 'navDialogueBtn',
      robotics: 'sidebarOpen3dBtn',
      sensors: 'navSensorsBtn',
      activity: 'navActivityBtn',
      directory: 'navDirectoryBtn',
      scenes: 'navScenesBtn'
    };
    Object.keys(navMap).forEach(function (key) {
      const btn = document.getElementById(navMap[key]);
      if (btn) btn.classList.toggle('is-active', target === key);
    });

    if (dom.activeThreadBar) {
      const hasTurns = (store.getState().turns || []).length > 0;
      dom.activeThreadBar.hidden = (target !== 'dialogue') || !hasTurns;
    }
    if (sensorsHub && typeof sensorsHub.onViewChanged === 'function') {
      sensorsHub.onViewChanged(target);
    }
    if (target === 'scenes' && sceneManager && typeof sceneManager.renderStudio === 'function') {
      sceneManager.renderStudio();
    }
    if (target === 'overview') {
      renderOverviewTasksAndLogs();
      refreshOverviewTelemetry();
    } else if (target === 'robotics') {
      if (roboticsStudio && typeof roboticsStudio.refreshSim3dNow === 'function') {
        roboticsStudio.refreshSim3dNow();
      }
    } else if (target === 'dialogue' && dom.dialogueStage) {
      dom.dialogueStage.scrollTop = dom.dialogueStage.scrollHeight;
    }
  }

  function updateOverviewClock() {
    const el = document.getElementById('ovClockVal');
    if (el) el.textContent = formatNowDateTime();
  }

  function renderOverviewTasksAndLogs() {
    if (IS_KIOSK) return;
    const tasksBody = document.getElementById('ovTasksBody');
    const actBody = document.getElementById('ovActivityBody');
    const state = store.getState();
    const turns = state.turns || [];
    const saved = loadSessionHistory();

    if (tasksBody) {
      const rows = [];
      const anyAiReady = Boolean(
        (lastCapabilitiesSnapshot.cloud_llm && lastCapabilitiesSnapshot.cloud_llm.ready) ||
        (lastCapabilitiesSnapshot.local_llm && lastCapabilitiesSnapshot.local_llm.ready)
      );
      if (turns.length > 0) {
        const lastUser = turns.slice().reverse().find(function (t) { return t.role === 'user'; });
        const titleTxt = lastUser ? String(lastUser.text || '').slice(0, 56) : 'Phiên hội thoại đang mở';
        rows.push({
          title: titleTxt,
          kind: 'Hội thoại AI',
          time: (lastUser && lastUser.timestamp) || formatNowTimeSec().slice(0, 5),
          statusLabel: isThinking ? 'Đang xử lý' : 'Đang chạy',
          statusCls: isThinking ? 'is-warn' : 'is-safe',
          pct: isThinking ? 65 : 100,
          action: 'dialogue'
        });
      }
      if (mp3State && mp3State.active && mp3State.lastQuery) {
        rows.push({
          title: 'Phát nhạc MP3: ' + mp3State.lastQuery,
          kind: 'Âm thanh',
          time: formatNowTimeSec().slice(0, 5),
          statusLabel: 'Đang phát',
          statusCls: 'is-safe',
          pct: 80,
          action: 'dialogue'
        });
      }
      saved.slice(0, 2).forEach(function (s) {
        if (rows.length >= 4) return;
        rows.push({
          title: String(s.title || 'Phiên hội thoại trước').slice(0, 56),
          kind: 'Lưu trữ',
          time: String(s.updatedAt || '--:--').slice(-5),
          statusLabel: 'Hoàn thành',
          statusCls: 'is-safe',
          pct: 100,
          action: 'history'
        });
      });
      if (rows.length < 3) {
        rows.push({
          title: anyAiReady
            ? ('Kết nối mô hình ' + formatActiveModelName(lastCapabilitiesSnapshot))
            : 'Vận hành lõi trí tuệ Lumi Tự chủ 5 ngôn ngữ',
          kind: 'Mô hình AI',
          time: formatNowTimeSec().slice(0, 5),
          statusLabel: anyAiReady ? 'Hoàn thành' : 'Đang chạy',
          statusCls: 'is-safe',
          pct: 100,
          action: 'providers'
        });
      }
      if (rows.length < 4) {
        rows.push({
          title: 'Giám sát cảm biến âm thanh và tự phục hồi hệ thống',
          kind: 'Tự vận hành',
          time: formatNowTimeSec().slice(0, 5),
          statusLabel: 'Đang chạy',
          statusCls: 'is-safe',
          pct: 100,
          action: 'tuning'
        });
      }

      tasksBody.innerHTML = rows.slice(0, 4).map(function (r, idx) {
        return (
          '<tr>' +
            '<td class="lumi-mono lumi-col-nowrap">' + (idx + 1) + '</td>' +
            '<td class="lumi-col-desc">' + escHtml(r.title) + '</td>' +
            '<td class="lumi-col-nowrap">' + escHtml(r.kind) + '</td>' +
            '<td class="lumi-mono lumi-col-nowrap">' + escHtml(r.time) + '</td>' +
            '<td class="lumi-col-nowrap"><span class="lumi-inline-status"><span class="lumi-status-dot ' + r.statusCls + '" aria-hidden="true"></span>' + escHtml(r.statusLabel) + '</span></td>' +
            '<td class="lumi-col-nowrap"><div class="lumi-prog-cell"><span class="lumi-mono">' + r.pct + '%</span><span class="lumi-prog-track"><span class="lumi-prog-fill ' + r.statusCls + '" style="width:' + r.pct + '%"></span></span></div></td>' +
            '<td class="lumi-col-nowrap"><button type="button" class="lumi-table-btn" data-ov-action="' + r.action + '">Chi tiết</button></td>' +
          '</tr>'
        );
      }).join('');

      tasksBody.querySelectorAll('[data-ov-action]').forEach(function (btn) {
        btn.addEventListener('click', function () {
          const act = btn.getAttribute('data-ov-action');
          if (act === 'dialogue') setActiveWorkspaceView('dialogue');
          else if (act === 'history') openDrawer('history');
          else if (act === 'providers') openConfigModal('providers');
          else if (act === 'tuning') openConfigModal('tuning');
        });
      });
    }

    if (actBody) {
      const list = overviewActivityLog.length ? overviewActivityLog : [{
        time: formatNowTimeSec(),
        category: 'Hệ thống',
        content: 'Robot LUMI đã sẵn sàng nhận nhiệm vụ và đối thoại AI',
        state: 'safe'
      }];
      actBody.innerHTML = list.slice(0, 5).map(function (ev) {
        const cls = ev.state === 'danger' ? 'is-danger' : (ev.state === 'warn' ? 'is-warn' : 'is-safe');
        const stTxt = ev.state === 'danger' ? 'Cảnh báo' : (ev.state === 'warn' ? 'Đang xử lý' : 'Thành công');
        return (
          '<tr>' +
            '<td class="lumi-mono lumi-col-nowrap">' + escHtml(ev.time) + '</td>' +
            '<td class="lumi-text-secondary lumi-col-nowrap">' + escHtml(ev.category) + '</td>' +
            '<td class="lumi-col-desc">' + escHtml(ev.content) + '</td>' +
            '<td class="lumi-col-nowrap"><span class="lumi-inline-status"><span class="lumi-status-dot ' + cls + '" aria-hidden="true"></span>' + stTxt + '</span></td>' +
          '</tr>'
        );
      }).join('');
    }
  }

  function applySystemStatsData(d) {
    if (IS_KIOSK || !d) return;
    const estop = Boolean(d.estop_triggered);
    const kpiRobotOnline = document.getElementById('kpiRobotOnline');
    const kpiRobotSub = document.getElementById('kpiRobotSub');
    const ovLiveStateText = document.getElementById('ovLiveStateText');
    const ovRobotStateLabel = document.getElementById('ovRobotStateLabel');
    const ovRobotTaskLabel = document.getElementById('ovRobotTaskLabel');
    const ovRobotUptimeLabel = document.getElementById('ovRobotUptimeLabel');
    const sidebarSysHealthText = document.getElementById('sidebarSysHealthText');

    if (kpiRobotOnline) kpiRobotOnline.textContent = estop ? '0 / 1' : '1 / 1';
    if (kpiRobotSub) {
      kpiRobotSub.textContent = estop ? 'Đang khóa an toàn khẩn cấp' : '100% sẵn sàng vận hành';
      kpiRobotSub.className = 'lumi-kpi-sub ' + (estop ? 'lumi-text-danger' : 'lumi-text-safe');
    }
    if (ovLiveStateText) ovLiveStateText.textContent = estop ? 'Đang tạm dừng khẩn' : 'Đang hoạt động';
    if (ovRobotStateLabel) ovRobotStateLabel.textContent = estop ? 'Khóa an toàn' : 'Đang hoạt động';
    if (sidebarSysHealthText) sidebarSysHealthText.textContent = estop ? 'Khóa khẩn' : 'Ổn định';

    const fsmMap = {
      BOOTING: 'Đang khởi tạo hệ thống',
      LISTENING_HOTWORD: 'Đang lắng nghe lệnh giọng nói',
      LISTENING: 'Đang lắng nghe trực tiếp',
      RECORDING_UTTERANCE: 'Đang ghi nhận câu hỏi người dùng',
      THINKING: 'Đang xử lý suy luận AI',
      SPEAKING: 'Đang phát phản hồi giọng nói',
      PAUSED_MANUAL: 'Đang sẵn sàng tiếp nhận yêu cầu',
      ESTOP_LOCKED: 'Đã khóa dừng khẩn cấp'
    };
    if (ovRobotTaskLabel) {
      ovRobotTaskLabel.textContent = fsmMap[fsm.state] || 'Sẵn sàng xử lý yêu cầu người dùng';
    }

    const uptimeTxt = d.uptime || (Math.floor(Number(d.uptime_s || 0) / 60) + ' phút');
    if (ovRobotUptimeLabel) ovRobotUptimeLabel.textContent = uptimeTxt;

    const kpiBudgetVal = document.getElementById('kpiBudgetVal');
    if (kpiBudgetVal && d.cloud_budget_limit) {
      kpiBudgetVal.textContent = (d.cloud_budget_used || 0) + ' / ' + d.cloud_budget_limit;
    }

    const cpuPct = typeof d.cpu_pct === 'number' ? Math.max(0, Math.min(100, d.cpu_pct)) : null;
    const ramPct = typeof d.ram_pct === 'number' ? Math.max(0, Math.min(100, d.ram_pct)) : null;
    const diskPct = typeof d.disk_pct === 'number' ? Math.max(0, Math.min(100, d.disk_pct)) : null;

    const sysCpuVal = document.getElementById('sysCpuVal');
    const sysCpuBar = document.getElementById('sysCpuBar');
    if (sysCpuVal && cpuPct !== null) sysCpuVal.textContent = cpuPct.toFixed(1) + '%';
    if (sysCpuBar && cpuPct !== null) sysCpuBar.style.width = Math.max(3, cpuPct) + '%';

    const sysRamVal = document.getElementById('sysRamVal');
    const sysRamBar = document.getElementById('sysRamBar');
    if (sysRamVal && ramPct !== null) {
      sysRamVal.textContent = ramPct.toFixed(1) + '%';
      if (d.ram_gb && d.ram_total_gb) {
        sysRamVal.title = d.ram_gb + ' / ' + d.ram_total_gb + ' GB';
      }
    }
    if (sysRamBar && ramPct !== null) sysRamBar.style.width = Math.max(4, ramPct) + '%';

    const sysDiskVal = document.getElementById('sysDiskVal');
    const sysDiskBar = document.getElementById('sysDiskBar');
    if (sysDiskVal && diskPct !== null) {
      sysDiskVal.textContent = d.disk_used_gb + ' / ' + d.disk_total_gb + ' GB';
    }
    if (sysDiskBar && diskPct !== null) sysDiskBar.style.width = Math.max(4, diskPct) + '%';

    const sysUptimeVal = document.getElementById('sysUptimeVal');
    if (sysUptimeVal) sysUptimeVal.textContent = uptimeTxt;

    if (roboticsStudio && Array.isArray(d.telemetry_history)) {
      roboticsStudio.renderOverviewSparklines(d.telemetry_history);
    }
  }

  async function refreshOverviewTelemetry() {
    if (IS_KIOSK) return;
    try {
      const res = await apiJson('/api/system_stats');
      if (!res.ok || !res.data) return;
      applySystemStatsData(res.data);
    } catch (_e) {}
  }

  let roboticsStudio = null;
  let sensorsHub = null;
  let sigAutoGalaxyEnabled = safeStorageGet(localStorage, 'lumi_sig_auto_galaxy', '0') === '1';

  function applySynesthesiaSync(syn) {
    if (!syn || typeof syn !== 'object') return;
    const sw = document.getElementById('sigLedSwatch');
    const lbl = document.getElementById('sigEmotionLabel');
    const meta = document.getElementById('sigEmotionMeta');
    const care = document.getElementById('sigProactiveCareBox');
    if (sw && syn.led_color) sw.style.backgroundColor = String(syn.led_color);
    if (lbl) lbl.textContent = String(syn.label_vi || syn.emotion || 'Cân bằng');
    if (meta) {
      const spd = Number(syn.recommended_speed || 1.0).toFixed(2);
      meta.textContent = 'Biểu cảm: ' + String(syn.recommended_expression || 'SPEAKING') + ' | Tốc độ đọc: ' + spd + 'x | Đèn: ' + String(syn.led_pattern || 'STEADY_CALM');
    }
    if (care) {
      if (syn.proactive_care) {
        care.textContent = String(syn.proactive_care);
        care.hidden = false;
      } else {
        care.hidden = true;
      }
    }
    if (sigAutoGalaxyEnabled && syn.galaxy_sync && sceneManager && typeof sceneManager.setConfig === 'function') {
      const activeSc = sceneManager.getActiveScene && sceneManager.getActiveScene();
      if (activeSc && activeSc.id === 'milky-galaxy') {
        sceneManager.setConfig({
          galaxy_palette: syn.galaxy_sync.palette || 'classic',
          galaxy_speed: Number(syn.galaxy_sync.speed || 1.0),
          galaxy_brightness: Number(syn.galaxy_sync.brightness || 1.0)
        }, { saveServer: false });
      }
    }
  }

  function executeRoutineActions(actions) {
    if (!Array.isArray(actions) || !actions.length) return;
    actions.forEach(function (act) {
      if (!act || !act.type) return;
      if (act.type === 'SWITCH_SCENE' && act.scene_id && sceneManager && typeof sceneManager.selectScene === 'function') {
        sceneManager.selectScene(act.scene_id, { saveServer: true });
      } else if (act.type === 'GALAXY_PALETTE' && act.palette && sceneManager && typeof sceneManager.setConfig === 'function') {
        sceneManager.setConfig({ galaxy_palette: act.palette }, { saveServer: true });
      } else if (act.type === 'STOP_MEDIA') {
        if (typeof stopMp3Playback === 'function') {
          try { stopMp3Playback(true); } catch (_e) {}
        }
      } else if (act.type === 'SWITCH_LANG' && act.lang) {
        const l = String(act.lang).slice(0, 2);
        store.setState({ activeLang: l }, 'lang');
        safeStorageSet(localStorage, 'lumi_lang', l);
        fsm.setLanguage(l);
        renderI18n();
      } else if (act.type === 'SET_EXPRESSION' && act.expression) {
        apiJson('/api/robot/expression', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ expression: act.expression })
        }).catch(function () {});
      } else if (act.type === 'SET_SMART_MODE' && act.mode) {
        apiJson('/api/robot/mode', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mode: act.mode })
        }).catch(function () {});
      } else if (act.type === 'NAV_GOAL' && act.id) {
        apiJson('/api/robot/move', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'nav_goal', id: act.id, name: act.name || act.id, x: act.x || 0, y: act.y || 0 })
        }).catch(function () {});
      }
    });
  }

  async function refreshSignaturePanel() {
    if (IS_KIOSK) return;
    const sid = encodeURIComponent(store.getState().sessionId || 'default_session');
    const res = await apiJson('/api/signature/state?session_id=' + sid);
    if (!res || !res.ok || !res.data) return;
    const d = res.data;

    if (d.synesthesia) applySynesthesiaSync(d.synesthesia);

    // Bridge status
    const bTag = document.getElementById('sigBridgeStatusTag');
    const bSum = document.getElementById('sigBridgeSummary');
    const br = d.active_bridge || d.latest_bridge;
    if (bTag) {
      bTag.textContent = d.active_bridge ? ('Đang bật ' + String(d.active_bridge.lang_a || '').toUpperCase() + ' - ' + String(d.active_bridge.lang_b || '').toUpperCase()) : 'Chưa bật';
      bTag.className = 'lumi-tag' + (d.active_bridge ? ' lumi-tag-safe' : '');
    }
    if (bSum) {
      if (d.active_bridge) {
        bSum.textContent = 'Phiên ' + d.active_bridge.id + ' đang chạy (' + (d.active_bridge.turn_count || 0) + ' lượt). Hãy chuyển sang Hội thoại AI để hai bên nói trực tiếp.';
      } else if (br) {
        bSum.textContent = 'Phiên gần nhất: ' + String(br.lang_a || '').toUpperCase() + ' - ' + String(br.lang_b || '').toUpperCase() + ' (' + (br.turn_count || 0) + ' lượt). Bạn có thể tải biên bản (.md).';
      } else {
        bSum.textContent = 'Chọn cặp ngôn ngữ rồi bấm Bật cầu nối — hai bên nói tự nhiên, Lumi tự nhận diện và ghi biên bản song ngữ.';
      }
    }

    // Mission status
    const mTag = document.getElementById('sigMissionStatusTag');
    const mBox = document.getElementById('sigMissionActiveBox');
    const m = d.active_mission;
    if (mTag) {
      mTag.textContent = m ? (m.status + ' ' + m.progress_pct + '%') : 'Sẵn sàng';
      mTag.className = 'lumi-tag' + (m && m.status === 'RUNNING' ? ' lumi-tag-safe' : '');
    }
    if (mBox) {
      if (!m) {
        mBox.innerHTML = '<div class="lumi-sig-muted">Chưa có nhiệm vụ đang chạy. Chọn kịch bản mẫu hoặc nói "Lên kế hoạch đón đoàn khách Nhật VIP".</div>';
      } else {
        const stepsHtml = (m.steps || []).map(function (st) {
          const cls = st.status === 'DONE' ? ' is-done' : (st.status === 'ACTIVE' ? ' is-active' : '');
          const stTxt = st.status === 'DONE' ? 'Xong' : (st.status === 'ACTIVE' ? 'Đang chạy' : 'Chờ');
          return '<div class="lumi-sig-step-item' + cls + '"><span>' + escHtml(st.step + '. ' + st.name) + '</span><span class="lumi-mono">' + escHtml(stTxt) + '</span></div>';
        }).join('');
        mBox.innerHTML =
          '<div class="lumi-sig-mission-head"><span>' + escHtml(m.title) + '</span><span class="lumi-mono">' + escHtml(String(m.progress_pct || 0) + '%') + '</span></div>' +
          '<div class="lumi-sig-step-list">' + stepsHtml + '</div>';
      }
    }

    // Routines list
    const rCnt = document.getElementById('sigRoutineCount');
    const rList = document.getElementById('sigRoutineList');
    const routines = Array.isArray(d.routines) ? d.routines : [];
    if (rCnt) rCnt.textContent = routines.length + ' kịch bản';
    if (rList) {
      if (!routines.length) {
        rList.innerHTML = '<div class="lumi-sig-muted">Chưa có kịch bản nào. Bạn có thể tạo ngay tại đây hoặc dạy trực tiếp bằng giọng nói.</div>';
      } else {
        rList.innerHTML = routines.map(function (rt) {
          return (
            '<div class="lumi-sig-item">' +
              '<div class="lumi-sig-item-main">' +
                '<div class="lumi-sig-item-title">' + escHtml(rt.trigger_display) + '</div>' +
                '<div class="lumi-sig-item-sub">' + escHtml((rt.actions || []).length + ' hành động | Đã chạy ' + (rt.run_count || 0) + ' lần') + '</div>' +
              '</div>' +
              '<div class="lumi-sig-item-actions">' +
                '<button type="button" class="lumi-table-btn" data-sig-run-routine="' + escHtml(rt.id) + '">Chạy</button>' +
                '<button type="button" class="lumi-table-btn" data-sig-del-routine="' + escHtml(rt.id) + '">Xóa</button>' +
              '</div>' +
            '</div>'
          );
        }).join('');
        rList.querySelectorAll('[data-sig-run-routine]').forEach(function (btn) {
          btn.addEventListener('click', async function () {
            const rid = Number(btn.getAttribute('data-sig-run-routine'));
            const r = await apiJson('/api/routines', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ action: 'run', id: rid })
            });
            if (r && r.ok && r.data) {
              executeRoutineActions(r.data.routine_actions || []);
              showToast('Đã thực thi kịch bản "' + (r.data.routine && r.data.routine.trigger_display || '') + '".');
              refreshSignaturePanel();
            }
          });
        });
        rList.querySelectorAll('[data-sig-del-routine]').forEach(function (btn) {
          btn.addEventListener('click', async function () {
            const rid = Number(btn.getAttribute('data-sig-del-routine'));
            await apiJson('/api/routines?id=' + rid, { method: 'DELETE' });
            showToast('Đã xóa kịch bản tự động.');
            refreshSignaturePanel();
          });
        });
      }
    }

    // Learned facts
    const fCnt = document.getElementById('sigFactsCount');
    const fList = document.getElementById('sigFactsList');
    const facts = Array.isArray(d.learned_facts) ? d.learned_facts : [];
    if (fCnt) fCnt.textContent = facts.length + ' mục';
    if (fList) {
      if (!facts.length) {
        fList.innerHTML = '<div class="lumi-sig-muted">Nói "Ghi nhận kiến thức: ..." hoặc "Sai rồi, ..." để dạy Lumi cập nhật tức thì.</div>';
      } else {
        fList.innerHTML = facts.map(function (fc) {
          return (
            '<div class="lumi-sig-item">' +
              '<div class="lumi-sig-item-main">' +
                '<div class="lumi-sig-item-title">' + escHtml(fc.fact_text) + '</div>' +
                '<div class="lumi-sig-item-sub lumi-mono">' + escHtml(fc.updated_at || '') + '</div>' +
              '</div>' +
              '<div class="lumi-sig-item-actions">' +
                '<button type="button" class="lumi-table-btn" data-sig-del-fact="' + escHtml(fc.id) + '">Xóa</button>' +
              '</div>' +
            '</div>'
          );
        }).join('');
        fList.querySelectorAll('[data-sig-del-fact]').forEach(function (btn) {
          btn.addEventListener('click', async function () {
            const fid = Number(btn.getAttribute('data-sig-del-fact'));
            await apiJson('/api/learned_facts?id=' + fid, { method: 'DELETE' });
            showToast('Đã xóa kiến thức.');
            refreshSignaturePanel();
          });
        });
      }
    }

    // Neural trace table
    const tBody = document.getElementById('sigTraceBody');
    const traces = Array.isArray(d.neural_trace) ? d.neural_trace : [];
    if (tBody) {
      if (!traces.length) {
        tBody.innerHTML = '<tr><td colspan="5" class="lumi-text-secondary">Chưa có lượt xử lý nào trong phiên này.</td></tr>';
      } else {
        tBody.innerHTML = traces.slice(0, 10).map(function (tr) {
          return (
            '<tr>' +
              '<td class="lumi-mono lumi-col-nowrap">' + escHtml(tr.time || '--') + '</td>' +
              '<td class="lumi-mono lumi-col-nowrap">' + escHtml(tr.lang || 'VI') + '</td>' +
              '<td class="lumi-col-desc">' + escHtml(formatSourceLabel(tr.pipeline_stage) || tr.pipeline_stage) + '</td>' +
              '<td class="lumi-col-nowrap">' + escHtml(tr.emotion || 'CALM_NEUTRAL') + '</td>' +
              '<td class="lumi-mono lumi-col-nowrap">' + escHtml(String(Math.round(Number(tr.latency_ms || 0))) + ' ms') + '</td>' +
            '</tr>'
          );
        }).join('');
      }
    }
  }

  function wireSignatureStudio() {
    if (IS_KIOSK) return;
    const autoChk = document.getElementById('sigAutoGalaxyChk');
    if (autoChk) {
      autoChk.checked = sigAutoGalaxyEnabled;
      autoChk.addEventListener('change', function () {
        sigAutoGalaxyEnabled = Boolean(autoChk.checked);
        safeStorageSet(localStorage, 'lumi_sig_auto_galaxy', sigAutoGalaxyEnabled ? '1' : '0');
        showToast(sigAutoGalaxyEnabled ? 'Đã bật đồng bộ Dải Ngân Hà theo cảm xúc.' : 'Đã tắt tự đồng bộ Dải Ngân Hà.');
      });
    }
    const refBtn = document.getElementById('sigRefreshBtn');
    if (refBtn) refBtn.addEventListener('click', refreshSignaturePanel);

    // Bridge buttons
    const bStart = document.getElementById('sigBridgeStartBtn');
    const bClose = document.getElementById('sigBridgeCloseBtn');
    const bExport = document.getElementById('sigBridgeExportBtn');
    if (bStart) {
      bStart.addEventListener('click', async function () {
        const la = (document.getElementById('sigBridgeLangA') || {}).value || 'vi';
        const lb = (document.getElementById('sigBridgeLangB') || {}).value || 'ko';
        const r = await apiJson('/api/bridge', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'start', lang_a: la, lang_b: lb, session_id: store.getState().sessionId })
        });
        if (r && r.ok) {
          showToast('Đã bật cầu nối phiên dịch 2 chiều ' + la.toUpperCase() + ' - ' + lb.toUpperCase() + '.');
          refreshSignaturePanel();
        }
      });
    }
    if (bClose) {
      bClose.addEventListener('click', async function () {
        const r = await apiJson('/api/bridge', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'close', session_id: store.getState().sessionId })
        });
        if (r && r.ok) {
          showToast('Đã kết thúc cầu nối và lưu biên bản song ngữ.');
          refreshSignaturePanel();
        } else {
          showToast('Hiện không có phiên cầu nối nào đang bật.');
        }
      });
    }
    if (bExport) {
      bExport.addEventListener('click', function () {
        const sid = encodeURIComponent(store.getState().sessionId || 'default_session');
        window.open('/api/bridge/export?session_id=' + sid, '_blank', 'noopener');
      });
    }

    // Mission presets & controls
    document.querySelectorAll('[data-sig-mission-preset]').forEach(function (btn) {
      btn.addEventListener('click', async function () {
        const goal = btn.getAttribute('data-sig-mission-preset') || '';
        const r = await apiJson('/api/missions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'create', goal: goal, session_id: store.getState().sessionId, lang: store.getState().activeLang })
        });
        if (r && r.ok && r.data) {
          if (Array.isArray(r.data.routine_actions)) executeRoutineActions(r.data.routine_actions);
          showToast('Đã khởi chạy nhiệm vụ: ' + (r.data.mission && r.data.mission.title || goal));
          refreshSignaturePanel();
        }
      });
    });
    const mNext = document.getElementById('sigMissionNextBtn');
    const mPause = document.getElementById('sigMissionPauseBtn');
    const mAbort = document.getElementById('sigMissionAbortBtn');
    if (mNext) {
      mNext.addEventListener('click', async function () {
        const r = await apiJson('/api/missions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'step', session_id: store.getState().sessionId })
        });
        if (r && r.ok && r.data) {
          if (Array.isArray(r.data.routine_actions)) executeRoutineActions(r.data.routine_actions);
          showToast(r.data.message || 'Đã chuyển bước nhiệm vụ.');
          refreshSignaturePanel();
        } else {
          showToast(extractApiError(r && r.data, 'Không thể chuyển bước nhiệm vụ lúc này.'));
        }
      });
    }
    if (mPause) {
      mPause.addEventListener('click', async function () {
        await apiJson('/api/missions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'pause', session_id: store.getState().sessionId })
        });
        showToast('Đã tạm dừng nhiệm vụ.');
        refreshSignaturePanel();
      });
    }
    if (mAbort) {
      mAbort.addEventListener('click', async function () {
        await apiJson('/api/missions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: 'abort', session_id: store.getState().sessionId })
        });
        showToast('Đã hủy an toàn nhiệm vụ.');
        refreshSignaturePanel();
      });
    }

    // Save routine
    const rSave = document.getElementById('sigRoutineSaveBtn');
    if (rSave) {
      rSave.addEventListener('click', async function () {
        const trigInp = document.getElementById('sigRoutineTriggerInput');
        const specInp = document.getElementById('sigRoutineSpecInput');
        const trig = String((trigInp && trigInp.value) || '').trim();
        const spec = String((specInp && specInp.value) || '').trim();
        if (!trig || !spec) {
          showToast('Vui lòng nhập tên lệnh kích hoạt và chuỗi hành động.');
          return;
        }
        const r = await apiJson('/api/routines', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ trigger: trig, spec: spec, lang: store.getState().activeLang })
        });
        if (r && r.ok) {
          if (trigInp) trigInp.value = '';
          if (specInp) specInp.value = '';
          showToast('Đã lưu kịch bản tự động "' + trig + '".');
          refreshSignaturePanel();
        } else {
          showToast(extractApiError(r && r.data, 'Chưa nhận diện được hành động hợp lệ.'));
        }
      });
    }

    // Teach fact
    const fSave = document.getElementById('sigFactSaveBtn');
    if (fSave) {
      fSave.addEventListener('click', async function () {
        const inp = document.getElementById('sigFactInput');
        const txt = String((inp && inp.value) || '').trim();
        if (!txt) {
          showToast('Vui lòng nhập nội dung kiến thức cần ghi nhớ.');
          return;
        }
        const r = await apiJson('/api/learned_facts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text: txt, lang: store.getState().activeLang })
        });
        if (r && r.ok) {
          if (inp) inp.value = '';
          showToast('Lumi đã ghi nhớ tức thì kiến thức mới.');
          refreshSignaturePanel();
        } else {
          showToast(extractApiError(r && r.data, 'Không thể lưu kiến thức này.'));
        }
      });
    }
  }

  /* ==========================================================================
     LUMI THESIS CORE v12.0 — RESEARCH & ALGORITHMS LAB CONTROLLER
     (Interactive A* 2D Occupancy Map + Hybrid RAG + Academic WER/CER + Eval)
     ========================================================================== */
  let researchMapState = {
    world: 'hpc',
    mapInfo: null,
    dynamicObstacles: [],
    lastPlan: null
  };

  function renderAstarMapSvg(plan) {
    const wrap = document.getElementById('resAstarMapWrap');
    if (!wrap || !plan || !plan.bounds) return;
    const b = plan.bounds;
    const W = 480;
    const H = 330;
    const pad = 26;
    const spanX = Math.max(1, b.x_max - b.x_min);
    const spanY = Math.max(1, b.y_max - b.y_min);
    const sx = function (wx) { return pad + ((wx - b.x_min) / spanX) * (W - pad * 2); };
    const sy = function (wy) { return H - pad - ((wy - b.y_min) / spanY) * (H - pad * 2); };
    const sr = function (r) { return (r / spanX) * (W - pad * 2); };

    let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Bản đồ quy hoạch đường đi A*">';
    // Coordinate grid
    for (let gx = Math.ceil(b.x_min); gx <= Math.floor(b.x_max); gx++) {
      const px = sx(gx).toFixed(1);
      svg += '<line x1="' + px + '" y1="' + pad + '" x2="' + px + '" y2="' + (H - pad) + '" stroke="var(--border-hairline)" stroke-width="1"/>';
    }
    for (let gy = Math.ceil(b.y_min); gy <= Math.floor(b.y_max); gy++) {
      const py = sy(gy).toFixed(1);
      svg += '<line x1="' + pad + '" y1="' + py + '" x2="' + (W - pad) + '" y2="' + py + '" stroke="var(--border-hairline)" stroke-width="1"/>';
    }
    // Obstacles (static vs dynamic)
    (plan.obstacles || []).forEach(function (ob) {
      const cx = sx(ob.x).toFixed(1);
      const cy = sy(ob.y).toFixed(1);
      const rad = Math.max(7, sr(ob.r)).toFixed(1);
      const isDyn = ob.kind === 'dynamic';
      svg += '<circle cx="' + cx + '" cy="' + cy + '" r="' + rad + '" fill="' + (isDyn ? 'var(--status-warn)' : 'var(--text-muted)') + '" fill-opacity="' + (isDyn ? '0.32' : '0.26') + '" stroke="' + (isDyn ? 'var(--status-warn)' : 'var(--border-strong)') + '" stroke-width="1.6"' + (isDyn ? ' stroke-dasharray="4 3"' : '') + '/>';
    });
    // Raw A* grid path (thin dotted)
    if (Array.isArray(plan.raw_waypoints) && plan.raw_waypoints.length > 1) {
      const rawPts = plan.raw_waypoints.map(function (p) { return sx(p.x).toFixed(1) + ',' + sy(p.y).toFixed(1); }).join(' ');
      svg += '<polyline points="' + rawPts + '" fill="none" stroke="var(--text-muted)" stroke-width="1.4" stroke-dasharray="3 3" opacity="0.7"/>';
    }
    // Smoothed Line-of-Sight trajectory
    if (Array.isArray(plan.waypoints) && plan.waypoints.length > 1) {
      const smPts = plan.waypoints.map(function (p) { return sx(p.x).toFixed(1) + ',' + sy(p.y).toFixed(1); }).join(' ');
      svg += '<polyline points="' + smPts + '" fill="none" stroke="var(--accent-primary)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>';
      plan.waypoints.forEach(function (p) {
        svg += '<circle cx="' + sx(p.x).toFixed(1) + '" cy="' + sy(p.y).toFixed(1) + '" r="3.5" fill="var(--accent-primary)"/>';
      });
    }
    // Stations
    (plan.stations || []).forEach(function (st) {
      const cx = sx(st.x).toFixed(1);
      const cy = sy(st.y).toFixed(1);
      const isStart = plan.start && st.id === plan.start.id;
      const isGoal = plan.goal && st.id === plan.goal.id;
      const col = isStart ? 'var(--status-safe)' : (isGoal ? 'var(--status-danger)' : 'var(--text-secondary)');
      svg += '<circle cx="' + cx + '" cy="' + cy + '" r="' + (isStart || isGoal ? '6.5' : '4.5') + '" fill="' + col + '" stroke="var(--bg-surface)" stroke-width="1.5"/>';
      svg += '<text x="' + (Number(cx) + 7).toFixed(1) + '" y="' + (Number(cy) + 3.5).toFixed(1) + '" fill="var(--text-primary)" font-size="9.5" font-weight="600">' + escHtml(st.name.split('-')[0].trim().slice(0, 18)) + '</text>';
    });
    svg += '</svg>';
    wrap.innerHTML = svg;
  }

  async function runAstarPlanNow(dispatch3d) {
    const worldSel = document.getElementById('resAstarWorldSel');
    const startSel = document.getElementById('resAstarStartSel');
    const goalSel = document.getElementById('resAstarGoalSel');
    const metBox = document.getElementById('resAstarMetrics');
    const tag = document.getElementById('resAstarStatusTag');
    const world = (worldSel && worldSel.value) || researchMapState.world || 'hpc';
    const start = (startSel && startSel.value) || 'origin';
    const goal = (goalSel && goalSel.value) || 'library';

    const r = await apiJson('/api/planner/astar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        world: world,
        start: start,
        goal: goal,
        dynamic_obstacles: researchMapState.dynamicObstacles,
        dispatch_3d: Boolean(dispatch3d)
      })
    });
    if (!r || !r.ok || !r.data) {
      showToast(extractApiError(r && r.data, 'Không thể chạy thuật toán A* lúc này.'));
      return;
    }
    const plan = r.data;
    researchMapState.lastPlan = plan;
    renderAstarMapSvg(plan);
    if (tag) {
      tag.textContent = plan.reachable ? 'Tối ưu ' + (plan.metrics && plan.metrics.path_optimality_ratio) + 'x' : 'Bị chặn';
      tag.className = 'lumi-tag ' + (plan.reachable ? 'lumi-tag-safe' : 'lumi-tag-danger');
    }
    if (metBox) {
      if (plan.reachable && plan.metrics) {
        const m = plan.metrics;
        metBox.textContent =
          'Quãng đường: ' + m.smoothed_length_m + ' m (chim bay ' + m.straight_line_m + ' m) | ' +
          'Nút A*: ' + m.nodes_expanded + ' (' + m.planning_time_ms + ' ms) -> ' + m.smoothed_waypoints + ' điểm mốc | ' +
          'Dự kiến: ' + m.estimated_duration_s + 's | DWA: ' + (m.dwa_safety_ok ? 'An toàn' : 'Cảnh báo') + ' | Vật cản động: ' + researchMapState.dynamicObstacles.length;
      } else {
        metBox.textContent = plan.message || 'Vật cản chặn kín lối đi — hãy xóa bớt vật cản động.';
      }
    }
    if (dispatch3d && plan.reachable) {
      showToast('Đã gửi quỹ đạo A* (' + (plan.waypoints || []).length + ' điểm mốc) sang Robot 3D.');
    }
  }

  async function loadResearchMap(worldId) {
    researchMapState.world = worldId || 'hpc';
    researchMapState.dynamicObstacles = [];
    const r = await apiJson('/api/planner/map?world=' + encodeURIComponent(researchMapState.world));
    if (!r || !r.ok || !r.data || !r.data.map) return;
    researchMapState.mapInfo = r.data.map;
    const stations = r.data.map.stations || [];
    const startSel = document.getElementById('resAstarStartSel');
    const goalSel = document.getElementById('resAstarGoalSel');
    const optsHtml = stations.map(function (s) {
      return '<option value="' + escHtml(s.id) + '">' + escHtml(s.name) + '</option>';
    }).join('');
    if (startSel) {
      startSel.innerHTML = optsHtml;
      if (stations[0]) startSel.value = stations[0].id;
    }
    if (goalSel) {
      goalSel.innerHTML = optsHtml;
      if (stations[2]) goalSel.value = stations[2].id;
    }
    await runAstarPlanNow(false);
  }

  async function refreshRagStatsPanel() {
    const r = await apiJson('/api/rag/stats');
    if (!r || !r.ok || !r.data) return;
    const badge = document.getElementById('resRagStatsBadge');
    const metaEl = document.getElementById('resRagVectorMeta');
    const st = r.data.stats || {};
    if (badge) {
      badge.textContent = (st.total_chunks || 0) + ' chunks · ' + (st.indexed_vectors || 0) + ' vectors';
    }
    if (metaEl) {
      const qStatus = st.qdrant_active
        ? ('Hoạt động (' + (st.qdrant_mode || 'local') + ')')
        : ('Dự phòng BM25 (' + (st.qdrant_mode || 'offline') + ')');
      const embTxt = st.embedding_model
        ? (st.embedding_model + ' (' + (st.embedding_dim || 768) + 'd)')
        : 'Chưa cấu hình';
      metaEl.textContent =
        'Qdrant: ' + qStatus +
        ' | Collection: ' + (st.qdrant_collection || 'lumi_knowledge_v1') +
        ' | Vector: ' + (st.indexed_vectors || 0) + '/' + (st.total_chunks || 0) +
        ' | Model: ' + embTxt;
    }
    const docsEl = document.getElementById('resRagCustomDocs');
    const docs = Array.isArray(r.data.documents) ? r.data.documents : [];
    if (docsEl) {
      if (!docs.length) {
        docsEl.innerHTML = '<div class="lumi-sig-muted">Chưa nạp tài liệu tùy chỉnh nào (đang lập chỉ mục ' + (st.kb_seed_chunks || 49) + ' mục tri thức chuẩn HPC).</div>';
      } else {
        docsEl.innerHTML = docs.map(function (d) {
          return (
            '<div class="lumi-sig-item">' +
              '<div class="lumi-sig-item-main">' +
                '<div class="lumi-sig-item-title">' + escHtml(d.title) + '</div>' +
                '<div class="lumi-sig-item-sub lumi-mono">' + escHtml(d.chunk_count + ' đoạn | ' + (d.lang || 'vi').toUpperCase()) + '</div>' +
              '</div>' +
              '<div class="lumi-sig-item-actions">' +
                '<button type="button" class="lumi-table-btn" data-res-del-doc="' + escHtml(d.first_id) + '">Xóa</button>' +
              '</div>' +
            '</div>'
          );
        }).join('');
        docsEl.querySelectorAll('[data-res-del-doc]').forEach(function (btn) {
          btn.addEventListener('click', async function () {
            const did = Number(btn.getAttribute('data-res-del-doc'));
            await apiJson('/api/rag/documents?id=' + did, { method: 'DELETE' });
            showToast('Đã xóa tài liệu khỏi chỉ mục Hybrid RAG.');
            refreshRagStatsPanel();
          });
        });
      }
    }
  }

  async function refreshPronAnalyticsPanel() {
    const r = await apiJson('/api/pronunciation/analytics?limit=10');
    if (!r || !r.ok || !r.data || !r.data.analytics) return;
    const an = r.data.analytics;
    const badge = document.getElementById('resPronSummaryBadge');
    if (badge) badge.textContent = an.total_sessions + ' phiên | TB ' + an.overall_avg_score + '/100';
  }

  async function refreshResearchLabPanel() {
    if (IS_KIOSK) return;
    if (!researchMapState.mapInfo) {
      await loadResearchMap(researchMapState.world);
    }
    refreshRagStatsPanel();
    refreshPronAnalyticsPanel();
    refreshFlightRecorderPanel();
  }

  function renderPidOverlaySvg(sim) {
    const wrap = document.getElementById('resPidChartWrap');
    if (!wrap || !sim || !sim.bounds) return;
    const b = sim.bounds;
    const W = 480;
    const H = 330;
    const pad = 26;
    const spanX = Math.max(1, b.x_max - b.x_min);
    const spanY = Math.max(1, b.y_max - b.y_min);
    const sx = function (wx) { return pad + ((wx - b.x_min) / spanX) * (W - pad * 2); };
    const sy = function (wy) { return H - pad - ((wy - b.y_min) / spanY) * (H - pad * 2); };
    const sr = function (r) { return (r / spanX) * (W - pad * 2); };

    let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Biểu đồ bám quỹ đạo PID Digital Twin">';
    for (let gx = Math.ceil(b.x_min); gx <= Math.floor(b.x_max); gx++) {
      const px = sx(gx).toFixed(1);
      svg += '<line x1="' + px + '" y1="' + pad + '" x2="' + px + '" y2="' + (H - pad) + '" stroke="var(--border-hairline)" stroke-width="1"/>';
    }
    for (let gy = Math.ceil(b.y_min); gy <= Math.floor(b.y_max); gy++) {
      const py = sy(gy).toFixed(1);
      svg += '<line x1="' + pad + '" y1="' + py + '" x2="' + (W - pad) + '" y2="' + py + '" stroke="var(--border-hairline)" stroke-width="1"/>';
    }
    (sim.obstacles || []).forEach(function (ob) {
      svg += '<circle cx="' + sx(ob.x).toFixed(1) + '" cy="' + sy(ob.y).toFixed(1) + '" r="' + Math.max(6, sr(ob.r)).toFixed(1) + '" fill="var(--text-muted)" fill-opacity="0.22" stroke="var(--border-strong)" stroke-width="1.2"/>';
    });
    if (Array.isArray(sim.reference_waypoints) && sim.reference_waypoints.length > 1) {
      const refPts = sim.reference_waypoints.map(function (p) { return sx(p.x).toFixed(1) + ',' + sy(p.y).toFixed(1); }).join(' ');
      svg += '<polyline points="' + refPts + '" fill="none" stroke="var(--text-muted)" stroke-width="2" stroke-dasharray="5 4"/>';
    }
    if (Array.isArray(sim.trace) && sim.trace.length > 1) {
      const pidPts = sim.trace.map(function (p) { return sx(p.x).toFixed(1) + ',' + sy(p.y).toFixed(1); }).join(' ');
      svg += '<polyline points="' + pidPts + '" fill="none" stroke="var(--status-safe)" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>';
    }
    if (sim.start) {
      svg += '<circle cx="' + sx(sim.start.x).toFixed(1) + '" cy="' + sy(sim.start.y).toFixed(1) + '" r="6" fill="var(--accent-primary)" stroke="var(--bg-surface)" stroke-width="1.5"/>';
    }
    if (sim.goal) {
      svg += '<circle cx="' + sx(sim.goal.x).toFixed(1) + '" cy="' + sy(sim.goal.y).toFixed(1) + '" r="6" fill="var(--status-danger)" stroke="var(--bg-surface)" stroke-width="1.5"/>';
    }
    svg += '</svg>';
    wrap.innerHTML = svg;
  }

  async function runPidDigitalTwinNow() {
    const worldSel = document.getElementById('resAstarWorldSel');
    const startSel = document.getElementById('resAstarStartSel');
    const goalSel = document.getElementById('resAstarGoalSel');
    const kpv = Number((document.getElementById('resPidKpvInput') || {}).value || 1.1);
    const kpw = Number((document.getElementById('resPidKpwInput') || {}).value || 2.6);
    const kdw = Number((document.getElementById('resPidKdwInput') || {}).value || 0.24);
    const tag = document.getElementById('resPidGradeTag');
    const metEl = document.getElementById('resPidMetrics');

    const r = await apiJson('/api/kinematics/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        world: (worldSel && worldSel.value) || researchMapState.world || 'hpc',
        start: (startSel && startSel.value) || 'origin',
        goal: (goalSel && goalSel.value) || 'library',
        dynamic_obstacles: researchMapState.dynamicObstacles,
        kp_v: kpv,
        kp_w: kpw,
        kd_w: kdw
      })
    });
    if (!r || !r.ok || !r.data) {
      showToast(extractApiError(r && r.data, 'Không thể chạy mô phỏng PID lúc này.'));
      return;
    }
    const sim = r.data;
    renderPidOverlaySvg(sim);
    if (tag) {
      tag.textContent = sim.stability_grade || (sim.converged ? 'Hội tụ' : 'Chưa hội tụ');
      tag.className = 'lumi-tag ' + (sim.converged ? 'lumi-tag-safe' : 'lumi-tag-warn');
    }
    if (metEl && sim.metrics) {
      const m = sim.metrics;
      metEl.textContent =
        'CTE RMS: ' + m.cte_rms_m + ' m (Max ' + m.cte_max_m + ' m) | ' +
        'Đỉnh bánh: ' + m.peak_wheel_rpm + ' RPM | ' +
        'Thời gian: ' + m.duration_s + 's | ' +
        'Năng lượng: ' + m.total_energy_wh + ' Wh (' + m.battery_drop_pct + '% pin, tầm ' + m.estimated_range_km + ' km)';
    }
  }

  async function refreshFlightRecorderPanel() {
    const r = await apiJson('/api/flight_recorder?limit=10');
    if (!r || !r.ok || !r.data) return;
    const ver = r.data.verification || {};
    const items = Array.isArray(r.data.items) ? r.data.items : [];
    const badge = document.getElementById('resFlightBadge');
    const sum = document.getElementById('resFlightSummary');
    const body = document.getElementById('resFlightBody');
    if (badge) {
      badge.textContent = ver.valid ? ('SHA-256 Toàn vẹn (' + (ver.verified_count || 0) + ')') : ('Cảnh báo #' + ver.first_broken_seq);
      badge.className = 'lumi-tag ' + (ver.valid ? 'lumi-tag-safe' : 'lumi-tag-danger');
    }
    if (sum) {
      sum.textContent = String(ver.reason || '') + (ver.head_hash ? (' | Head: ' + String(ver.head_hash).slice(0, 16)) : '');
    }
    if (body) {
      if (!items.length) {
        body.innerHTML = '<tr><td colspan="5" class="lumi-text-secondary">Hộp đen đang trống (chuỗi Genesis toàn vẹn 100%).</td></tr>';
      } else {
        body.innerHTML = items.map(function (it) {
          return (
            '<tr>' +
              '<td class="lumi-mono lumi-col-nowrap">#' + escHtml(it.seq) + '</td>' +
              '<td class="lumi-mono lumi-col-nowrap">' + escHtml(String(it.ts || '').slice(11, 19)) + '</td>' +
              '<td class="lumi-col-desc">' + escHtml(it.event_type) + '</td>' +
              '<td class="lumi-mono lumi-col-nowrap">' + escHtml(it.severity) + '</td>' +
              '<td class="lumi-mono lumi-col-nowrap">' + escHtml(String(it.entry_hash || '').slice(0, 10)) + '</td>' +
            '</tr>'
          );
        }).join('');
      }
    }
  }

  function wireResearchLab() {
    if (IS_KIOSK) return;

    // A* Map controls + click-to-drop dynamic obstacle
    const worldSel = document.getElementById('resAstarWorldSel');
    if (worldSel) {
      worldSel.addEventListener('change', function () { loadResearchMap(worldSel.value); });
    }
    const planBtn = document.getElementById('resAstarPlanBtn');
    if (planBtn) planBtn.addEventListener('click', function () { runAstarPlanNow(false); });
    const send3dBtn = document.getElementById('resAstarSend3dBtn');
    if (send3dBtn) send3dBtn.addEventListener('click', function () { runAstarPlanNow(true); });
    const clrBtn = document.getElementById('resAstarClearObsBtn');
    if (clrBtn) {
      clrBtn.addEventListener('click', function () {
        researchMapState.dynamicObstacles = [];
        runAstarPlanNow(false);
        showToast('Đã xóa toàn bộ vật cản động trên bản đồ A*.');
      });
    }
    const mapWrap = document.getElementById('resAstarMapWrap');
    if (mapWrap) {
      mapWrap.addEventListener('click', function (ev) {
        const plan = researchMapState.lastPlan;
        if (!plan || !plan.bounds) return;
        const rect = mapWrap.getBoundingClientRect();
        if (rect.width <= 0 || rect.height <= 0) return;
        const padX = (26 / 480) * rect.width;
        const padY = (26 / 330) * rect.height;
        const rx = Math.max(0, Math.min(1, (ev.clientX - rect.left - padX) / Math.max(1, rect.width - padX * 2)));
        const ry = Math.max(0, Math.min(1, 1 - (ev.clientY - rect.top - padY) / Math.max(1, rect.height - padY * 2)));
        const b = plan.bounds;
        const wx = Number((b.x_min + rx * (b.x_max - b.x_min)).toFixed(2));
        const wy = Number((b.y_min + ry * (b.y_max - b.y_min)).toFixed(2));
        researchMapState.dynamicObstacles.push({ x: wx, y: wy, r: 0.45 });
        if (researchMapState.dynamicObstacles.length > 10) researchMapState.dynamicObstacles.shift();
        runAstarPlanNow(false);
      });
    }

    // Hybrid RAG Search & Ingest
    const ragBtn = document.getElementById('resRagSearchBtn');
    const ragInp = document.getElementById('resRagQueryInput');
    async function runRagSearch() {
      const q = String((ragInp && ragInp.value) || '').trim();
      const box = document.getElementById('resRagResults');
      if (!q || !box) return;
      const r = await apiJson('/api/rag/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: q, top_k: 4, lang: store.getState().activeLang })
      });
      if (!r || !r.ok || !r.data) {
        box.innerHTML = '<div class="lumi-sig-muted">Không thể truy vấn Hybrid RAG lúc này.</div>';
        return;
      }
      const hits = r.data.results || [];
      if (!hits.length) {
        box.innerHTML = '<div class="lumi-sig-muted">Không tìm thấy đoạn văn bản khớp truy vấn.</div>';
        return;
      }
      const backendLabel = r.data.vector_backend || (r.data.qdrant_active ? 'qdrant_local' : 'lexical_only');
      const metaBar =
        '<div class="lumi-res-metrics-strip lumi-mono" style="margin-bottom:6px;">' +
          'Backend: ' + escHtml(backendLabel) +
          ' | Vector hits: ' + escHtml(r.data.vector_hits || 0) +
          ' | Thời gian: ' + escHtml(r.data.retrieval_ms || 0) + ' ms' +
        '</div>';
      box.innerHTML = metaBar + hits.map(function (h) {
        const vecScore = (h.vector_score !== undefined && h.vector_score !== null) ? h.vector_score : 0;
        return (
          '<div class="lumi-sig-item">' +
            '<div class="lumi-sig-item-main">' +
              '<div class="lumi-sig-item-title">[' + escHtml(h.citation_id) + '] ' + escHtml(h.title) + '</div>' +
              '<div class="lumi-sig-item-sub">' + escHtml(String(h.content || '').slice(0, 150)) + '</div>' +
              '<div class="lumi-sig-item-sub lumi-mono">Hybrid RRF: ' + escHtml(h.hybrid_score) + ' | Vector: ' + escHtml(vecScore) + ' | BM25: ' + escHtml(h.bm25_score) + ' | Cosine: ' + escHtml(h.cosine_score) + '</div>' +
            '</div>' +
          '</div>'
        );
      }).join('');
    }
    if (ragBtn) ragBtn.addEventListener('click', runRagSearch);
    if (ragInp) {
      ragInp.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { e.preventDefault(); runRagSearch(); }
      });
    }

    const reindexBtn = document.getElementById('resRagReindexBtn');
    if (reindexBtn) {
      reindexBtn.addEventListener('click', async function () {
        const prev = reindexBtn.textContent;
        reindexBtn.disabled = true;
        reindexBtn.textContent = 'Đang đồng bộ...';
        const r = await apiJson('/api/rag/reindex', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ force: false })
        });
        reindexBtn.disabled = false;
        reindexBtn.textContent = prev;
        if (r && r.ok && r.data && r.data.sync) {
          const sy = r.data.sync;
          showToast('Qdrant đã đồng bộ ' + (sy.qdrant_points || sy.synced_vectors || 0) + '/' + (sy.corpus_size || 0) + ' vectors.');
          refreshRagStatsPanel();
        } else {
          showToast(extractApiError(r && r.data, 'Không thể đồng bộ Qdrant lúc này.'));
        }
      });
    }

    const ingBtn = document.getElementById('resRagIngestBtn');
    if (ingBtn) {
      ingBtn.addEventListener('click', async function () {
        const tInp = document.getElementById('resRagDocTitle');
        const cInp = document.getElementById('resRagDocContent');
        const title = String((tInp && tInp.value) || '').trim();
        const content = String((cInp && cInp.value) || '').trim();
        if (!title || !content) {
          showToast('Vui lòng nhập tiêu đề và nội dung tài liệu.');
          return;
        }
        const r = await apiJson('/api/rag/ingest', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ title: title, content: content, lang: store.getState().activeLang })
        });
        if (r && r.ok) {
          if (tInp) tInp.value = '';
          if (cInp) cInp.value = '';
          showToast('Đã lập chỉ mục Hybrid RAG thành công (' + (r.data.document && r.data.document.chunks_created || 1) + ' đoạn).');
          refreshRagStatsPanel();
        } else {
          showToast(extractApiError(r && r.data, 'Không thể nạp tài liệu vào RAG.'));
        }
      });
    }

    // Academic Pronunciation Lab (WER / CER)
    const pronBtn = document.getElementById('resPronEvalBtn');
    if (pronBtn) {
      pronBtn.addEventListener('click', async function () {
        const lang = (document.getElementById('resPronLangSel') || {}).value || 'en';
        const target = String((document.getElementById('resPronTargetInput') || {}).value || '').trim();
        const spoken = String((document.getElementById('resPronSpokenInput') || {}).value || '').trim();
        const box = document.getElementById('resPronResultBox');
        if (!target || !spoken || !box) return;
        const r = await apiJson('/api/pronunciation/evaluate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ target_text: target, spoken_text: spoken, lang: lang })
        });
        if (!r || !r.ok || !r.data) {
          showToast('Không thể chấm điểm phát âm lúc này.');
          return;
        }
        const d = r.data;
        const alignHtml = (d.alignment || []).map(function (a) {
          const cls = a.op === 'OK' ? 'is-ok' : (a.op === 'INS' ? 'is-ins' : 'is-sub');
          const txt = a.op === 'OK' ? a.ref : (a.op === 'DEL' ? ('-' + a.ref) : (a.op === 'INS' ? ('+' + a.hyp) : (a.ref + ' -> ' + a.hyp)));
          return '<span class="lumi-res-align-chip ' + cls + '">' + escHtml(txt) + '</span>';
        }).join('');
        const tipsHtml = (d.phonetic_tips || []).map(function (t) {
          return '<div class="lumi-sig-muted">' + escHtml(t) + '</div>';
        }).join('');
        box.innerHTML =
          '<div class="lumi-sig-mission-head">' +
            '<span>Điểm: ' + escHtml(d.accuracy_score) + '/100 (' + escHtml(d.grade || '') + ')</span>' +
            '<span class="lumi-mono">WER ' + escHtml(d.wer_pct) + '% | CER ' + escHtml(d.cer_pct) + '%</span>' +
          '</div>' +
          '<div class="lumi-res-align-row">' + alignHtml + '</div>' +
          tipsHtml;
        refreshPronAnalyticsPanel();
      });
    }

    // Scientific Evaluation Suite (Thesis Chapter 4 Metrics)
    const evalBtn = document.getElementById('resEvalRunBtn');
    const evalMdBtn = document.getElementById('resEvalMdBtn');
    const evalCsvBtn = document.getElementById('resEvalCsvBtn');
    if (evalBtn) {
      evalBtn.addEventListener('click', async function () {
        const badge = document.getElementById('resEvalBadge');
        const kpiBox = document.getElementById('resEvalKpiGrid');
        const matBox = document.getElementById('resEvalMatrixWrap');
        if (badge) badge.textContent = 'Đang đo...';
        const r = await apiJson('/api/evaluation/run?format=json');
        if (!r || !r.ok || !r.data) {
          if (badge) badge.textContent = 'Lỗi đo';
          return;
        }
        const rep = r.data;
        const ld = rep.language_detection || {};
        const rg = rep.hybrid_rag || {};
        const ap = rep.astar_navigation || {};
        const lt = rep.pipeline_latency || {};
        if (badge) {
          badge.textContent = Math.round(rep.total_benchmark_ms || 0) + ' ms';
          badge.className = 'lumi-tag lumi-tag-safe';
        }
        if (kpiBox) {
          kpiBox.innerHTML =
            '<div class="lumi-res-eval-card"><div class="lumi-res-eval-label">Nhận diện 5 Ngôn ngữ</div><div class="lumi-res-eval-val">' + escHtml(ld.accuracy_pct) + '% (F1 ' + escHtml(ld.macro_f1) + ')</div></div>' +
            '<div class="lumi-res-eval-card"><div class="lumi-res-eval-label">Hybrid RAG (R@1 / MRR)</div><div class="lumi-res-eval-val">' + escHtml(rg.recall_at_1_pct) + '% / ' + escHtml(rg.mrr) + '</div></div>' +
            '<div class="lumi-res-eval-card"><div class="lumi-res-eval-label">A* Khả thi / DWA</div><div class="lumi-res-eval-val">' + escHtml(ap.reachability_pct) + '% / ' + escHtml(ap.mean_optimality_ratio) + 'x</div></div>' +
            '<div class="lumi-res-eval-card"><div class="lumi-res-eval-label">Độ trễ P50 / P95</div><div class="lumi-res-eval-val">' + escHtml(lt.p50_ms) + ' / ' + escHtml(lt.p95_ms) + ' ms</div></div>';
        }
        if (matBox && ld.matrix) {
          const langs = ld.labels || ['vi', 'en', 'zh', 'ko', 'ja'];
          const rowsHtml = langs.map(function (trL) {
            const rMap = ld.matrix[trL] || {};
            const pc = (ld.per_class && ld.per_class[trL]) || {};
            return '<tr><td class="lumi-mono"><strong>' + trL.toUpperCase() + '</strong></td>' +
              langs.map(function (prL) { return '<td class="lumi-mono">' + escHtml(rMap[prL] || 0) + '</td>'; }).join('') +
              '<td class="lumi-mono">' + escHtml(pc.f1 || 0) + '</td></tr>';
          }).join('');
          matBox.innerHTML =
            '<table class="lumi-data-table"><thead><tr><th>Thực / Dự đoán</th><th>VI</th><th>EN</th><th>ZH</th><th>KO</th><th>JA</th><th>F1</th></tr></thead><tbody>' +
            rowsHtml + '</tbody></table>';
        }
        showToast('Hoàn tất đo kiểm khoa học 4 hạng mục trong ' + Math.round(rep.total_benchmark_ms || 0) + ' ms.');
      });
    }
    if (evalMdBtn) {
      evalMdBtn.addEventListener('click', function () {
        window.open('/api/evaluation/run?format=md', '_blank', 'noopener');
      });
    }
    if (evalCsvBtn) {
      evalCsvBtn.addEventListener('click', function () {
        window.open('/api/evaluation/run?format=csv', '_blank', 'noopener');
      });
    }

    // PID Digital Twin & SHA-256 Flight Recorder controls
    const pidRunBtn = document.getElementById('resPidRunBtn');
    if (pidRunBtn) pidRunBtn.addEventListener('click', runPidDigitalTwinNow);
    const flVerifyBtn = document.getElementById('resFlightVerifyBtn');
    if (flVerifyBtn) {
      flVerifyBtn.addEventListener('click', async function () {
        await refreshFlightRecorderPanel();
        showToast('Đã xác minh toàn vẹn chuỗi băm mật mã SHA-256 của Hộp đen Robot.');
      });
    }
    const flCsvBtn = document.getElementById('resFlightCsvBtn');
    if (flCsvBtn) {
      flCsvBtn.addEventListener('click', function () {
        window.open('/api/flight_recorder/export?format=csv', '_blank', 'noopener');
      });
    }
  }

  function wireExecutiveDashboard() {
    if (IS_KIOSK) return;
    const bind = function (id, fn) {
      const el = document.getElementById(id);
      if (el) el.addEventListener('click', fn);
    };
    bind('navOverviewBtn', function () { setActiveWorkspaceView('overview'); });
    bind('navDialogueBtn', function () {
      setActiveWorkspaceView('dialogue');
      if (dom.chatInput) dom.chatInput.focus();
    });
    bind('ovOpenChatBtn', function () {
      setActiveWorkspaceView('dialogue');
      if (dom.chatInput) dom.chatInput.focus();
    });
    bind('backToOverviewBtn', function () { setActiveWorkspaceView('overview'); });
    bind('navSensorsBtn', function () { setActiveWorkspaceView('sensors'); });
    bind('navActivityBtn', function () { setActiveWorkspaceView('activity'); });
    bind('ovViewLogsBtn', function () { setActiveWorkspaceView('activity'); });
    bind('navDirectoryBtn', function () { setActiveWorkspaceView('directory'); });
    bind('navScenesBtn', function () { setActiveWorkspaceView('scenes'); });
    bind('ovViewRobotBtn', function () { setActiveWorkspaceView('robotics'); });
    bind('ovControlRobotBtn', function () { setActiveWorkspaceView('robotics'); });
    async function handleToggleMicClick() {
      if (store.getState().estopLocked) {
        showToast('Khóa dừng khẩn cấp E-STOP đang bật — hãy mở khóa trước khi bật Micro.');
        return;
      }
      const res = await fsm.toggleListening();
      if (res && res.listening) {
        const modeTxt = res.backend === 'VAD_SERVER' ? 'Nhận diện máy chủ' : 'Trình duyệt';
        pushOverviewActivity('Âm thanh', 'Đã bật Micro lắng nghe trực tiếp (' + modeTxt + ')', 'safe');
        showToast('Đã bật Micro — Lumi đang lắng nghe yêu cầu của bạn.');
      } else if (res && res.state === 'PAUSED_MANUAL') {
        pushOverviewActivity('Âm thanh', 'Đã tắt Micro tạm dừng lắng nghe', 'warn');
        showToast('Đã tắt Micro. Nhấn "Bật Micro" bất cứ lúc nào để khởi động lại.');
      }
    }

    bind('composerMicToggleBtn', handleToggleMicClick);
    bind('sidebarMicToggleBtn', handleToggleMicClick);
    if (dom.fsmBadge) {
      dom.fsmBadge.addEventListener('click', handleToggleMicClick);
      dom.fsmBadge.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          handleToggleMicClick();
        }
      });
    }

    // Focused single-section subtab switcher (shows ONLY selected section, hides all others)
    function activateSectionSubtab(groupName, tabKey, persist) {
      const tabBar = document.querySelector('[data-subtab-group="' + groupName + '"]');
      const paneWrap = document.querySelector('[data-subpane-group="' + groupName + '"]');
      if (!tabBar || !paneWrap) return;
      const tabs = Array.prototype.slice.call(tabBar.querySelectorAll('[data-subtab]'));
      const panes = Array.prototype.slice.call(paneWrap.querySelectorAll('[data-subpane]'));
      const valid = panes.some(function (p) { return p.getAttribute('data-subpane') === tabKey; });
      const chosen = valid ? tabKey : (tabs[0] ? tabs[0].getAttribute('data-subtab') : '');
      if (!chosen) return;

      tabs.forEach(function (btn) {
        const on = btn.getAttribute('data-subtab') === chosen;
        btn.classList.toggle('is-active', on);
        btn.setAttribute('aria-selected', on ? 'true' : 'false');
        btn.setAttribute('tabindex', on ? '0' : '-1');
      });
      panes.forEach(function (pane) {
        pane.hidden = pane.getAttribute('data-subpane') !== chosen;
      });
      if (persist !== false) {
        safeStorageSet(sessionStorage, 'lumi_subtab_' + groupName, chosen);
        if (groupName === 'overview') {
          if (chosen === 'status') {
            renderOverviewTasksAndLogs();
            refreshOverviewTelemetry();
          }
          if (chosen === 'signature') refreshSignaturePanel();
          if (chosen === 'research') refreshResearchLabPanel();
        } else if (groupName === 'robotics') {
          if (roboticsStudio && typeof roboticsStudio.refreshSim3dNow === 'function') {
            roboticsStudio.refreshSim3dNow();
          }
        } else if (groupName === 'sensors') {
          if (sensorsHub && typeof sensorsHub.refreshSensorsNow === 'function') {
            sensorsHub.refreshSensorsNow();
          }
        } else if (groupName === 'activity') {
          if (sensorsHub && typeof sensorsHub.refreshActivityNow === 'function') {
            sensorsHub.refreshActivityNow();
          }
        } else if (groupName === 'scenes') {
          if (sceneManager && typeof sceneManager.renderStudio === 'function') {
            sceneManager.renderStudio();
          }
        }
      }
    }

    function wireSectionSubtabs() {
      document.querySelectorAll('[data-subtab-group]').forEach(function (tabBar) {
        const groupName = tabBar.getAttribute('data-subtab-group');
        const tabs = Array.prototype.slice.call(tabBar.querySelectorAll('[data-subtab]'));
        if (!groupName || !tabs.length) return;

        tabs.forEach(function (btn, idx) {
          btn.addEventListener('click', function () {
            activateSectionSubtab(groupName, btn.getAttribute('data-subtab'), true);
          });
          btn.addEventListener('keydown', function (e) {
            let nextIdx = -1;
            if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
            else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
            else if (e.key === 'Home') nextIdx = 0;
            else if (e.key === 'End') nextIdx = tabs.length - 1;
            if (nextIdx >= 0) {
              e.preventDefault();
              tabs[nextIdx].focus();
              activateSectionSubtab(groupName, tabs[nextIdx].getAttribute('data-subtab'), true);
            }
          });
        });

        const savedTab = safeStorageGet(sessionStorage, 'lumi_subtab_' + groupName, '');
        activateSectionSubtab(groupName, savedTab || tabs[0].getAttribute('data-subtab'), false);
      });
    }

    wireSectionSubtabs();
    wireSignatureStudio();
    wireResearchLab();

    // Clicking any top mode tab switches smoothly into Dialogue view
    (dom.modeButtons || []).forEach(function (btn) {
      btn.addEventListener('click', function () {
        setActiveWorkspaceView('dialogue');
      });
    });

    updateOverviewClock();
    if (!overviewClockTimer) overviewClockTimer = setInterval(updateOverviewClock, 1000);
    refreshOverviewTelemetry();
    if (!overviewStatsTimer) overviewStatsTimer = setInterval(refreshOverviewTelemetry, 5000);
  }

  async function bootApp() {
    store.subscribe(function (state, reason) {
      renderTopAndComposer(state);
      if (reason === 'turn_added' || reason === 'session_reset' || reason === 'lang' || reason === 'lang_auto') {
        renderChatStream(state);
      }
      if (!IS_KIOSK && reason === 'turn_added') {
        const turns = state.turns || [];
        const latest = turns[turns.length - 1];
        if (latest && latest.role === 'user') {
          pushOverviewActivity('Hội thoại', 'Người dùng: ' + String(latest.text || '').slice(0, 72), 'warn');
        } else if (latest && latest.role === 'bot') {
          pushOverviewActivity('Phản hồi AI', 'Lumi đã trả lời (' + (formatSourceLabel(latest.source) || 'Trợ lý Lumi') + ')', 'safe');
        }
      }
    });

    if (window.LumiScenes && typeof window.LumiScenes.createSceneManager === 'function') {
      sceneManager = window.LumiScenes.createSceneManager({
        apiJson: apiJson,
        showToast: showToast,
        setActiveWorkspaceView: setActiveWorkspaceView,
        adminHeaders: adminHeaders,
        isKiosk: IS_KIOSK,
        onThemeApplied: function (info) {
          applyThemeAndContrast(info.theme, info.contrast, { fromSceneManager: true });
          if (IS_KIOSK && window.parent && window.parent !== window) {
            try {
              window.parent.postMessage({
                type: 'LUMI_SCENE_SYNC',
                theme: info.theme,
                sceneId: info.scene && info.scene.id,
                contrast: info.contrast
              }, window.location.origin);
            } catch (_e) {}
          }
        },
        onServerSynced: function () {
          if (roboticsStudio && typeof roboticsStudio.refreshSim3dNow === 'function') {
            roboticsStudio.refreshSim3dNow();
          }
        }
      });
      sceneManager.start();
    } else {
      applyThemeAndContrast(store.getState().theme, store.getState().contrast);
    }
    fsm.applyTuning({
      vocal_clarity_boost: voicePrefs.clarityBoost,
      music_guard_enabled: acousticPrefs.musicGuard,
      require_wake_word_during_music: acousticPrefs.wakeDuringMusic,
      mic_auto_gain_control: acousticPrefs.autoGainControl,
      mic_device_id: acousticPrefs.micDeviceId
    });
    wireEvents();
    wireExecutiveDashboard();
    if (!IS_KIOSK && window.LumiRoboticsStudio && typeof window.LumiRoboticsStudio.createStudio === 'function') {
      roboticsStudio = window.LumiRoboticsStudio.createStudio({
        apiJson: apiJson,
        showToast: showToast,
        setActiveWorkspaceView: setActiveWorkspaceView,
        openConfigModal: openConfigModal,
        openDrawer: openDrawer,
        triggerEstop: triggerEstop,
        applyThemeAndContrast: applyThemeAndContrast,
        sceneManager: sceneManager,
        submitManualText: function (prompt) {
          submitManualText(prompt);
        },
        switchLang: function (lang) {
          store.setState({ activeLang: lang }, 'lang');
          safeStorageSet(localStorage, 'lumi_lang', lang);
          fsm.setLanguage(lang);
          renderI18n();
        },
        onSystemStats: applySystemStatsData,
        onActivityInit: function (items) {
          if (!Array.isArray(items) || !items.length) return;
          overviewActivityLog.length = 0;
          items.slice(0, 12).forEach(function (it) {
            overviewActivityLog.push({
              time: it.time_str || formatNowTimeSec(),
              category: it.category || 'Hệ thống',
              content: it.message || '',
              state: it.status === 'danger' ? 'danger' : (it.status === 'warn' ? 'warn' : 'safe')
            });
          });
          renderOverviewTasksAndLogs();
        },
        onActivityItem: function (it) {
          if (!it) return;
          const st = it.status === 'danger' ? 'danger' : (it.status === 'warn' ? 'warn' : 'safe');
          pushOverviewActivity(it.category || 'Hệ thống', it.message || '', st);
        },
        onReminderDue: function (rem) {
          if (!rem) return;
          const lbl = String(rem.label || 'Hẹn giờ');
          const alertText = String(rem.spoken_alert || ('Đến giờ rồi bạn ơi! Nhắc nhở: ' + lbl + '.'));
          showToast('NHẮC NHỞ: ' + lbl);
          pushOverviewActivity('Hẹn giờ', 'Đến giờ nhắc nhở: ' + lbl, 'warn');
          if (fsm && typeof fsm.speakSegments === 'function') {
            try {
              const rLang = String(rem.lang || store.getState().activeLang || 'vi').slice(0, 2);
              fsm.speakSegments(
                [{ text: alertText, lang: rLang, pause_after_ms: 0 }],
                { lang: rLang, gender: voicePrefs.gender || 'nu', style: voicePrefs.style || '' }
              );
            } catch (_e) {}
          }
        },
        getFsmState: function () { return fsm.state; }
      });
      roboticsStudio.start();
    } else if (window.LumiIcons && typeof window.LumiIcons.hydrateIcons === 'function') {
      window.LumiIcons.hydrateIcons(document);
    }
    if (!IS_KIOSK && window.LumiSensorsHub && typeof window.LumiSensorsHub.createSensorsHub === 'function') {
      sensorsHub = window.LumiSensorsHub.createSensorsHub({
        apiJson: apiJson,
        showToast: showToast,
        setActiveWorkspaceView: setActiveWorkspaceView,
        submitManualText: submitManualText,
        loadSessionHistory: loadSessionHistory,
        restoreSessionItem: function (item) {
          saveCurrentSessionToHistory();
          store.setState({
            sessionId: item.sessionId,
            activeLang: item.lang || 'vi',
            activeMode: item.mode || 'qa',
            turns: Array.isArray(item.turns) ? item.turns : [],
            userScrolledUp: false,
            hasUnreadReply: false
          }, 'turn_added');
          fsm.setSessionId(item.sessionId);
          renderI18n();
          setActiveWorkspaceView('dialogue');
        },
        clearSavedSessions: function () {
          localStorage.removeItem(HISTORY_KEY);
          renderSidebarHistory();
        },
        getFsm: function () { return fsm; },
        getActiveLang: function () { return store.getState().activeLang || 'vi'; }
      });
      sensorsHub.start();
    }
    const reqView = qs.get('view');
    const validViews = ['overview', 'dialogue', 'robotics', 'sensors', 'activity', 'directory', 'scenes'];
    const initialView = IS_KIOSK
      ? 'dialogue'
      : (validViews.indexOf(reqView) !== -1 ? reqView : 'overview');
    setActiveWorkspaceView(initialView);
    const reqModal = !IS_KIOSK ? qs.get('modal') : null;
    if (reqModal && ['tuning', 'audio', 'providers', 'training', 'configs', 'diagnostics'].indexOf(reqModal) !== -1) {
      setTimeout(function () { openConfigModal(reqModal); }, 120);
    }
    pushOverviewActivity('Hệ thống', 'Khởi chạy bảng điều khiển Robot LUMI OS v10.0.0 thành công', 'safe');
    syncAcousticButtons();
    renderI18n();
    renderSidebarHistory();
    if (!IS_KIOSK) {
      pollSidebarRobotStatus();
      if (!sidebarSim3dTimer) {
        sidebarSim3dTimer = setInterval(pollSidebarRobotStatus, 4500);
      }
    }
    if (!IS_AUTONOMOUS) {
      fsm.setState('PAUSED_MANUAL');
    }
    renderTopAndComposer(store.getState());

    // Non-blocking real weather probe (Morning spec 4.3: HIDE weather completely when offline; never block boot!)
    apiJson('/api/weather').then(function (weatherRes) {
      if (weatherRes && weatherRes.ok && dom.stripWeatherItem && dom.stripWeatherVal) {
        const w = weatherRes.data || {};
        if (w.success && w.temp_c !== null && w.temp_c !== undefined) {
          dom.stripWeatherVal.textContent = w.temp_c + ' C - ' + (w.condition || 'Hà Nội');
          dom.stripWeatherItem.hidden = false;
        } else {
          dom.stripWeatherItem.hidden = true;
        }
      }
    }).catch(function () {});

    // Fetch live tuning, hardware capabilities & campus directory (fast local calls)
    try {
      const [tuneRes, capRes] = await Promise.all([
        apiJson('/api/config/tuning'),
        apiJson('/api/system/capabilities'),
        loadNavDestinations()
      ]);
      if (tuneRes.ok && tuneRes.data.tuning) {
        const srv = tuneRes.data.tuning;
        if (localStorage.getItem('lumi_music_guard') === null && srv.music_guard_enabled !== undefined) {
          acousticPrefs.musicGuard = Boolean(srv.music_guard_enabled);
        }
        if (localStorage.getItem('lumi_wake_during_music') === null && srv.require_wake_word_during_music !== undefined) {
          acousticPrefs.wakeDuringMusic = Boolean(srv.require_wake_word_during_music);
        }
        if (localStorage.getItem('lumi_mic_agc') === null && srv.mic_auto_gain_control !== undefined) {
          acousticPrefs.autoGainControl = Boolean(srv.mic_auto_gain_control);
        }
        if (localStorage.getItem('lumi_ai_persona_style') === null && srv.ai_persona_style) {
          aiPersonaStyle = String(srv.ai_persona_style).trim().toLowerCase();
        }
        const mergedTuning = Object.assign({}, srv, {
          vocal_clarity_boost: voicePrefs.clarityBoost,
          music_guard_enabled: acousticPrefs.musicGuard,
          require_wake_word_during_music: acousticPrefs.wakeDuringMusic,
          mic_auto_gain_control: acousticPrefs.autoGainControl,
          mic_device_id: acousticPrefs.micDeviceId
        });
        if (localStorage.getItem('lumi_voice_volume')) {
          mergedTuning.tts_volume_pct = voicePrefs.volumePct;
        }
        if (localStorage.getItem('lumi_voice_speed')) {
          mergedTuning.tts_speaking_rate = voicePrefs.speed;
        }
        fsm.applyTuning(mergedTuning);
        syncAcousticButtons();
        store.setState({ tuning: mergedTuning }, 'tuning');
      }
      if (dom.stripCampusVal && navDestinations.length) {
        dom.stripCampusVal.textContent = navDestinations.length + ' phòng ban HPC';
      }
      // Capability-driven progressive disclosure (V9 Master P361 & P807)
      if (!IS_KIOSK) {
        const caps = (capRes && capRes.ok && capRes.data.capabilities) || {};
        syncAiProviderBadges(caps);
        renderOverviewTasksAndLogs();
        if ((caps.cloud_llm && caps.cloud_llm.ready) || (caps.local_llm && caps.local_llm.ready)) {
          pushOverviewActivity('Mô hình AI', 'Đã kết nối trực tuyến ' + formatActiveModelName(caps), 'safe');
        }
        const hasVision = Boolean(caps.cloud_llm && caps.cloud_llm.ready) || Boolean(caps.local_llm && caps.local_llm.ready);
        const hasCamApi = Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
        if (dom.attachBtn) dom.attachBtn.hidden = !hasVision;
        let hasCam = Boolean(caps.camera && caps.camera.ready);
        if (!hasCam && navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {
          try {
            const devs = await navigator.mediaDevices.enumerateDevices();
            hasCam = devs.some(function (d) { return d.kind === 'videoinput'; });
          } catch (_e) {}
        }
        if (dom.cameraToggleBtn) dom.cameraToggleBtn.hidden = !(hasCamApi || (hasCam && hasVision));
      }
    } catch (_e) {}

    // Start backend session & enter Zero-Touch LISTENING immediately (0 clicks)
    apiJson('/api/session/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: store.getState().sessionId, mode: IS_KIOSK ? 'kiosk' : '1on1' })
    }).catch(function () {});

    if (IS_AUTONOMOUS) {
      await fsm.boot();
    } else {
      fsm.setState('PAUSED_MANUAL');
    }

    if (!IS_KIOSK) {
      const reqAdminTab = (qs.get('admin') || '').trim().toLowerCase();
      if (['tuning', 'audio', 'providers', 'training', 'configs', 'diagnostics'].indexOf(reqAdminTab) !== -1) {
        openConfigModal(reqAdminTab);
      }
    }
  }

  window.LumiApp = {
    store: store,
    fsm: fsm,
    openConfigModal: openConfigModal,
    resetSession: resetSession
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootApp);
  } else {
    bootApp();
  }
})();
