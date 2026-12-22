/* ============================================================================
   web/assets/js/lumi-studio-app.js
   Robot LUMI Studio Engine — Unified Live Backend Integration (Strict CSP):
   - Preserves 100% of user's Studio UX: Light Glass Hero + Living Orb,
     Diagonal FLIP Live Voice Theater, Frameless Dual Optical Camera (Even-Odd
     Clip + Cubic-Bezier Seam Split), Left History Drawer, Right Robot Drawer.
   - Wired to real Robot LUMI backend APIs:
     /api/chat/stream (SSE + AbortController), /api/vision/chat (DataURL),
     /api/tts (Server audio + speechSynthesis fallback), /api/events/stream,
     /api/system/offline_status, /api/robot/estop, /api/robot/estop/unlock,
     /api/robot/move, /api/session/reset, /api/feedback, /api/handoff.
   ============================================================================ */
(function () {
  'use strict';

  /* 1. BỘ GIẢI PHƯƠNG TRÌNH CUBIC-BEZIER(0.16, 1, 0.3, 1) KHÓA 1:1 HẠT & CAMERA */
  function createCubicBezier(p1x, p1y, p2x, p2y) {
    const cx = 3 * p1x;
    const bx = 3 * (p2x - p1x) - cx;
    const ax = 1 - cx - bx;
    const cy = 3 * p1y;
    const by = 3 * (p2y - p1y) - cy;
    const ay = 1 - cy - by;

    function sampleX(t) { return ((ax * t + bx) * t + cx) * t; }
    function sampleY(t) { return ((ay * t + by) * t + cy) * t; }
    function sampleDerivX(t) { return (3 * ax * t + 2 * bx) * t + cx; }

    function solveX(x) {
      let t2 = x;
      for (let i = 0; i < 8; i++) {
        const x2 = sampleX(t2) - x;
        if (Math.abs(x2) < 1e-6) return t2;
        const d2 = sampleDerivX(t2);
        if (Math.abs(d2) < 1e-6) break;
        t2 -= x2 / d2;
      }
      return t2;
    }

    return function (x) {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      return sampleY(solveX(x));
    };
  }

  const easeSplit = createCubicBezier(0.16, 1, 0.3, 1);
  const easeClose = createCubicBezier(0.32, 0, 0.2, 1);

  /* 2. THAM CHIẾU DOM CHUẨN XÁC THEO HỒ SƠ LUMI STUDIO */
  const body = document.body;
  const canvas = document.getElementById('particleCanvas');
  const ctx = canvas ? canvas.getContext('2d') : null;

  const btnNewSession = document.getElementById('btnNewSession');
  const topbarStatusDot = document.getElementById('topbarStatusDot');
  const topbarStatusText = document.getElementById('topbarStatusText');
  const btnOpenDualCam = document.getElementById('btnOpenDualCam');
  const btnOpenRobotDrawer = document.getElementById('btnOpenRobotDrawer');
  const studioLangSelect = document.getElementById('studioLangSelect');
  const estopBtn = document.getElementById('estopBtn');

  const heroEmptyState = document.getElementById('heroEmptyState');
  const orbMainTrigger = document.getElementById('orbMainTrigger');
  const orbGreeting = document.getElementById('orbGreeting');
  const orbSubtitle = document.getElementById('orbSubtitle');
  const chatMessagesStream = document.getElementById('chatMessagesStream');
  const chatErrorBanner = document.getElementById('chatErrorBanner');
  const chatErrorText = document.getElementById('chatErrorText');
  const btnRetryLast = document.getElementById('btnRetryLast');

  const orbComposerForm = document.getElementById('orbComposerForm');
  const orbComposerInput = document.getElementById('orbComposerInput');
  const orbSendBtn = document.getElementById('orbSendBtn');
  const orbSendArrowSvg = document.getElementById('orbSendArrowSvg');
  const orbStopSquare = document.getElementById('orbStopSquare');
  const lumiMiniOrbBtn = document.getElementById('lumiMiniOrbBtn');
  const voiceWaveform = document.getElementById('voiceWaveform');
  const waveBars = voiceWaveform ? Array.from(voiceWaveform.querySelectorAll('.wave-bar')) : [];

  const uploadPreviewRow = document.getElementById('uploadPreviewRow');
  const uploadPreviewImg = document.getElementById('uploadPreviewImg');
  const uploadPreviewMeta = document.getElementById('uploadPreviewMeta');
  const btnRemoveUpload = document.getElementById('btnRemoveUpload');
  const imageFileInput = document.getElementById('imageFileInput');

  const chatMp3HomeSlot = document.getElementById('chatMp3HomeSlot');
  const liveVoiceMp3Slot = document.getElementById('liveVoiceMp3Slot');
  const chatMp3Bar = document.getElementById('chatMp3Bar');
  const chatMp3EqSpans = document.querySelectorAll('#chatMp3Eq span');
  const chatMp3Badge = document.getElementById('chatMp3Badge');
  const chatMp3Title = document.getElementById('chatMp3Title');
  const chatMp3Time = document.getElementById('chatMp3Time');
  const chatMp3LyricViewport = document.getElementById('chatMp3LyricViewport');
  const chatMp3LyricText = document.getElementById('chatMp3LyricText');
  const btnChatMp3Toggle = document.getElementById('btnChatMp3Toggle');
  const btnChatMp3Next = document.getElementById('btnChatMp3Next');
  const btnChatMp3Close = document.getElementById('btnChatMp3Close');
  const chatMp3ProgressTrack = document.getElementById('chatMp3ProgressTrack');
  const chatMp3ProgressFill = document.getElementById('chatMp3ProgressFill');

  const btnToggleVoice = document.getElementById('btnToggleVoice');
  const btnAttachImage = document.getElementById('btnAttachImage');
  const btnModeTrigger = document.getElementById('btnModeTrigger');
  const activeModelLabel = document.getElementById('activeModelLabel');
  const modePopover = document.getElementById('modePopover');

  // Camera Kép
  const camWorkspace = document.getElementById('camWorkspace');
  const camStage = document.getElementById('camStage');
  const camUnit1 = document.getElementById('camUnit1');
  const camUnit2 = document.getElementById('camUnit2');
  const video1 = document.getElementById('video1');
  const video2 = document.getElementById('video2');
  const simCanvas1 = document.getElementById('simCanvas1');
  const simCanvas2 = document.getElementById('simCanvas2');
  const simCtx1 = simCanvas1 ? simCanvas1.getContext('2d') : null;
  const simCtx2 = simCanvas2 ? simCanvas2.getContext('2d') : null;
  const timecodeCam1 = document.getElementById('timecodeCam1');
  const timecodeCam2 = document.getElementById('timecodeCam2');
  const specPrimary = document.getElementById('specPrimary');
  const simNotice1 = document.getElementById('simNotice1');
  const cam2Subtitle = document.getElementById('cam2Subtitle');
  const alignmentLayer = document.getElementById('alignmentLayer');
  const flash1 = document.getElementById('flash1');
  const flash2 = document.getElementById('flash2');
  const btnToggleGrid = document.getElementById('btnToggleGrid');
  const btnCaptureFrame = document.getElementById('btnCaptureFrame');
  const btnAskVision = document.getElementById('btnAskVision');
  const btnCloseCam = document.getElementById('btnCloseCam');

  // Giao diện Thoại AI Trực Tiếp (Bay chéo lên nổi)
  const liveVoiceOverlay = document.getElementById('liveVoiceOverlay');
  const voiceOrbSlot = document.getElementById('voiceOrbSlot');
  const voiceOrbCarrier = document.getElementById('voiceOrbCarrier');
  const btnFloatingVoiceOrb = document.getElementById('btnFloatingVoiceOrb');
  const voiceTopDot = document.getElementById('voiceTopDot');
  const voiceStageBrandLabel = document.getElementById('voiceStageBrandLabel');
  const voiceSessionTimer = document.getElementById('voiceSessionTimer');
  const voiceTurnStateLabel = document.getElementById('voiceTurnStateLabel');
  const voiceUserLastLine = document.getElementById('voiceUserLastLine');
  const voiceLiveTranscript = document.getElementById('voiceLiveTranscript');
  const liveVoiceLangSelect = document.getElementById('liveVoiceLangSelect');
  const liveVoiceModeSelect = document.getElementById('liveVoiceModeSelect');
  const liveVoiceSpeakerPill = document.getElementById('liveVoiceSpeakerPill');
  const liveVoiceSpeakerSelect = document.getElementById('liveVoiceSpeakerSelect');
  const liveVoiceMicSelect = document.getElementById('liveVoiceMicSelect');
  const liveVoiceEqBars = document.querySelectorAll('#liveVoiceEqBars span');
  const liveVoicePromptStrip = document.getElementById('liveVoicePromptStrip');
  const liveVoiceVisionPip = document.getElementById('liveVoiceVisionPip');
  const liveVoicePipDragBar = document.getElementById('liveVoicePipDragBar');
  const liveVoiceCamVideo = document.getElementById('liveVoiceCamVideo');
  const liveVoiceCamSim = document.getElementById('liveVoiceCamSim');
  const liveVoiceCamSimCtx = liveVoiceCamSim ? liveVoiceCamSim.getContext('2d') : null;
  const liveVoicePipBadge = document.getElementById('liveVoicePipBadge');
  const liveVoicePipSizeLabel = document.getElementById('liveVoicePipSizeLabel');
  const btnLiveVisionSizeCycle = document.getElementById('btnLiveVisionSizeCycle');
  const livePipResizeSw = document.getElementById('livePipResizeSw');
  const livePipResizeSe = document.getElementById('livePipResizeSe');
  const btnLiveVisionSnapAsk = document.getElementById('btnLiveVisionSnapAsk');
  const btnLiveVisionClose = document.getElementById('btnLiveVisionClose');
  const liveVoiceMediaBar = document.getElementById('liveVoiceMediaBar');
  const liveVoiceMediaTitle = document.getElementById('liveVoiceMediaTitle');
  const btnLiveMediaToggle = document.getElementById('btnLiveMediaToggle');
  const btnLiveMediaNext = document.getElementById('btnLiveMediaNext');
  const btnLiveMediaClose = document.getElementById('btnLiveMediaClose');
  const liveVoicePronCard = document.getElementById('liveVoicePronCard');
  const liveVoicePronScore = document.getElementById('liveVoicePronScore');
  const liveVoicePronDetail = document.getElementById('liveVoicePronDetail');
  const liveVoiceQuickForm = document.getElementById('liveVoiceQuickForm');
  const liveVoiceQuickInput = document.getElementById('liveVoiceQuickInput');
  const btnVoiceMicMute = document.getElementById('btnVoiceMicMute');
  const btnVoiceSpeakerToggle = document.getElementById('btnVoiceSpeakerToggle');
  const btnVoiceSwitchCam = document.getElementById('btnVoiceSwitchCam');
  const btnVoiceScreenShare = document.getElementById('btnVoiceScreenShare');
  const btnVoiceQuickTextToggle = document.getElementById('btnVoiceQuickTextToggle');
  const btnEndLiveVoice = document.getElementById('btnEndLiveVoice');

  // Ngăn kéo Lịch sử Hội thoại & Cuộc trò chuyện mới
  const historyDrawerBackdrop = document.getElementById('historyDrawerBackdrop');
  const btnCloseHistoryDrawer = document.getElementById('btnCloseHistoryDrawer');
  const btnToggleHistorySearch = document.getElementById('btnToggleHistorySearch');
  const btnToggleMultiSelect = document.getElementById('btnToggleMultiSelect');
  const historySearchWrap = document.getElementById('historySearchWrap');
  const btnCreateNewChat = document.getElementById('btnCreateNewChat');
  const historySearchInput = document.getElementById('historySearchInput');
  const btnClearHistorySearch = document.getElementById('btnClearHistorySearch');
  const historyBulkBar = document.getElementById('historyBulkBar');
  const historyBulkCount = document.getElementById('historyBulkCount');
  const btnBulkSelectAll = document.getElementById('btnBulkSelectAll');
  const btnBulkDeleteSelected = document.getElementById('btnBulkDeleteSelected');
  const btnBulkCancel = document.getElementById('btnBulkCancel');
  const historyListContainer = document.getElementById('historyListContainer');
  const historyCountPill = document.getElementById('historyCountPill');
  const btnClearAllHistory = document.getElementById('btnClearAllHistory');
  const historyRowMenu = document.getElementById('historyRowMenu');
  const btnRowMenuPin = document.getElementById('btnRowMenuPin');
  const btnRowMenuRename = document.getElementById('btnRowMenuRename');
  const btnRowMenuExportMd = document.getElementById('btnRowMenuExportMd');
  const btnRowMenuExportTxt = document.getElementById('btnRowMenuExportTxt');
  const btnRowMenuDelete = document.getElementById('btnRowMenuDelete');
  const historyConfirmBackdrop = document.getElementById('historyConfirmBackdrop');
  const historyConfirmDesc = document.getElementById('historyConfirmDesc');
  const btnCancelClearAll = document.getElementById('btnCancelClearAll');
  const btnConfirmClearAll = document.getElementById('btnConfirmClearAll');
  const btnSidebarQuickSettings = document.getElementById('btnSidebarQuickSettings');
  const sidebarQuickSettingsPopover = document.getElementById('sidebarQuickSettingsPopover');
  const btnCloseQuickSettings = document.getElementById('btnCloseQuickSettings');
  const qsSpeakerToggle = document.getElementById('qsSpeakerToggle');
  const qsLangSelect = document.getElementById('qsLangSelect');
  const qsTtsRate = document.getElementById('qsTtsRate');
  const qsTtsRateVal = document.getElementById('qsTtsRateVal');
  const qsMicSelect = document.getElementById('qsMicSelect');
  const btnQuickOpenFullSettings = document.getElementById('btnQuickOpenFullSettings');

  // Ngăn kéo Robot
  const robotDrawerBackdrop = document.getElementById('robotDrawerBackdrop');
  const btnCloseRobotDrawer = document.getElementById('btnCloseRobotDrawer');
  const telCpuVal = document.getElementById('telCpuVal');
  const telRamVal = document.getElementById('telRamVal');
  const telNetVal = document.getElementById('telNetVal');
  const btnFeedbackUp = document.getElementById('btnFeedbackUp');
  const btnFeedbackDown = document.getElementById('btnFeedbackDown');
  const btnRequestHandoff = document.getElementById('btnRequestHandoff');

  // Hộp thoại Cài đặt AI & Hệ thống (5 mục: Tổng quan, Nhà cung cấp, TTS, Nhân cách, RAG)
  const btnOpenSettings = document.getElementById('btnOpenSettings');
  const settingsDrawerBackdrop = document.getElementById('settingsDrawerBackdrop');
  const btnCloseSettingsDrawer = document.getElementById('btnCloseSettingsDrawer');
  const btnRefreshOverview = document.getElementById('btnRefreshOverview');
  const ovStatusVal = document.getElementById('ovStatusVal');
  const ovStatusSub = document.getElementById('ovStatusSub');
  const ovModelVal = document.getElementById('ovModelVal');
  const ovModelSub = document.getElementById('ovModelSub');
  const ovConnVal = document.getElementById('ovConnVal');
  const ovConnSub = document.getElementById('ovConnSub');
  const ovConnList = document.getElementById('ovConnList');
  const cfgProviderPresetSelect = document.getElementById('cfgProviderPresetSelect');
  const cfgAiProvider = document.getElementById('cfgAiProvider');
  const cfgProviderKeyStatus = document.getElementById('cfgProviderKeyStatus');
  const cfgDefaultModelSelect = document.getElementById('cfgDefaultModelSelect');
  const cfgDefaultModel = document.getElementById('cfgDefaultModel');
  const cfgApiKeyFieldWrap = document.getElementById('cfgApiKeyFieldWrap');
  const cfgAiApiKey = document.getElementById('cfgAiApiKey');
  const btnToggleApiKeyVis = document.getElementById('btnToggleApiKeyVis');
  const cfgBaseUrlFieldWrap = document.getElementById('cfgBaseUrlFieldWrap');
  const cfgAiBaseUrlSelect = document.getElementById('cfgAiBaseUrlSelect');
  const cfgAiBaseUrl = document.getElementById('cfgAiBaseUrl');
  const cfgFailoverPreset = document.getElementById('cfgFailoverPreset');
  const cfgFailoverOrder = document.getElementById('cfgFailoverOrder');
  const cfgVisionModelSelect = document.getElementById('cfgVisionModelSelect');
  const cfgVisionModel = document.getElementById('cfgVisionModel');
  const cfgThinkingLevel = document.getElementById('cfgThinkingLevel');
  const cfgLocalFallbackModelSelect = document.getElementById('cfgLocalFallbackModelSelect');
  const cfgLocalFallbackModel = document.getElementById('cfgLocalFallbackModel');
  const cfgDailyCloudLimit = document.getElementById('cfgDailyCloudLimit');
  const btnTestAiProvider = document.getElementById('btnTestAiProvider');
  const btnSaveProviders = document.getElementById('btnSaveProviders');
  const providerTestResult = document.getElementById('providerTestResult');
  const cfgTtsPresetSelect = document.getElementById('cfgTtsPresetSelect');
  const cfgTtsSampleSelect = document.getElementById('cfgTtsSampleSelect');
  const cfgTtsKeyBadge = document.getElementById('cfgTtsKeyBadge');
  const cfgTtsProvider = document.getElementById('cfgTtsProvider');
  const cfgTtsLang = document.getElementById('cfgTtsLang');
  const cfgTtsGender = document.getElementById('cfgTtsGender');
  const cfgTtsVoiceStyle = document.getElementById('cfgTtsVoiceStyle');
  const cfgTtsApiKeyRow = document.getElementById('cfgTtsApiKeyRow');
  const cfgTtsApiKeyLabel = document.getElementById('cfgTtsApiKeyLabel');
  const cfgTtsApiKey = document.getElementById('cfgTtsApiKey');
  const cfgTtsRate = document.getElementById('cfgTtsRate');
  const cfgTtsRateVal = document.getElementById('cfgTtsRateVal');
  const cfgTtsPitch = document.getElementById('cfgTtsPitch');
  const cfgTtsPitchVal = document.getElementById('cfgTtsPitchVal');
  const cfgTtsVolume = document.getElementById('cfgTtsVolume');
  const cfgTtsVolumeVal = document.getElementById('cfgTtsVolumeVal');
  const cfgListenMode = document.getElementById('cfgListenMode');
  const cfgMusicGuard = document.getElementById('cfgMusicGuard');
  const cfgTtsPreviewText = document.getElementById('cfgTtsPreviewText');
  const btnPreviewTts = document.getElementById('btnPreviewTts');
  const btnStopPreviewTts = document.getElementById('btnStopPreviewTts');
  const ttsPreviewStatus = document.getElementById('ttsPreviewStatus');
  const cfgPersonaPresetSelect = document.getElementById('cfgPersonaPresetSelect');
  const cfgPersonaNameSelect = document.getElementById('cfgPersonaNameSelect');
  const cfgPersonaName = document.getElementById('cfgPersonaName');
  const cfgPersonaPronounsSelect = document.getElementById('cfgPersonaPronounsSelect');
  const cfgPersonaPronouns = document.getElementById('cfgPersonaPronouns');
  const cfgPersonaRoleSelect = document.getElementById('cfgPersonaRoleSelect');
  const cfgPersonaRole = document.getElementById('cfgPersonaRole');
  const cfgPersonaTraits = document.getElementById('cfgPersonaTraits');
  const cfgPersonaStyle = document.getElementById('cfgPersonaStyle');
  const cfgHistoryTurns = document.getElementById('cfgHistoryTurns');
  const cfgPrivacySec = document.getElementById('cfgPrivacySec');
  const personaPreviewBox = document.getElementById('personaPreviewBox');
  const btnRefreshRag = document.getElementById('btnRefreshRag');
  const btnRagReindex = document.getElementById('btnRagReindex');
  const ragVectorDbVal = document.getElementById('ragVectorDbVal');
  const ragVectorDbSub = document.getElementById('ragVectorDbSub');
  const ragEmbedVal = document.getElementById('ragEmbedVal');
  const ragEmbedSub = document.getElementById('ragEmbedSub');
  const ragCorpusVal = document.getElementById('ragCorpusVal');
  const ragCorpusSub = document.getElementById('ragCorpusSub');
  const cfgRagPresetSelect = document.getElementById('cfgRagPresetSelect');
  const cfgKbThreshold = document.getElementById('cfgKbThreshold');
  const ragSearchAlpha = document.getElementById('ragSearchAlpha');
  const ragSearchAlphaVal = document.getElementById('ragSearchAlphaVal');
  const ragSearchQuery = document.getElementById('ragSearchQuery');
  const btnRagSearch = document.getElementById('btnRagSearch');
  const ragSearchResults = document.getElementById('ragSearchResults');
  const ragFileInput = document.getElementById('ragFileInput');
  const btnRagUploadFile = document.getElementById('btnRagUploadFile');
  const ragDocTitle = document.getElementById('ragDocTitle');
  const ragDocLang = document.getElementById('ragDocLang');
  const ragDocCategory = document.getElementById('ragDocCategory');
  const ragDocContent = document.getElementById('ragDocContent');
  const btnRagIngest = document.getElementById('btnRagIngest');
  const ragDocList = document.getElementById('ragDocList');
  const trainQuestionInput = document.getElementById('trainQuestionInput');
  const trainAnswerInput = document.getElementById('trainAnswerInput');
  const btnAddTrainingQa = document.getElementById('btnAddTrainingQa');
  const trainQaList = document.getElementById('trainQaList');
  const btnSaveSettings = document.getElementById('btnSaveSettings');
  const btnResetSettings = document.getElementById('btnResetSettings');
  const btnRunQuickDiag = document.getElementById('btnRunQuickDiag');
  const settingsDiagOutput = document.getElementById('settingsDiagOutput');
  const btnJumpRobotFromSettings = document.getElementById('btnJumpRobotFromSettings');

  // Toast
  const studioToast = document.getElementById('studioToast');
  const studioToastText = document.getElementById('studioToastText');
  const studioToastUndoBtn = document.getElementById('studioToastUndoBtn');
  const studioToastLink = document.getElementById('studioToastLink');

  /* 3. TRẠNG THÁI HỆ THỐNG */
  const LANG_COPY = {
    vi: {
      greeting: 'Xin chào, tôi là Lumi',
      subtitle: 'Gửi tin nhắn hoặc chạm quả cầu để bắt đầu trò chuyện với trợ lý AI',
      placeholder: 'Nhắn cho Lumi...',
      ready: 'Sẵn sàng',
      listening: 'Đang lắng nghe...',
      thinking: 'Đang phản hồi...',
      estop: 'Đã dừng khẩn cấp',
      userLabel: 'Bạn',
      botLabel: 'Lumi'
    },
    en: {
      greeting: 'Hello, I am Lumi',
      subtitle: 'Send a message or tap the optical orb to begin a voice conversation',
      placeholder: 'Message Lumi...',
      ready: 'Ready',
      listening: 'Listening...',
      thinking: 'Responding...',
      estop: 'Emergency Stop',
      userLabel: 'You',
      botLabel: 'Lumi'
    },
    zh: {
      greeting: '你好，我是 Lumi',
      subtitle: '发送消息或轻触光球开始与 AI 助手语音对话',
      placeholder: '向 Lumi 发送消息...',
      ready: '就绪',
      listening: '正在倾听...',
      thinking: '正在思考...',
      estop: '紧急停止',
      userLabel: '你',
      botLabel: 'Lumi'
    },
    ko: {
      greeting: '안녕하세요, 루미입니다',
      subtitle: '메시지를 보내거나 오브를 터치해 음성 대화를 시작하세요',
      placeholder: 'Lumi에게 메시지 입력...',
      ready: '준비됨',
      listening: '듣고 있습니다...',
      thinking: '응답 생성 중...',
      estop: '비상 정지',
      userLabel: '나',
      botLabel: 'Lumi'
    },
    ja: {
      greeting: 'こんにちは、Lumiです',
      subtitle: 'メッセージを送信するか、オーブをタップして音声会話を開始します',
      placeholder: 'Lumiにメッセージを入力...',
      ready: '準備完了',
      listening: '聞き取り中...',
      thinking: '応答を生成中...',
      estop: '緊急停止中',
      userLabel: 'あなた',
      botLabel: 'Lumi'
    }
  };

  const BCP47_MAP = {
    vi: 'vi-VN',
    en: 'en-US',
    zh: 'zh-CN',
    ko: 'ko-KR',
    ja: 'ja-JP'
  };

  const LIVE_VOICE_COPY = {
    vi: {
      brand: 'Lumi Live',
      listening: 'Đang lắng nghe bạn...',
      thinking: 'Lumi đang suy nghĩ...',
      speaking: 'Lumi đang nói · Nói hoặc chạm quả cầu để ngắt lời',
      muted: 'Micro đang tạm tắt',
      idlePrompt: 'Hãy nói chuyện tự nhiên với Lumi hoặc chọn một gợi ý bên dưới.',
      yourTurn: 'Đến lượt bạn — hãy nói tiếp hoặc chọn một gợi ý.',
      mutedHint: 'Bật lại micro bên dưới để tiếp tục nói chuyện với Lumi.',
      userPrefix: 'Bạn: ',
      quickPlaceholder: 'Nhập tin nhắn nhanh cho Lumi Live...',
      fillerThinking: 'Lumi đang tổng hợp câu trả lời chi tiết cho bạn...',
      hearingLive: 'Đang nghe bạn nói...',
      openGreeting: 'Xin chào, Lumi đang nghe đây. Bạn cần mình giúp gì?',
      openGreetingNgocHuyen: 'Chào bạn nha! Mình đang hào hứng lắng nghe đây nè, hôm nay tụi mình cùng khám phá điều gì thú vị ta?',
      prompts: [
        { label: 'Trạng thái hệ thống', text: 'Tóm tắt trạng thái hệ thống Robot Lumi hiện tại.' },
        { label: 'Luyện hội thoại', text: 'Hãy luyện giao tiếp song ngữ tự nhiên cùng tôi.' },
        { label: 'Mở nhạc thư giãn', text: 'Mở bài Nơi Này Có Anh cho tôi nghe.' }
      ]
    },
    en: {
      brand: 'Lumi Live',
      listening: 'Listening to you...',
      thinking: 'Lumi is thinking...',
      speaking: 'Lumi is speaking · Speak or tap orb to interrupt',
      muted: 'Microphone muted',
      idlePrompt: 'Speak naturally with Lumi or tap a quick suggestion below.',
      yourTurn: 'Your turn — keep speaking or pick a suggestion.',
      mutedHint: 'Unmute the microphone below to continue talking with Lumi.',
      userPrefix: 'You: ',
      quickPlaceholder: 'Type a quick message in Lumi Live...',
      fillerThinking: 'Putting together a clear answer for you...',
      hearingLive: 'Hearing you speak...',
      openGreeting: 'Hi there, Lumi is listening. How can I help you?',
      prompts: [
        { label: 'System status', text: 'Summarize Lumi Robot current system status.' },
        { label: 'English practice', text: 'Let us practice natural English conversation together.' },
        { label: 'Play music', text: 'Play Shape of You for me.' }
      ]
    },
    zh: {
      brand: 'Lumi Live',
      listening: '正在倾听您...',
      thinking: 'Lumi 正在思考...',
      speaking: 'Lumi 正在说话 · 开口或轻触光球可打断',
      muted: '麦克风已静音',
      idlePrompt: '请自然地与 Lumi 交谈，或点击下方快捷话题。',
      yourTurn: '轮到您了 — 请继续说话或选择话题。',
      mutedHint: '点击下方麦克风按钮即可恢复语音对话。',
      userPrefix: '您：',
      quickPlaceholder: '在 Lumi Live 中快速输入消息...',
      fillerThinking: '正在为您整理回答...',
      hearingLive: '正在倾听您说话...',
      openGreeting: '你好，Lumi 正在倾听。有什么可以帮您？',
      prompts: [
        { label: '系统状态', text: '请简要总结当前 Lumi 机器人的系统状态。' },
        { label: '口语练习', text: '请和我一起进行自然的中文对话练习。' },
        { label: '校园位置', text: '请问图书馆和教务处在哪里？' }
      ]
    },
    ko: {
      brand: 'Lumi Live',
      listening: '말씀을 듣고 있어요...',
      thinking: 'Lumi가 생각 중입니다...',
      speaking: 'Lumi 응답 중 · 말하거나 오브를 터치해 끊기',
      muted: '마이크 음소거됨',
      idlePrompt: '자연스럽게 말씀하시거나 아래 추천 주제를 눌러보세요.',
      yourTurn: '말씀하실 차례입니다 — 편하게 이어서 말씀해 주세요.',
      mutedHint: '아래 마이크 버튼을 다시 켜면 대화를 이어갈 수 있습니다.',
      userPrefix: '나: ',
      quickPlaceholder: 'Lumi Live에서 빠른 메시지 입력...',
      fillerThinking: '답변을 정리하고 있습니다...',
      hearingLive: '말씀을 듣고 있습니다...',
      openGreeting: '안녕하세요, Lumi가 듣고 있어요. 무엇을 도와드릴까요?',
      prompts: [
        { label: '시스템 상태', text: '현재 Lumi 로봇 시스템 상태를 요약해 주세요.' },
        { label: '회화 연습', text: '자연스러운 한국어 회화 연습을 함께 해요.' },
        { label: '캠퍼스 안내', text: '중앙 도서관 위치와 운영 시간을 알려주세요.' }
      ]
    },
    ja: {
      brand: 'Lumi Live',
      listening: 'お話を聞いています...',
      thinking: 'Lumi が考えています...',
      speaking: 'Lumi が応答中 · 話すかオーブをタップして割り込み',
      muted: 'マイク一時停止中',
      idlePrompt: '自然に話しかけるか、下のトピックを選択してください。',
      yourTurn: 'あなたの番です — 続けて話しかけてください。',
      mutedHint: '下のマイクボタンをオンにすると会話を再開できます。',
      userPrefix: 'あなた: ',
      quickPlaceholder: 'Lumi Live でクイックメッセージを入力...',
      fillerThinking: '回答をまとめています...',
      hearingLive: 'お話を聞き取っています...',
      openGreeting: 'こんにちは、Lumi が聞いています。何かお手伝いしましょうか？',
      prompts: [
        { label: 'システム状態', text: '現在の Lumi ロボットのシステム状態を要約してください。' },
        { label: '会話練習', text: '自然な日本語の会話練習を一緒にしましょう。' },
        { label: 'キャンパス案内', text: '図書館と教務課の場所を教えてください。' }
      ]
    }
  };

  const state = {
    lang: 'vi',
    chatMode: 'qa',
    serverSessionId: 'studio_' + Date.now(),
    isVoiceActive: false,
    isGenerating: false,
    isEstop: false,
    isComposing: false,
    serverConnected: true,
    pendingImageUrl: '',
    activeAbortController: null,
    voiceAbortController: null,
    liveSttAbortController: null,
    lastFailedPayload: null,
    sentAnimTimer: null,
    toastTimer: null,
    // Inline dictation
    dictationRecognition: null,
    dictationStream: null,
    dictationRecorder: null,
    dictationChunks: [],
    dictationGotWebSpeech: false,
    dictationAudioCtx: null,
    dictationAnalyser: null,
    dictationSilentSink: null,
    dictationFreqData: null,
    dictationBaseText: '',
    // Camera state machine
    camPhase: 'closed',
    camPhaseStart: 0,
    camOpenedAt: 0,
    mediaStream: null,
    hasWebcam: false,
    isGridOn: true,
    // Live Human-AI Voice Mode state
    liveVoiceOpen: false,
    liveVoiceClosing: false,
    micAutoGainControl: false,
    incognitoMode: new URLSearchParams(window.location.search).get('incognito') === '1',
    liveOpenSettleTimer: null,
    liveCloseFinishTimer: null,
    liveVoiceSourceEl: null,
    liveVoiceStartedAt: 0,
    liveVoiceTurn: 'listening',
    liveMicMuted: false,
    liveSpeakerOn: true,
    voiceAudioStream: null,
    voiceAudioCtx: null,
    voiceHighpassFilter: null,
    voicePreGain: null,
    voiceCompressor: null,
    voiceAnalyser: null,
    voicePcmProcessor: null,
    voiceWorkletNode: null,
    liveAudioWorkletActive: false,
    livePcmPreRoll: [],
    livePcmChunks: [],
    livePcmClipCommitRef: 0,
    voiceFreqData: null,
    voiceTimeData: null,
    liveVadTimeData: null,
    voiceSilentSink: null,
    usingNonDefaultMic: false,
    voicePeakObserved: 0,
    voiceZeroWarnTimer: null,
    liveFillerTimer: null,
    liveAutoMicSwitched: false,
    liveManualCapture: false,
    liveOrbSmoothLevel: 0,
    voiceRecognition: null,
    voiceAudioEl: null,
    voiceSpeechTimer: null,
    liveTurnSeq: 0,
    liveTurnCommitCount: 0,
    liveBargeInFrames: 0,
    livePendingInterim: '',
    liveEndpointTimer: null,
    liveRecRestartTimer: null,
    liveRecErrorStreak: 0,
    liveRecGotTextThisTurn: false,
    liveSpeechEndedAt: 0,
    liveLastBotSpokenText: '',
    liveLastCommittedText: '',
    liveLastCommittedAt: 0,
    liveFollowupUntil: 0,
    liveVadMode: false,
    liveVadTimer: null,
    liveVadRecorder: null,
    liveVadChunks: [],
    liveVadRecording: false,
    liveVadSpeechStartAt: 0,
    liveVadSilenceStartAt: 0,
    liveVadNoiseFloor: 0.004,
    liveVadVocalFloor: 0.035,
    liveNoiseSpec: null,
    liveFloatTimeBuf: null,
    liveFloatFreqBuf: null,
    liveVoicedStreak: 0,
    liveStationaryFrames: 0,
    liveVadWarmFrames: 0,
    liveHumanVoiceScore: 0,
    liveHumanVoiceVisual: 0,
    liveAdaptiveSpeechGain: 1.0,
    livePitchLagPrev: 0,
    liveNoteHoldStreak: 0,
    liveEnvActiveHist: [],
    mediaDuckedForBotSpeech: false,
    mediaDuckedForUserVoice: false,
    mediaUserDuckTimer: null,
    mediaLastPlayingAt: 0,
    liveVadBusy: false,
    liveSttQueue: [],
    liveCoalescedPrefix: '',
    liveCoalesceTimer: null,
    liveWs: null,
    liveWsReady: false,
    liveWsMode: 'transcribe',
    liveWsStreamingClip: false,
    liveDuplexSources: [],
    liveDuplexNextTime: 0,
    liveDuplexSpeaking: false,
    liveAudioUnlocked: false,
    // Live Vision PiP & MP3 Media Player
    livePipOpen: false,
    livePipClosing: false,
    livePipCloseTimer: null,
    livePipMode: '',
    livePipStream: null,
    livePipHasWebcam: false,
    livePipSizePresetIdx: 1,
    livePipCustomPos: false,
    livePipLeft: null,
    livePipTop: null,
    livePipWidth: 288,
    livePipHeight: 180,
    studioMediaAudio: null,
    activeMediaTrack: null,
    mediaVolumeOverride: null,
    mediaQueue: [],
    mediaPreResolvedNext: null,
    mediaPreResolveTimer: null,
    playedMediaIds: [],
    playedMediaTitles: [],
    mediaReqSeq: 0,
    mediaBarLoading: false,
    mediaLyricsLines: [],
    mediaLyricsSynced: false,
    mediaSpokenIntro: '',
    mediaLastLyricRendered: '',
    mediaEqLastTick: 0,
    // Runtime tuning synced from server
    liveUtteranceDebounceMs: 420,
    liveEchoCooldownMs: 140,
    liveEchoSimilarityPct: 74,
    liveFillerDelayMs: 1200,
    tuningListenMode: 'AUTO_FREE',
    tuningWakeWords: ['lumi', 'ban lumi', 'hey lumi', 'lumi oi'],
    tuningFollowupSec: 25,
    tuningMicRmsDb: -38,
    tuningMusicGuard: true,
    tuningWakeDuringMusic: true,
    tuningMicAgc: false,
    personaStyle: 'ngoc_huyen',
    privacyResetSec: 180,
    lastInteractionAt: Date.now(),
    privacyWarnShown: false,
    diagonalFlightParticles: [],
    diagonalFlightStart: 0,
    // Realtime telemetry SSE client
    realtimeClient: null,
    // Quản lý Phiên & Lịch sử Hội thoại
    sessions: [],
    activeSessionId: null,
    historyQuery: '',
    historyModeFilter: 'all',
    multiSelectMode: false,
    selectedSessionIds: [],
    renamingSessionId: null,
    menuSessionId: null,
    undoHandler: null,
    ttsRate: 1.14,
    ttsPitchHz: 2,
    ttsVolumePct: 95,
    ttsProvider: 'ngoc_huyen_neural',
    ttsGender: 'nu',
    ttsVoiceStyle: 'ngoc_huyen',
    selectedMicId: '',
    selectedSpeakerId: '',
    ngocHuyenProfileInit: false,
    ngocHuyenFastDspV2: false,
    ngocHuyenUnifiedVoiceV3: false,
    ngocHuyenSpeedV4: false,
    providerSnapshot: null,
    voicesCatalog: {},
    previewAudioEl: null,
    clientDiagLog: []
  };

  const HISTORY_STORAGE_KEY = 'lumi_studio_chat_history_v1';
  const ACTIVE_SESSION_STORAGE_KEY = 'lumi_studio_active_session_v1';
  const AUDIO_PREFS_KEY = 'lumi_studio_audio_prefs_v1';
  const MODE_LABELS = {
    qa: 'Lumi · Hỏi đáp',
    translate: 'Lumi · Dịch thuật',
    roleplay: 'Lumi · Nhập vai',
    practice: 'Lumi · Phát âm'
  };
  const MODE_SHORT_TAGS = {
    qa: 'Hỏi đáp',
    translate: 'Dịch thuật',
    roleplay: 'Nhập vai',
    practice: 'Phát âm'
  };

  let W = window.innerWidth;
  let H = window.innerHeight;
  let dpr = Math.min(window.devicePixelRatio || 1, 2);
  let lightStudioDust = [];
  let seamParticles = [];
  let camPerimeterDust = [];
  let crtCloseEmbers = [];
  let fpsCount = 0;
  let fpsStamp = performance.now();
  let resLabel = 'HD 720p';

  function getBcp47(langCode) {
    return BCP47_MAP[langCode] || 'vi-VN';
  }

  function currentClockLabel() {
    return new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false });
  }

  function recordClientDiag(scope, err) {
    const msg = (err && (err.message || err.name || String(err))) || 'unknown';
    state.clientDiagLog.push({ t: currentClockLabel(), scope: scope, msg: String(msg).slice(0, 140) });
    if (state.clientDiagLog.length > 30) state.clientDiagLog.shift();
  }

  function touchUserActivity() {
    state.lastInteractionAt = Date.now();
    state.privacyWarnShown = false;
  }

  /* 4. THÔNG BÁO TOAST & ĐỒNG BỘ TRẠNG THÁI */
  function showToast(message, downloadUrl, downloadName, onUndo) {
    if (!studioToast || !studioToastText) return;
    studioToastText.textContent = message;
    state.undoHandler = typeof onUndo === 'function' ? onUndo : null;
    if (studioToastUndoBtn) studioToastUndoBtn.hidden = !state.undoHandler;
    if (downloadUrl && studioToastLink) {
      studioToastLink.href = downloadUrl;
      if (downloadName) studioToastLink.download = downloadName;
      studioToastLink.hidden = false;
    } else if (studioToastLink) {
      studioToastLink.hidden = true;
    }
    studioToast.classList.add('is-visible');
    if (state.toastTimer) clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(function () {
      studioToast.classList.remove('is-visible');
      state.undoHandler = null;
      if (studioToastUndoBtn) studioToastUndoBtn.hidden = true;
    }, state.undoHandler ? 5500 : 3600);
  }

  function showChatError(message) {
    if (!chatErrorBanner) return;
    if (chatErrorText) chatErrorText.textContent = message || 'Không thể kết nối máy chủ Robot Lumi.';
    chatErrorBanner.hidden = false;
  }

  function hideChatError() {
    if (chatErrorBanner) chatErrorBanner.hidden = true;
  }

  function syncSystemStatusUI() {
    const copy = LANG_COPY[state.lang] || LANG_COPY.vi;
    let label = copy.ready;
    let dotClass = 'status-dot dot-sky';

    if (state.isEstop) {
      label = copy.estop;
      dotClass = 'status-dot dot-crimson';
      body.setAttribute('data-fsm', 'ESTOP');
    } else if (state.liveVoiceOpen) {
      if (state.liveVoiceTurn === 'thinking') {
        label = copy.thinking;
        dotClass = 'status-dot dot-emerald';
        body.setAttribute('data-fsm', 'RESPONDING');
      } else if (state.liveVoiceTurn === 'speaking') {
        label = copy.thinking;
        dotClass = 'status-dot dot-amber';
        body.setAttribute('data-fsm', 'SPEAKING');
      } else if (state.liveVoiceTurn === 'muted') {
        label = copy.ready;
        dotClass = 'status-dot';
        body.setAttribute('data-fsm', 'MUTED');
      } else {
        label = copy.listening;
        dotClass = 'status-dot dot-sky';
        body.setAttribute('data-fsm', 'LISTENING');
      }
    } else if (state.isVoiceActive) {
      label = copy.listening;
      dotClass = 'status-dot dot-amber';
      body.setAttribute('data-fsm', 'LISTENING');
    } else if (state.isGenerating) {
      label = copy.thinking;
      dotClass = 'status-dot dot-emerald';
      body.setAttribute('data-fsm', 'RESPONDING');
    } else {
      body.setAttribute('data-fsm', 'READY');
    }

    body.setAttribute('data-voice-active', String(state.isVoiceActive || state.liveVoiceOpen));
    document.documentElement.style.setProperty('--orb-scale', (state.isVoiceActive || state.liveVoiceOpen) ? '1.06' : '1');
    document.documentElement.style.setProperty('--orb-glow-alpha', (state.isVoiceActive || state.liveVoiceOpen) ? '0.44' : '0.28');

    if (topbarStatusDot) topbarStatusDot.className = dotClass;
    if (topbarStatusText) topbarStatusText.textContent = label;
  }

  function renderKineticGreeting(text) {
    if (!orbGreeting) return;
    const phrase = String(text || '').trim();
    orbGreeting.setAttribute('aria-label', phrase);
    orbGreeting.replaceChildren();
    let idx = 0;
    const words = phrase.split(/\s+/);
    words.forEach(function (word) {
      const wordSpan = document.createElement('span');
      wordSpan.className = 'uiv-wave-word';
      wordSpan.setAttribute('aria-hidden', 'true');
      Array.from(word).forEach(function (ch) {
        const chSpan = document.createElement('span');
        chSpan.className = 'uiv-wave-char';
        chSpan.style.setProperty('--i', String(idx++));
        chSpan.textContent = ch;
        wordSpan.appendChild(chSpan);
      });
      orbGreeting.appendChild(wordSpan);
    });
  }

  function triggerSendLaunchAnimation() {
    if (!orbSendBtn) return;
    if (state.sentAnimTimer) clearTimeout(state.sentAnimTimer);
    orbSendBtn.classList.remove('is-generating', 'is-sent');
    if (orbStopSquare) orbStopSquare.hidden = true;
    void orbSendBtn.offsetWidth;
    orbSendBtn.classList.add('is-sent');
    state.sentAnimTimer = setTimeout(function () {
      state.sentAnimTimer = null;
      if (orbSendBtn) orbSendBtn.classList.remove('is-sent');
      syncSendButtonState();
    }, 1150);
  }

  function syncSendButtonState() {
    if (!orbSendBtn || !orbComposerInput) return;
    const hasContent = orbComposerInput.value.trim().length > 0 || Boolean(state.pendingImageUrl);
    if (state.isGenerating) {
      orbSendBtn.disabled = false;
      const inSentFlight = orbSendBtn.classList.contains('is-sent');
      orbSendBtn.classList.toggle('is-generating', !inSentFlight);
      if (orbSendArrowSvg) orbSendArrowSvg.hidden = false;
      if (orbStopSquare) orbStopSquare.hidden = inSentFlight;
      orbSendBtn.setAttribute('aria-label', 'Dừng phản hồi');
    } else {
      orbSendBtn.classList.remove('is-generating');
      if (orbSendArrowSvg) orbSendArrowSvg.hidden = false;
      if (orbStopSquare) orbStopSquare.hidden = true;
      orbSendBtn.disabled = !hasContent || state.isEstop;
      orbSendBtn.setAttribute('aria-label', 'Gửi tin nhắn');
    }
  }

  /* 5. QUẢN LÝ LỊCH SỬ TRÒ CHUYỆN & HỘI THOẠI TRỢ LÝ LUMI */
  function saveActiveSessionMarker(marker) {
    try {
      localStorage.setItem(ACTIVE_SESSION_STORAGE_KEY, String(marker || '__FRESH__'));
    } catch (_e) {}
  }

  function loadSessionsFromStorage() {
    try {
      const raw = localStorage.getItem(HISTORY_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          state.sessions = parsed;
          return;
        }
      }
    } catch (_e) {}
    state.sessions = [];
  }

  function restoreActiveSessionOnBoot() {
    if (!Array.isArray(state.sessions) || state.sessions.length === 0) return;
    let savedId = null;
    try {
      savedId = localStorage.getItem(ACTIVE_SESSION_STORAGE_KEY);
    } catch (_e) {}
    if (savedId === '__FRESH__') return;

    let target = savedId
      ? state.sessions.find(function (s) { return s && s.id === savedId; })
      : null;
    if (!target) {
      target = state.sessions.find(function (s) { return s && Array.isArray(s.messages) && s.messages.length > 0; }) || null;
    }
    if (target && Array.isArray(target.messages) && target.messages.length > 0) {
      switchToConversationSession(target.id);
      renderHistoryList();
    }
  }

  function saveSessionsToStorage() {
    if (state.incognitoMode) return;
    try {
      const serializable = state.sessions.slice(0, 60).map(function (s) {
        return {
          id: s.id,
          title: s.title,
          mode: s.mode || 'qa',
          lang: s.lang || 'vi',
          pinned: Boolean(s.pinned),
          customTitle: Boolean(s.customTitle),
          updatedAt: s.updatedAt || Date.now(),
          messages: (s.messages || []).slice(-60).map(function (m) {
            const safeImg = (m.imageUrl && String(m.imageUrl).length < 180000 && !String(m.imageUrl).startsWith('blob:'))
              ? m.imageUrl
              : '';
            return {
              role: m.role,
              text: m.text,
              time: m.time,
              imageUrl: safeImg
            };
          })
        };
      });
      try {
        localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(serializable));
      } catch (quotaErr) {
        // Khi localStorage chạm ngưỡng 5MB (do ảnh đính kèm cũ), lược bỏ ảnh của các phiên cũ để không bao giờ mất lịch sử chat
        const compact = serializable.slice(0, 30).map(function (s, sIdx) {
          return Object.assign({}, s, {
            messages: (s.messages || []).slice(-30).map(function (m) {
              return { role: m.role, text: m.text, time: m.time, imageUrl: sIdx === 0 ? (m.imageUrl || '') : '' };
            })
          });
        });
        localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(compact));
        recordClientDiag('storageQuotaCompacted', quotaErr);
      }
      saveActiveSessionMarker(state.activeSessionId || '__FRESH__');
    } catch (err) {
      recordClientDiag('saveSessionsToStorage', err);
    }
  }

  function isTrivialGreeting(text) {
    const clean = String(text || '')
      .toLowerCase()
      .replace(/[.,!?;:~…"'()\-_]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    if (!clean) return true;
    if (clean.length <= 2) return true;
    const greetings = [
      'chao', 'chào', 'xin chao', 'xin chào', 'chao ban', 'chào bạn',
      'chao lumi', 'chào lumi', 'lumi', 'lumi oi', 'lumi ơi', 'alo', 'alô',
      'hello', 'hi', 'hey', 'hey lumi', 'hi lumi', 'hello lumi', 'ok', 'oke',
      'test', 'testing', 'co ai khong', 'có ai không', '你好', '您好',
      '안녕', '안녕하세요', 'こんにちは', 'もしもし'
    ];
    return greetings.indexOf(clean) !== -1;
  }

  function detectSessionLang(text, fallbackLang) {
    const str = String(text || '');
    if (/[\u3040-\u30ff]/.test(str)) return 'ja';
    if (/[\uac00-\ud7af]/.test(str)) return 'ko';
    if (/[\u4e00-\u9fff]/.test(str)) return 'zh';
    if (/[àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]/i.test(str)) return 'vi';
    const enWords = (str.match(/\b(the|what|how|where|when|why|please|can|could|help|hello|good|morning|robot|translate)\b/gi) || []).length;
    if (enWords >= 2) return 'en';
    return (fallbackLang && BCP47_MAP[fallbackLang]) ? fallbackLang : 'vi';
  }

  function summarizeAutoTitle(text, fallbackClock) {
    const raw = String(text || '').replace(/\s+/g, ' ').trim();
    if (!raw || isTrivialGreeting(raw)) {
      return 'Chào hỏi · ' + (fallbackClock || currentClockLabel());
    }
    const firstSentence = raw.split(/[\n.!?]/)[0].trim() || raw;
    const capped = firstSentence.charAt(0).toUpperCase() + firstSentence.slice(1);
    return capped.length > 42 ? capped.slice(0, 42).trim() + '…' : capped;
  }

  function formatSessionCompactTime(ts) {
    const d = new Date(ts || Date.now());
    const startToday = new Date();
    startToday.setHours(0, 0, 0, 0);
    const startYesterday = new Date(startToday.getTime() - 86400000);
    if (d.getTime() >= startToday.getTime()) {
      return d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false });
    }
    if (d.getTime() >= startYesterday.getTime()) {
      return d.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false });
    }
    return d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' });
  }

  function closeHistoryRowMenu() {
    if (historyRowMenu) historyRowMenu.hidden = true;
    state.menuSessionId = null;
    if (historyListContainer) {
      historyListContainer.querySelectorAll('.history-item.is-menu-open').forEach(function (el) {
        el.classList.remove('is-menu-open');
      });
    }
  }

  function setQuickSettingsOpen(open) {
    if (!sidebarQuickSettingsPopover) return;
    const isOpen = Boolean(open);
    sidebarQuickSettingsPopover.hidden = !isOpen;
    if (btnSidebarQuickSettings) btnSidebarQuickSettings.setAttribute('aria-expanded', String(isOpen));
    if (isOpen) {
      syncQuickSettingsUI();
      refreshMicrophoneOptions();
    }
  }

  function setClearAllConfirmOpen(open) {
    if (!historyConfirmBackdrop) return;
    const isOpen = Boolean(open);
    historyConfirmBackdrop.hidden = !isOpen;
    historyConfirmBackdrop.setAttribute('aria-hidden', String(!isOpen));
    if (isOpen && historyConfirmDesc) {
      historyConfirmDesc.textContent =
        'Sẽ xóa toàn bộ ' + state.sessions.length + ' cuộc hội thoại đã lưu cục bộ. Bạn vẫn có thể bấm Hoàn tác ngay sau khi xóa.';
    }
  }

  function setMultiSelectMode(enabled) {
    state.multiSelectMode = Boolean(enabled);
    state.selectedSessionIds = [];
    if (btnToggleMultiSelect) btnToggleMultiSelect.setAttribute('aria-pressed', String(state.multiSelectMode));
    if (historyBulkBar) historyBulkBar.hidden = !state.multiSelectMode;
    closeHistoryRowMenu();
    syncBulkBarUI();
    renderHistoryList();
  }

  function syncBulkBarUI() {
    const count = state.selectedSessionIds.length;
    if (historyBulkCount) historyBulkCount.textContent = 'Đã chọn ' + count;
    if (btnBulkDeleteSelected) {
      btnBulkDeleteSelected.disabled = count === 0;
      btnBulkDeleteSelected.textContent = count > 0 ? ('Xóa (' + count + ')') : 'Xóa';
    }
  }

  function setHistoryDrawerOpen(open) {
    if (!historyDrawerBackdrop) return;
    const isOpen = Boolean(open);
    historyDrawerBackdrop.classList.toggle('is-open', isOpen);
    historyDrawerBackdrop.setAttribute('aria-hidden', String(!isOpen));
    if (btnNewSession) btnNewSession.setAttribute('aria-expanded', String(isOpen));
    if (isOpen) {
      renderHistoryList();
    } else {
      closeHistoryRowMenu();
      setQuickSettingsOpen(false);
      if (state.multiSelectMode) setMultiSelectMode(false);
      state.renamingSessionId = null;
      if (historySearchWrap && !state.historyQuery.trim()) {
        historySearchWrap.hidden = true;
        if (btnToggleHistorySearch) btnToggleHistorySearch.setAttribute('aria-expanded', 'false');
      }
    }
  }

  function applyChatModeUI(modeKey) {
    state.chatMode = MODE_LABELS[modeKey] ? modeKey : 'qa';
    if (activeModelLabel) activeModelLabel.textContent = MODE_LABELS[state.chatMode];
    if (liveVoiceModeSelect) liveVoiceModeSelect.value = state.chatMode;
    if (liveVoicePronCard && state.chatMode !== 'practice') liveVoicePronCard.hidden = true;
    if (modePopover) {
      modePopover.querySelectorAll('[data-chat-mode]').forEach(function (el) {
        el.classList.toggle('is-selected', el.getAttribute('data-chat-mode') === state.chatMode);
      });
    }
  }

  function createMiniOrbNode(sizePx) {
    const s = sizePx || 30;
    const blur = Math.max(4.5, Math.round(s * 0.16 * 10) / 10);
    const orb = document.createElement('span');
    orb.className = 'jarvis-orb is-mini';
    orb.style.setProperty('--orb-size', s + 'px');
    orb.setAttribute('aria-hidden', 'true');

    const inner = document.createElement('span');
    inner.className = 'jarvis-orb-inner';
    inner.style.setProperty('--orb-blur', blur + 'px');
    for (let i = 1; i <= 5; i++) {
      const c = document.createElement('span');
      c.className = 'orb-circle orb-circle-' + i;
      inner.appendChild(c);
    }
    const sheen = document.createElement('span');
    sheen.className = 'jarvis-orb-sheen';
    orb.appendChild(inner);
    orb.appendChild(sheen);
    return orb;
  }

  function fillThinkingWave(container, phrase) {
    container.replaceChildren();
    Array.from(String(phrase || 'Đang phản hồi...')).forEach(function (ch, idx) {
      if (ch === ' ') {
        container.appendChild(document.createTextNode(' '));
        return;
      }
      const sp = document.createElement('span');
      sp.className = 'lumi-think-char';
      sp.style.setProperty('--i', String(idx));
      sp.textContent = ch;
      container.appendChild(sp);
    });
  }

  function renderMessageDOM(role, text, imageUrl, timeLabel, isThinking, animateWords) {
    if (heroEmptyState) heroEmptyState.hidden = true;

    const copy = LANG_COPY[state.lang] || LANG_COPY.vi;
    const isAssistant = role !== 'user';
    const row = document.createElement('div');
    row.className = 'chat-msg-row ' + (isAssistant ? 'is-assistant' : 'is-user') + (isThinking ? ' is-thinking' : '');

    if (isAssistant) {
      const avatar = document.createElement('div');
      avatar.className = 'chat-msg-avatar';
      avatar.appendChild(createMiniOrbNode(30));
      row.appendChild(avatar);
    }

    const col = document.createElement('div');
    col.className = 'chat-msg-col';

    const meta = document.createElement('div');
    meta.className = 'chat-msg-meta';
    const displayTime = timeLabel || currentClockLabel();
    meta.textContent = (isAssistant ? copy.botLabel : copy.userLabel) + ' · ' + displayTime;

    const bubble = document.createElement('div');
    bubble.className = 'chat-msg-bubble uiv-earwig-poda';

    ['uiv-earwig-glow', 'uiv-earwig-darkbg', 'uiv-earwig-white', 'uiv-earwig-border', 'uiv-earwig-pink-mask'].forEach(function (cls) {
      const layer = document.createElement('span');
      layer.className = cls;
      layer.setAttribute('aria-hidden', 'true');
      bubble.appendChild(layer);
    });

    const bodyWrap = document.createElement('div');
    bodyWrap.className = 'chat-msg-body';

    if (imageUrl) {
      const img = document.createElement('img');
      img.className = 'chat-msg-attachment';
      img.src = imageUrl;
      img.alt = 'Khung hình đính kèm';
      bodyWrap.appendChild(img);
    }

    const p = document.createElement('div');
    let renderedTokens = [];
    let showingThinking = Boolean(isThinking && isAssistant);

    function renderKineticText(nextText, streaming) {
      const str = String(nextText || '');
      if (showingThinking) {
        p.replaceChildren();
        renderedTokens = [];
        showingThinking = false;
      }
      if (!isAssistant || !streaming) {
        p.textContent = str;
        renderedTokens = str.match(/\S+|\s+/g) || [];
        return;
      }
      const tokens = str.match(/\S+|\s+/g) || [];
      let prefixMatches = true;
      for (let i = 0; i < renderedTokens.length; i++) {
        if (tokens[i] !== renderedTokens[i]) {
          prefixMatches = false;
          break;
        }
      }
      if (!prefixMatches) {
        p.replaceChildren();
        renderedTokens = [];
      }
      let wordStagger = 0;
      for (let i = renderedTokens.length; i < tokens.length; i++) {
        const tok = tokens[i];
        if (/^\s+$/.test(tok)) {
          p.appendChild(document.createTextNode(tok));
        } else {
          const sp = document.createElement('span');
          sp.className = 'lumi-stream-word';
          sp.style.setProperty('--w', String(Math.min(18, wordStagger++)));
          sp.textContent = tok;
          p.appendChild(sp);
        }
      }
      renderedTokens = tokens;
    }

    if (isThinking && isAssistant) {
      fillThinkingWave(p, text);
    } else if (animateWords && isAssistant) {
      renderKineticText(text, true);
    } else {
      p.textContent = text;
    }

    bodyWrap.appendChild(p);
    bubble.appendChild(bodyWrap);

    col.appendChild(meta);
    col.appendChild(bubble);
    row.appendChild(col);
    if (chatMessagesStream) chatMessagesStream.appendChild(row);

    return {
      row: row,
      bodyWrap: bodyWrap,
      update: function (nextText, isFinal) {
        row.classList.remove('is-thinking');
        row.classList.toggle('is-streaming', !isFinal);
        renderKineticText(nextText, true);
        window.scrollTo({ top: document.body.scrollHeight, behavior: 'auto' });
      },
      remove: function () {
        if (row.parentNode) row.parentNode.removeChild(row);
      }
    };
  }

  function createPinSvg() {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    ['M12 17v5', 'M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z'].forEach(function (d) {
      const p = document.createElementNS(ns, 'path');
      p.setAttribute('d', d);
      svg.appendChild(p);
    });
    return svg;
  }

  function createMoreDotsSvg() {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    [5, 12, 19].forEach(function (cx) {
      const c = document.createElementNS(ns, 'circle');
      c.setAttribute('cx', String(cx));
      c.setAttribute('cy', '12');
      c.setAttribute('r', '1.5');
      c.setAttribute('fill', 'currentColor');
      svg.appendChild(c);
    });
    return svg;
  }

  function togglePinSession(sessionId) {
    const target = state.sessions.find(function (s) { return s.id === sessionId; });
    if (!target) return;
    target.pinned = !target.pinned;
    saveSessionsToStorage();
    closeHistoryRowMenu();
    renderHistoryList();
    showToast(target.pinned ? 'Đã ghim cuộc hội thoại lên đầu.' : 'Đã bỏ ghim cuộc hội thoại.');
  }

  function startInlineRenameSession(sessionId) {
    closeHistoryRowMenu();
    state.renamingSessionId = sessionId;
    renderHistoryList();
  }

  function commitInlineRename(sessionId, nextValue) {
    const target = state.sessions.find(function (s) { return s.id === sessionId; });
    const cleaned = String(nextValue || '').replace(/\s+/g, ' ').trim();
    state.renamingSessionId = null;
    if (target && cleaned) {
      target.title = cleaned.slice(0, 64);
      target.customTitle = true;
      saveSessionsToStorage();
      showToast('Đã đổi tên hội thoại.');
    }
    renderHistoryList();
  }

  function exportSessionToFile(sessionId, format) {
    const target = state.sessions.find(function (s) { return s.id === sessionId; });
    if (!target) return;
    closeHistoryRowMenu();
    const isMd = format === 'md';
    const langTag = String(target.lang || 'vi').toUpperCase();
    const dateStr = new Date(target.updatedAt || Date.now()).toLocaleString('vi-VN');
    const lines = [];
    if (isMd) {
      lines.push('# ' + (target.title || 'Cuộc trò chuyện Lumi'));
      lines.push('');
      lines.push('- **Ngôn ngữ**: ' + langTag);
      lines.push('- **Cập nhật**: ' + dateStr);
      lines.push('- **Số tin nhắn**: ' + (target.messages || []).length);
      lines.push('');
      lines.push('---');
      lines.push('');
      (target.messages || []).forEach(function (m) {
        const who = m.role === 'user' ? 'Bạn' : 'Robot Lumi';
        lines.push('### ' + who + ' (' + (m.time || '') + ')');
        lines.push(String(m.text || ''));
        lines.push('');
      });
    } else {
      lines.push((target.title || 'Cuộc trò chuyện Lumi') + ' [' + langTag + ']');
      lines.push('Cập nhật: ' + dateStr);
      lines.push('========================================');
      (target.messages || []).forEach(function (m) {
        const who = m.role === 'user' ? 'Bạn' : 'Lumi';
        lines.push('[' + (m.time || '--:--') + '] ' + who + ': ' + String(m.text || ''));
      });
    }
    const content = lines.join('\n');
    const slug = String(target.title || 'lumi-chat')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')
      .slice(0, 32) || 'lumi-chat';
    const ext = isMd ? 'md' : 'txt';
    const mime = isMd ? 'text/markdown;charset=utf-8' : 'text/plain;charset=utf-8';
    const dataUrl = 'data:' + mime + ',' + encodeURIComponent(content);
    const filename = slug + '.' + ext;
    const a = document.createElement('a');
    a.href = dataUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    showToast('Đã xuất tệp ' + filename);
  }

  function openHistoryRowMenu(sessionId, anchorEl, rowEl) {
    if (!historyRowMenu || !anchorEl) return;
    if (state.menuSessionId === sessionId && !historyRowMenu.hidden) {
      closeHistoryRowMenu();
      return;
    }
    closeHistoryRowMenu();
    const target = state.sessions.find(function (s) { return s.id === sessionId; });
    if (!target) return;
    state.menuSessionId = sessionId;
    if (rowEl) rowEl.classList.add('is-menu-open');
    if (btnRowMenuPin) btnRowMenuPin.textContent = target.pinned ? 'Bỏ ghim' : 'Ghim hội thoại';

    historyRowMenu.hidden = false;
    const rect = anchorEl.getBoundingClientRect();
    const menuW = 186;
    const menuH = historyRowMenu.offsetHeight || 190;
    const left = Math.max(8, Math.min(window.innerWidth - menuW - 8, rect.right - menuW));
    const top = (rect.bottom + menuH + 10 > window.innerHeight)
      ? Math.max(8, rect.top - menuH - 6)
      : rect.bottom + 6;
    historyRowMenu.style.left = left + 'px';
    historyRowMenu.style.top = top + 'px';
  }

  function renderHistoryList() {
    if (!historyListContainer) return;
    if (historyCountPill) historyCountPill.textContent = String(state.sessions.length);
    historyListContainer.replaceChildren();

    const keyword = state.historyQuery.trim().toLowerCase();
    const filtered = state.sessions.filter(function (s) {
      if (state.historyModeFilter && state.historyModeFilter !== 'all' && (s.mode || 'qa') !== state.historyModeFilter) {
        return false;
      }
      if (!keyword) return true;
      const inTitle = (s.title || '').toLowerCase().includes(keyword);
      const inLang = (s.lang || 'vi').toLowerCase().includes(keyword);
      const inMsgs = (s.messages || []).some(function (m) {
        return (m.text || '').toLowerCase().includes(keyword);
      });
      return inTitle || inLang || inMsgs;
    });

    if (filtered.length === 0) {
      const empty = document.createElement('div');
      empty.className = 'history-empty-state';

      const iconBox = document.createElement('div');
      iconBox.className = 'history-empty-icon';
      iconBox.setAttribute('aria-hidden', 'true');
      const ns = 'http://www.w3.org/2000/svg';
      const svg = document.createElementNS(ns, 'svg');
      svg.setAttribute('viewBox', '0 0 24 24');
      const p = document.createElementNS(ns, 'path');
      p.setAttribute('d', keyword
        ? 'M11 3a8 8 0 1 0 5.3 14l4.4 4.3'
        : 'M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z');
      svg.appendChild(p);
      iconBox.appendChild(svg);

      const title = document.createElement('div');
      title.className = 'history-empty-title';
      title.textContent = keyword ? 'Không tìm thấy hội thoại' : 'Chưa có cuộc hội thoại nào';

      const desc = document.createElement('div');
      desc.className = 'history-empty-desc';
      desc.textContent = keyword
        ? ('Không có kết quả nào khớp với "' + state.historyQuery.trim() + '".')
        : 'Bắt đầu trò chuyện mới để Lumi tự động lưu lịch sử tại đây.';

      const cta = document.createElement('button');
      cta.type = 'button';
      cta.className = 'history-empty-btn';
      cta.textContent = keyword ? 'Xóa từ khóa' : 'Bắt đầu ngay';
      cta.addEventListener('click', function () {
        if (keyword) {
          if (historySearchInput) historySearchInput.value = '';
          state.historyQuery = '';
          if (btnClearHistorySearch) btnClearHistorySearch.hidden = true;
          renderHistoryList();
        } else {
          startFreshConversation(false);
        }
      });

      empty.append(iconBox, title, desc, cta);
      historyListContainer.appendChild(empty);
      return;
    }

    const startToday = new Date();
    startToday.setHours(0, 0, 0, 0);
    const todayMs = startToday.getTime();
    const yesterdayMs = todayMs - 86400000;
    const weekMs = todayMs - 7 * 86400000;

    const groups = [
      { label: 'Đã ghim', items: [] },
      { label: 'Hôm nay', items: [] },
      { label: 'Hôm qua', items: [] },
      { label: '7 ngày trước', items: [] },
      { label: 'Cũ hơn', items: [] }
    ];

    filtered.slice().sort(function (a, b) {
      return (b.updatedAt || 0) - (a.updatedAt || 0);
    }).forEach(function (sess) {
      const ts = sess.updatedAt || 0;
      if (sess.pinned) groups[0].items.push(sess);
      else if (ts >= todayMs) groups[1].items.push(sess);
      else if (ts >= yesterdayMs) groups[2].items.push(sess);
      else if (ts >= weekMs) groups[3].items.push(sess);
      else groups[4].items.push(sess);
    });

    groups.forEach(function (grp) {
      if (!grp.items.length) return;
      const groupEl = document.createElement('div');
      groupEl.className = 'history-group';

      const lbl = document.createElement('div');
      lbl.className = 'history-group-label';
      lbl.textContent = grp.label;
      groupEl.appendChild(lbl);

      grp.items.forEach(function (sess) {
        const isCurrent = sess.id === state.activeSessionId;
        const isSelected = state.selectedSessionIds.indexOf(sess.id) !== -1;
        const isRenaming = state.renamingSessionId === sess.id;
        const langCode = String(sess.lang || 'vi').toLowerCase();

        const item = document.createElement('div');
        item.className = 'history-item' +
          (isCurrent ? ' is-active' : '') +
          (state.multiSelectMode ? ' is-selecting' : '') +
          (isSelected ? ' is-selected' : '');
        item.setAttribute('role', 'listitem');
        item.tabIndex = 0;

        const labelText = (sess.title || 'Cuộc trò chuyện mới').trim();
        item.title = labelText + ' · ' + formatSessionCompactTime(sess.updatedAt);

        if (state.multiSelectMode) {
          const cb = document.createElement('input');
          cb.type = 'checkbox';
          cb.className = 'history-select-cb';
          cb.checked = isSelected;
          cb.setAttribute('aria-label', 'Chọn ' + labelText);
          cb.addEventListener('click', function (ev) { ev.stopPropagation(); });
          cb.addEventListener('change', function () {
            const idx = state.selectedSessionIds.indexOf(sess.id);
            if (cb.checked && idx === -1) state.selectedSessionIds.push(sess.id);
            else if (!cb.checked && idx !== -1) state.selectedSessionIds.splice(idx, 1);
            item.classList.toggle('is-selected', cb.checked);
            syncBulkBarUI();
          });
          item.appendChild(cb);
        }

        const langBadge = document.createElement('span');
        langBadge.className = 'history-lang-badge lang-' + langCode;
        langBadge.textContent = langCode.toUpperCase();
        item.appendChild(langBadge);

        if (isRenaming) {
          const editInput = document.createElement('input');
          editInput.type = 'text';
          editInput.className = 'history-rename-input';
          editInput.value = labelText;
          editInput.maxLength = 64;
          editInput.setAttribute('aria-label', 'Nhập tên mới cho hội thoại');
          let done = false;
          editInput.addEventListener('click', function (ev) { ev.stopPropagation(); });
          editInput.addEventListener('keydown', function (ev) {
            if (ev.key === 'Enter') {
              ev.preventDefault();
              if (!done) { done = true; commitInlineRename(sess.id, editInput.value); }
            } else if (ev.key === 'Escape') {
              ev.preventDefault();
              if (!done) { done = true; state.renamingSessionId = null; renderHistoryList(); }
            }
          });
          editInput.addEventListener('blur', function () {
            if (!done) { done = true; commitInlineRename(sess.id, editInput.value); }
          });
          item.appendChild(editInput);
          setTimeout(function () { editInput.focus(); editInput.select(); }, 20);
        } else {
          const titleEl = document.createElement('span');
          titleEl.className = 'history-item-title';
          titleEl.textContent = labelText;
          item.appendChild(titleEl);
        }

        const rightBox = document.createElement('div');
        rightBox.className = 'history-item-right';

        if (!isRenaming) {
          if (sess.pinned) {
            const pinMark = document.createElement('span');
            pinMark.className = 'history-pin-indicator';
            pinMark.setAttribute('aria-hidden', 'true');
            pinMark.appendChild(createPinSvg());
            rightBox.appendChild(pinMark);
          }

          const timeEl = document.createElement('span');
          timeEl.className = 'history-item-time';
          timeEl.textContent = formatSessionCompactTime(sess.updatedAt);
          rightBox.appendChild(timeEl);

          if (!state.multiSelectMode) {
            const actionsWrap = document.createElement('div');
            actionsWrap.className = 'history-item-actions';

            const pinBtn = document.createElement('button');
            pinBtn.type = 'button';
            pinBtn.className = 'history-row-btn' + (sess.pinned ? ' is-pinned' : '');
            pinBtn.setAttribute('aria-label', sess.pinned ? 'Bỏ ghim hội thoại' : 'Ghim hội thoại');
            pinBtn.title = sess.pinned ? 'Bỏ ghim' : 'Ghim';
            pinBtn.appendChild(createPinSvg());
            pinBtn.addEventListener('click', function (ev) {
              ev.stopPropagation();
              togglePinSession(sess.id);
            });

            const moreBtn = document.createElement('button');
            moreBtn.type = 'button';
            moreBtn.className = 'history-row-btn';
            moreBtn.setAttribute('aria-label', 'Tùy chọn hội thoại');
            moreBtn.title = 'Tùy chọn';
            moreBtn.appendChild(createMoreDotsSvg());
            moreBtn.addEventListener('click', function (ev) {
              ev.stopPropagation();
              openHistoryRowMenu(sess.id, moreBtn, item);
            });

            actionsWrap.append(pinBtn, moreBtn);
            rightBox.appendChild(actionsWrap);
          }
        }

        item.appendChild(rightBox);

        item.addEventListener('click', function () {
          if (isRenaming) return;
          if (state.multiSelectMode) {
            const idx = state.selectedSessionIds.indexOf(sess.id);
            if (idx === -1) state.selectedSessionIds.push(sess.id);
            else state.selectedSessionIds.splice(idx, 1);
            syncBulkBarUI();
            renderHistoryList();
            return;
          }
          switchToConversationSession(sess.id);
        });

        item.addEventListener('keydown', function (ev) {
          if (isRenaming) return;
          if (ev.key === 'Enter' || ev.key === ' ') {
            ev.preventDefault();
            item.click();
          }
        });

        groupEl.appendChild(item);
      });

      historyListContainer.appendChild(groupEl);
    });
  }

  function ensureActiveSession(seedTitle, seedTimeLabel) {
    let activeSess = state.sessions.find(function (s) { return s.id === state.activeSessionId; });
    if (!activeSess) {
      const detectedLang = detectSessionLang(seedTitle, state.lang);
      activeSess = {
        id: state.serverSessionId || ('sess_' + Date.now() + '_' + Math.random().toString(36).slice(2, 7)),
        title: summarizeAutoTitle(seedTitle, seedTimeLabel),
        mode: state.chatMode,
        lang: detectedLang,
        pinned: false,
        customTitle: false,
        updatedAt: Date.now(),
        messages: []
      };
      state.sessions.unshift(activeSess);
      state.activeSessionId = activeSess.id;
    } else {
      activeSess.updatedAt = Date.now();
      activeSess.mode = state.chatMode;
      const idx = state.sessions.indexOf(activeSess);
      if (idx > 0) {
        state.sessions.splice(idx, 1);
        state.sessions.unshift(activeSess);
      }
    }
    return activeSess;
  }

  function persistMessageToSession(role, text, imageUrl, timeLabel) {
    const nowClock = timeLabel || currentClockLabel();
    const activeSess = ensureActiveSession(role === 'user' ? text : 'Cuộc trò chuyện mới', nowClock);
    if (role === 'user') {
      const msgLang = detectSessionLang(text, state.lang);
      if (!activeSess.lang || activeSess.messages.length === 0 || msgLang !== 'vi') {
        activeSess.lang = msgLang;
      }
      if (!activeSess.customTitle && !isTrivialGreeting(text)) {
        const hadSubstantive = (activeSess.messages || []).some(function (m) {
          return m.role === 'user' && !isTrivialGreeting(m.text);
        });
        if (!hadSubstantive || activeSess.title.indexOf('Chào hỏi') === 0 || isTrivialGreeting(activeSess.title)) {
          activeSess.title = summarizeAutoTitle(text, nowClock);
        }
      }
    }
    activeSess.messages.push({
      role: role,
      text: text,
      time: nowClock,
      imageUrl: imageUrl || ''
    });
    saveSessionsToStorage();
    if (historyCountPill) historyCountPill.textContent = String(state.sessions.length);
  }

  function appendMessage(role, text, imageUrl) {
    const nowTime = currentClockLabel();
    const handle = renderMessageDOM(role, text, imageUrl, nowTime, false);
    persistMessageToSession(role, text, imageUrl, nowTime);
    window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
    return handle;
  }

  function abortActiveChatRequest() {
    if (state.activeAbortController) {
      try { state.activeAbortController.abort(); } catch (_e) {}
      state.activeAbortController = null;
    }
  }

  async function resetServerSession() {
    try {
      const resp = await fetch('/api/session/reset', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: state.serverSessionId, reason: 'studio_new_session' })
      });
      const json = await resp.json();
      state.serverSessionId = json.new_session_id || json.session_id || ('studio_' + Date.now());
    } catch (_e) {
      state.serverSessionId = 'studio_' + Date.now();
    }
  }

  function startFreshConversation(announceToast) {
    abortActiveChatRequest();
    if (typeof stopAllVoiceAudioPlayback === 'function') {
      try { stopAllVoiceAudioPlayback(); } catch (_e) {}
    }
    state.isGenerating = false;
    state.activeSessionId = null;
    saveActiveSessionMarker('__FRESH__');
    hideChatError();
    if (chatMessagesStream) chatMessagesStream.replaceChildren();
    if (heroEmptyState) heroEmptyState.hidden = false;
    if (orbComposerInput) {
      orbComposerInput.value = '';
      orbComposerInput.style.height = 'auto';
    }
    clearUploadPreview();
    syncSystemStatusUI();
    syncSendButtonState();
    renderHistoryList();
    setHistoryDrawerOpen(false);
    resetServerSession();
    setTimeout(function () { if (orbComposerInput) orbComposerInput.focus(); }, 180);
    if (announceToast) showToast('Đã mở cuộc trò chuyện mới.');
  }

  function switchToConversationSession(sessionId) {
    const target = state.sessions.find(function (s) { return s.id === sessionId; });
    if (!target) return;

    abortActiveChatRequest();
    if (typeof stopAllVoiceAudioPlayback === 'function') {
      try { stopAllVoiceAudioPlayback(); } catch (_e) {}
    }
    state.isGenerating = false;
    state.activeSessionId = target.id;
    state.serverSessionId = target.id;
    saveActiveSessionMarker(target.id);
    clearUploadPreview();
    hideChatError();
    applyChatModeUI(target.mode || 'qa');
    if (chatMessagesStream) chatMessagesStream.replaceChildren();

    if (!target.messages || target.messages.length === 0) {
      if (heroEmptyState) heroEmptyState.hidden = false;
    } else {
      if (heroEmptyState) heroEmptyState.hidden = true;
      target.messages.forEach(function (m) {
        renderMessageDOM(m.role, m.text, m.imageUrl, m.time, false);
      });
      window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
    }

    syncSystemStatusUI();
    syncSendButtonState();
    setHistoryDrawerOpen(false);
  }

  function restoreSessionsSnapshot(prevSessions, prevActiveId) {
    state.sessions = prevSessions;
    state.activeSessionId = prevActiveId;
    saveSessionsToStorage();
    renderHistoryList();
    if (prevActiveId) {
      const active = state.sessions.find(function (s) { return s.id === prevActiveId; });
      if (active && chatMessagesStream) {
        chatMessagesStream.replaceChildren();
        if (heroEmptyState) heroEmptyState.hidden = (active.messages || []).length > 0;
        (active.messages || []).forEach(function (m) {
          renderMessageDOM(m.role, m.text, m.imageUrl, m.time, false);
        });
      }
    }
    showToast('Đã khôi phục lịch sử hội thoại.');
  }

  function deleteConversationSession(sessionId) {
    closeHistoryRowMenu();
    const snapshot = state.sessions.slice();
    const prevActive = state.activeSessionId;
    state.sessions = state.sessions.filter(function (s) { return s.id !== sessionId; });
    saveSessionsToStorage();

    if (state.activeSessionId === sessionId) {
      state.activeSessionId = null;
      if (chatMessagesStream) chatMessagesStream.replaceChildren();
      if (heroEmptyState) heroEmptyState.hidden = false;
    }
    renderHistoryList();
    showToast('Đã xóa 1 cuộc hội thoại.', '', '', function () {
      restoreSessionsSnapshot(snapshot, prevActive);
    });
  }

  function deleteSelectedSessions() {
    if (!state.selectedSessionIds.length) return;
    const toRemove = state.selectedSessionIds.slice();
    const snapshot = state.sessions.slice();
    const prevActive = state.activeSessionId;
    state.sessions = state.sessions.filter(function (s) { return toRemove.indexOf(s.id) === -1; });
    if (toRemove.indexOf(state.activeSessionId) !== -1) {
      state.activeSessionId = null;
      if (chatMessagesStream) chatMessagesStream.replaceChildren();
      if (heroEmptyState) heroEmptyState.hidden = false;
    }
    saveSessionsToStorage();
    setMultiSelectMode(false);
    showToast('Đã xóa ' + toRemove.length + ' cuộc hội thoại.', '', '', function () {
      restoreSessionsSnapshot(snapshot, prevActive);
    });
  }

  function loadAudioPrefs() {
    try {
      const raw = localStorage.getItem(AUDIO_PREFS_KEY);
      if (raw) {
        const prefs = JSON.parse(raw);
        if (typeof prefs.ttsRate === 'number' && prefs.ttsRate >= 0.7 && prefs.ttsRate <= 1.4) {
          state.ttsRate = prefs.ttsRate;
        }
        if (typeof prefs.ttsPitchHz === 'number' && prefs.ttsPitchHz >= -10 && prefs.ttsPitchHz <= 10) {
          state.ttsPitchHz = prefs.ttsPitchHz;
        }
        if (typeof prefs.ttsVolumePct === 'number' && prefs.ttsVolumePct >= 0 && prefs.ttsVolumePct <= 100) {
          state.ttsVolumePct = prefs.ttsVolumePct;
        }
        if (typeof prefs.ttsProvider === 'string' && prefs.ttsProvider) {
          state.ttsProvider = prefs.ttsProvider;
        }
        if (prefs.ttsGender === 'nam' || prefs.ttsGender === 'nu') {
          state.ttsGender = prefs.ttsGender;
        }
        if (typeof prefs.ttsVoiceStyle === 'string') {
          state.ttsVoiceStyle = prefs.ttsVoiceStyle;
        }
        if (typeof prefs.liveSpeakerOn === 'boolean') {
          state.liveSpeakerOn = prefs.liveSpeakerOn;
        }
        if (typeof prefs.selectedMicId === 'string') {
          state.selectedMicId = prefs.selectedMicId;
        }
        if (typeof prefs.selectedSpeakerId === 'string') {
          state.selectedSpeakerId = prefs.selectedSpeakerId;
        }
        if (prefs.ngocHuyenProfileInit === true && prefs.ngocHuyenFastDspV2 === true && prefs.ngocHuyenUnifiedVoiceV3 === true) {
          state.ngocHuyenProfileInit = true;
          state.ngocHuyenFastDspV2 = true;
          state.ngocHuyenUnifiedVoiceV3 = true;
          if (!prefs.ngocHuyenSpeedV4) {
            if (!state.ttsRate || state.ttsRate <= 1.07) {
              state.ttsRate = 1.14;
            }
            state.ngocHuyenSpeedV4 = true;
            saveAudioPrefs();
          } else {
            state.ngocHuyenSpeedV4 = true;
          }
        } else {
          // Đồng nhất 100% giọng Ngọc Huyền Neural Gemini 3.8 tốc độ 1.14x giữa câu chào mở Live và mọi lượt trả lời
          if (
            !state.ttsVoiceStyle ||
            String(state.ttsVoiceStyle).indexOf('ngoc_huyen') === 0 ||
            state.personaStyle === 'ngoc_huyen' ||
            state.ttsProvider === 'gemini_4_live' ||
            state.ttsProvider === 'browser_native'
          ) {
            state.ttsProvider = 'ngoc_huyen_neural';
            state.ttsGender = 'nu';
            state.ttsVoiceStyle = 'ngoc_huyen';
            state.ttsRate = 1.14;
            state.ttsPitchHz = 2;
            state.personaStyle = 'ngoc_huyen';
          }
          state.ngocHuyenProfileInit = true;
          state.ngocHuyenFastDspV2 = true;
          state.ngocHuyenUnifiedVoiceV3 = true;
          state.ngocHuyenSpeedV4 = true;
          saveAudioPrefs();
        }
      } else {
        state.ngocHuyenProfileInit = true;
        state.ngocHuyenFastDspV2 = true;
        state.ngocHuyenUnifiedVoiceV3 = true;
        state.ngocHuyenSpeedV4 = true;
      }
    } catch (_e) {}
  }

  function isNgocHuyenVoiceActive(langOverride) {
    const effLang = String(langOverride || state.lang || 'vi').toLowerCase();
    if (effLang !== 'vi') return false;
    const curStyle = String(state.ttsVoiceStyle || '').trim();
    if (curStyle && curStyle.indexOf('ngoc_huyen') !== 0 && state.ttsProvider !== 'ngoc_huyen_neural') {
      return false;
    }
    return (
      state.ttsProvider === 'ngoc_huyen_neural' ||
      curStyle.indexOf('ngoc_huyen') === 0 ||
      (!curStyle && state.personaStyle === 'ngoc_huyen')
    );
  }

  function saveAudioPrefs() {
    try {
      localStorage.setItem(AUDIO_PREFS_KEY, JSON.stringify({
        ttsRate: state.ttsRate,
        ttsPitchHz: state.ttsPitchHz,
        ttsVolumePct: state.ttsVolumePct,
        ttsProvider: state.ttsProvider,
        ttsGender: state.ttsGender,
        ttsVoiceStyle: state.ttsVoiceStyle,
        liveSpeakerOn: state.liveSpeakerOn,
        selectedMicId: state.selectedMicId,
        selectedSpeakerId: state.selectedSpeakerId,
        ngocHuyenProfileInit: true,
        ngocHuyenFastDspV2: true,
        ngocHuyenUnifiedVoiceV3: true,
        ngocHuyenSpeedV4: true
      }));
    } catch (_e) {}
  }

  function syncQuickSettingsUI() {
    if (qsSpeakerToggle) qsSpeakerToggle.checked = Boolean(state.liveSpeakerOn);
    if (qsLangSelect) qsLangSelect.value = state.lang || 'vi';
    if (qsTtsRate) qsTtsRate.value = String(state.ttsRate);
    if (qsTtsRateVal) qsTtsRateVal.textContent = Number(state.ttsRate || 1).toFixed(2) + '×';
    if (cfgTtsRate) cfgTtsRate.value = String(state.ttsRate);
    if (cfgTtsRateVal) cfgTtsRateVal.textContent = Number(state.ttsRate || 1).toFixed(2) + '×';
    if (cfgTtsPitch) cfgTtsPitch.value = String(state.ttsPitchHz || 0);
    if (cfgTtsPitchVal) cfgTtsPitchVal.textContent = (Number(state.ttsPitchHz || 0) > 0 ? '+' : '') + Math.round(Number(state.ttsPitchHz || 0)) + ' Hz';
    if (cfgTtsVolume) cfgTtsVolume.value = String(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95);
    if (cfgTtsVolumeVal) cfgTtsVolumeVal.textContent = Math.round(Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95)) + '%';
    if (qsMicSelect) qsMicSelect.value = state.selectedMicId || '';
  }

  function isVirtualLoopbackMicLabel(rawLabel) {
    const low = String(rawLabel || '').toLowerCase();
    if (!low) return false;
    return /(stereo\s*mix|what\s*u\s*hear|nahimic\s*mirroring|loopback|vb-audio|cable\s*output|wave\s*out\s*mix)/i.test(low);
  }

  async function refreshMicrophoneOptions() {
    if (!qsMicSelect || !navigator.mediaDevices || typeof navigator.mediaDevices.enumerateDevices !== 'function') return;
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const mics = devices.filter(function (d) {
        return d.kind === 'audioinput' && d.deviceId && d.deviceId !== 'default' && d.deviceId !== 'communications' && !isVirtualLoopbackMicLabel(d.label);
      });
      const prev = state.selectedMicId || '';
      qsMicSelect.replaceChildren();
      const defOpt = document.createElement('option');
      defOpt.value = '';
      defOpt.textContent = 'Micro mặc định hệ thống';
      qsMicSelect.appendChild(defOpt);
      mics.forEach(function (mic, idx) {
        const opt = document.createElement('option');
        opt.value = mic.deviceId;
        opt.textContent = mic.label || ('Micro ' + (idx + 1));
        qsMicSelect.appendChild(opt);
      });
      qsMicSelect.value = Array.from(qsMicSelect.options).some(function (o) { return o.value === prev; }) ? prev : '';
    } catch (err) {
      recordClientDiag('refreshMicrophoneOptions', err);
    }
  }

  function renderLiveVoiceSuggestions(suggestions) {
    if (!liveVoicePromptStrip) return;
    const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
    const list = (Array.isArray(suggestions) && suggestions.length)
      ? suggestions.slice(0, 3).map(function (txt) {
          const clean = String(txt || '').trim();
          const shortLbl = clean.length > 28 ? clean.slice(0, 26).trim() + '…' : clean;
          return { label: shortLbl, text: clean };
        })
      : lvCopy.prompts;

    liveVoicePromptStrip.replaceChildren();
    list.forEach(function (item) {
      if (!item || !item.text) return;
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'voice-chip-btn uiv-bird-btn';
      btn.setAttribute('data-voice-prompt', item.text);
      const dots = document.createElement('span');
      dots.className = 'uiv-bird-dots';
      dots.setAttribute('aria-hidden', 'true');
      const glow = document.createElement('span');
      glow.className = 'uiv-bird-glow';
      glow.setAttribute('aria-hidden', 'true');
      const lbl = document.createElement('span');
      lbl.textContent = item.label;
      btn.append(dots, glow, lbl);
      btn.addEventListener('click', function () {
        touchUserActivity();
        respondInLiveVoice(item.text);
      });
      liveVoicePromptStrip.appendChild(btn);
    });
  }

  function syncLiveVoiceLocaleUI() {
    const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
    if (voiceStageBrandLabel) voiceStageBrandLabel.textContent = lvCopy.brand;
    if (liveVoiceLangSelect) liveVoiceLangSelect.value = state.lang;
    if (liveVoiceModeSelect) liveVoiceModeSelect.value = state.chatMode;
    if (liveVoiceQuickInput) liveVoiceQuickInput.placeholder = lvCopy.quickPlaceholder;
    if (state.liveVoiceOpen) {
      setLiveVoiceTurn(state.liveVoiceTurn);
    }
    renderLiveVoiceSuggestions(null);
  }

  function applyStudioLanguage(nextLang, announce) {
    const prevLang = state.lang;
    state.lang = BCP47_MAP[nextLang] ? nextLang : 'vi';
    document.documentElement.lang = state.lang;
    if (studioLangSelect) studioLangSelect.value = state.lang;
    if (qsLangSelect) qsLangSelect.value = state.lang;
    if (liveVoiceLangSelect) liveVoiceLangSelect.value = state.lang;
    if (prevLang !== state.lang && state.ttsVoiceStyle && /^(lumi_sweet|thanh_huyen|chi_google|ngoc_huyen|tu_vy|thanh_ha|minh_quan|tre_trung|nam_review|ban_mai|le_minh|thu_ha_sweet|thao_chi_sweet|vieneu_)/.test(state.ttsVoiceStyle) && state.lang !== 'vi') {
      state.ttsVoiceStyle = '';
    }
    const copy = LANG_COPY[state.lang] || LANG_COPY.vi;
    if (orbGreeting) renderKineticGreeting(copy.greeting);
    if (orbSubtitle) orbSubtitle.textContent = copy.subtitle;
    if (orbComposerInput) orbComposerInput.placeholder = copy.placeholder;
    syncLiveVoiceLocaleUI();
    syncSystemStatusUI();
    if (prevLang !== state.lang && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted && !state.liveVadMode) {
      startLiveSpeechRecognition();
    }
    if (announce) showToast('Ngôn ngữ giao tiếp: ' + state.lang.toUpperCase());
  }

  /* 5A. GỌI API THẬT (/api/chat/stream SSE + /api/vision/chat) */
  async function requestLumiReply(text, imageUrl, opts) {
    const cfg = opts || {};
    if (typeof window.__lumiClientTaskStart === 'function') window.__lumiClientTaskStart(text);
    const turnId = 'turn_' + Date.now();
    const isVision = Boolean(imageUrl && String(imageUrl).startsWith('data:image/'));

    if (isVision) {
      const resp = await fetch('/api/vision/chat', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({
          session_id: state.serverSessionId,
          turn_id: turnId,
          text: text,
          language: state.lang,
          mode: state.chatMode,
          gender: isNgocHuyenVoiceActive() ? 'nu' : (state.ttsGender || 'nu'),
          style: isNgocHuyenVoiceActive() ? 'ngoc_huyen' : (state.ttsVoiceStyle || ''),
          engine: isNgocHuyenVoiceActive() ? 'ngoc_huyen_neural' : ((state.ttsProvider && state.ttsProvider !== 'edge_neural') ? state.ttsProvider : 'auto'),
          persona_style: isNgocHuyenVoiceActive() ? 'ngoc_huyen' : (state.personaStyle || 'adaptive'),
          voice_mode: Boolean(cfg.voiceMode),
          tts_fast: Boolean(cfg.ttsFast),
          image: imageUrl
        }),
        signal: cfg.signal
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        const msg = (json.error && json.error.message) || json.error || ('Máy chủ thị giác tạm bận (mã ' + resp.status + ')');
        throw new Error(msg);
      }
      const reply = json.display_text || json.reply || json.text || '';
      if (typeof cfg.onChunk === 'function' && reply) cfg.onChunk(reply);
      if (typeof cfg.onSentence === 'function' && reply) {
        const vParts = splitTextForVoiceQueue(reply);
        for (let vi = 0; vi < vParts.length; vi++) {
          cfg.onSentence({ text: vParts[vi], lang: state.lang });
        }
      }
      return { reply: reply, payload: json };
    }

    const mp3Context = state.activeMediaTrack
      ? {
          active: Boolean(state.studioMediaAudio && !state.studioMediaAudio.ended),
          playing: Boolean(state.studioMediaAudio && !state.studioMediaAudio.paused),
          track_id: state.activeMediaTrack.track_id || '',
          title: state.activeMediaTrack.title || '',
          artist: state.activeMediaTrack.artist || '',
          played_ids: state.playedMediaIds.slice(-12),
          played_titles: state.playedMediaTitles.slice(-12)
        }
      : undefined;

    const payload = {
      session_id: state.serverSessionId,
      turn_id: turnId,
      text: text,
      language: state.lang,
      mode: state.chatMode,
      gender: isNgocHuyenVoiceActive() ? 'nu' : (state.ttsGender || 'nu'),
      style: isNgocHuyenVoiceActive() ? 'ngoc_huyen' : (state.ttsVoiceStyle || ''),
      engine: isNgocHuyenVoiceActive() ? 'ngoc_huyen_neural' : ((state.ttsProvider && state.ttsProvider !== 'edge_neural') ? state.ttsProvider : 'auto'),
      speed: Number(state.ttsRate) || 1.0,
      pitch: Math.round(Number(state.ttsPitchHz) || 0),
      tts_engine: isNgocHuyenVoiceActive() ? 'ngoc_huyen_neural' : (state.ttsProvider || 'auto'),
      persona_style: isNgocHuyenVoiceActive() ? 'ngoc_huyen' : (state.personaStyle || 'adaptive'),
      voice_mode: Boolean(cfg.voiceMode),
      tts_fast: Boolean(cfg.ttsFast),
      mp3_context: mp3Context
    };

    let streamedText = '';
    if (window.LumiSSEModule && typeof window.LumiSSEModule.streamChat === 'function') {
      const doneData = await window.LumiSSEModule.streamChat(payload, {
        url: '/api/chat/stream',
        signal: cfg.signal,
        onAction: function (actObj) {
          if (actObj && typeof cfg.onAction === 'function') {
            cfg.onAction(actObj);
          }
        },
        onSentence: function (sentObj) {
          if (sentObj && typeof cfg.onSentence === 'function') {
            cfg.onSentence(sentObj);
          }
        },
        onChunk: function (chunkObj) {
          if (!chunkObj) return;
          if (typeof chunkObj.text === 'string' && chunkObj.text) {
            streamedText = chunkObj.text;
          } else if (typeof chunkObj.delta === 'string' && chunkObj.delta) {
            streamedText += chunkObj.delta;
          }
          if (streamedText && typeof cfg.onChunk === 'function') {
            cfg.onChunk(streamedText);
          }
        }
      });
      const finalReply = (doneData && (doneData.display_text || doneData.reply || doneData.text)) || streamedText;
      return { reply: finalReply, payload: doneData || {} };
    }

    const fallbackResp = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: cfg.signal
    });
    const fallbackJson = await fallbackResp.json().catch(function () { return {}; });
    if (!fallbackResp.ok) {
      throw new Error((fallbackJson.error && fallbackJson.error.message) || fallbackJson.error || ('Lỗi kết nối ' + fallbackResp.status));
    }
    const fallbackReply = fallbackJson.display_text || fallbackJson.reply || fallbackJson.text || '';
    if (typeof cfg.onChunk === 'function' && fallbackReply) cfg.onChunk(fallbackReply);
    return { reply: fallbackReply, payload: fallbackJson };
  }

  function extractDiffBlockFromText(rawText) {
    const m = String(rawText || '').match(/```diff\s*\r?\n([\s\S]*?)```/i);
    return m ? String(m[1] || '').trim() : '';
  }

  function renderCodeAssistCards(botHandle, payload, finalText) {
    if (!botHandle || !botHandle.bodyWrap) return;
    const p = (payload && typeof payload === 'object') ? payload : {};
    const act = (p.action && typeof p.action === 'object') ? p.action : {};
    const diffSummary = (p.code_diff_summary && typeof p.code_diff_summary === 'object') ? p.code_diff_summary : null;
    const diffText = String(
      (diffSummary && diffSummary.diff_preview) ||
      act.diff_preview ||
      extractDiffBlockFromText(finalText) ||
      ''
    ).trim();
    const editedFiles = Array.isArray(p.edited_files) ? p.edited_files : [];
    const summaryFiles = (diffSummary && Array.isArray(diffSummary.files)) ? diffSummary.files : [];
    const hasDiffCard = Boolean(diffText || summaryFiles.length > 0 || editedFiles.length > 0);
    const requiresRestart = Boolean(p.requires_restart);
    const pendingConfirm = (p.pending_confirmation && typeof p.pending_confirmation === 'object')
      ? p.pending_confirmation
      : (String(act.status || '') === 'confirmation_required' ? act : null);
    const canRollback = Boolean(
      p.can_rollback ||
      summaryFiles.length > 0 ||
      (String(p.intent || '') === 'code_agent_multistep' && act.ok && editedFiles.length > 0)
    );

    if (!hasDiffCard && !requiresRestart && !pendingConfirm && !canRollback) return;

    const existing = botHandle.bodyWrap.querySelector('.lumi-code-assist-wrap');
    if (existing && existing.parentNode) existing.parentNode.removeChild(existing);

    const wrap = document.createElement('div');
    wrap.className = 'lumi-code-assist-wrap';

    if (hasDiffCard) {
      const card = document.createElement('div');
      card.className = 'lumi-code-diff-card';

      const head = document.createElement('div');
      head.className = 'lumi-code-diff-head';
      const titleEl = document.createElement('span');
      titleEl.textContent = 'Tóm tắt thay đổi mã nguồn';
      head.appendChild(titleEl);
      if (diffSummary && diffSummary.tx_id) {
        const txEl = document.createElement('span');
        txEl.className = 'lumi-code-tx-id';
        txEl.textContent = '#' + String(diffSummary.tx_id).slice(0, 8);
        head.appendChild(txEl);
      }
      card.appendChild(head);

      const fileRows = summaryFiles.length > 0
        ? summaryFiles
        : editedFiles.map(function (f) { return { file: String(f), action: 'edit', added: 0, removed: 0 }; });
      if (fileRows.length > 0) {
        const listEl = document.createElement('div');
        listEl.className = 'lumi-code-diff-files';
        for (let i = 0; i < fileRows.length; i++) {
          const fr = fileRows[i];
          const rowEl = document.createElement('div');
          rowEl.className = 'lumi-code-diff-file-row';
          const nameEl = document.createElement('span');
          nameEl.textContent = String(fr.file || '') + ' (' + String(fr.action || 'edit') + ')';
          const statsEl = document.createElement('span');
          statsEl.className = 'lumi-code-diff-stats';
          statsEl.textContent = '+' + Number(fr.added || 0) + ' / -' + Number(fr.removed || 0);
          rowEl.appendChild(nameEl);
          rowEl.appendChild(statsEl);
          listEl.appendChild(rowEl);
        }
        card.appendChild(listEl);
      }

      if (diffText) {
        const pre = document.createElement('pre');
        pre.className = 'lumi-code-diff-pre';
        const codeEl = document.createElement('code');
        codeEl.textContent = diffText.slice(0, 3200);
        pre.appendChild(codeEl);
        card.appendChild(pre);
      }
      wrap.appendChild(card);
    }

    if (requiresRestart) {
      const warn = document.createElement('div');
      warn.className = 'lumi-code-restart-warn';
      warn.setAttribute('role', 'status');
      warn.textContent = 'Cảnh báo khởi động lại: Tệp Python (.py) đã thay đổi trên đĩa. Hãy khởi động lại máy chủ để nạp mã nguồn mới.';
      wrap.appendChild(warn);
    }

    if (pendingConfirm || canRollback) {
      const actionsBar = document.createElement('div');
      actionsBar.className = 'lumi-code-quick-actions';

      function lockButtons() {
        const btns = actionsBar.querySelectorAll('button');
        for (let i = 0; i < btns.length; i++) btns[i].disabled = true;
      }

      if (pendingConfirm) {
        const btnConfirm = document.createElement('button');
        btnConfirm.type = 'button';
        btnConfirm.className = 'lumi-code-btn is-primary';
        btnConfirm.textContent = 'Xác nhận';
        btnConfirm.addEventListener('click', function () {
          lockButtons();
          submitConversationMessage('xác nhận', '');
        });

        const btnCancel = document.createElement('button');
        btnCancel.type = 'button';
        btnCancel.className = 'lumi-code-btn';
        btnCancel.textContent = 'Hủy';
        btnCancel.addEventListener('click', function () {
          lockButtons();
          submitConversationMessage('hủy', '');
        });

        actionsBar.appendChild(btnConfirm);
        actionsBar.appendChild(btnCancel);
      }

      if (canRollback) {
        const btnRollback = document.createElement('button');
        btnRollback.type = 'button';
        btnRollback.className = 'lumi-code-btn is-warn';
        btnRollback.textContent = 'Hoàn tác';
        btnRollback.addEventListener('click', async function () {
          btnRollback.disabled = true;
          try {
            const rbResp = await fetch('/api/code/rollback', {
              method: 'POST',
              headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
              body: '{}'
            });
            const rbJson = await rbResp.json().catch(function () { return {}; });
            const rbText = rbJson.text || rbJson.error || (rbJson.ok ? 'Đã hoàn tác bản sửa gần nhất.' : 'Không thể hoàn tác.');
            const rbHandle = appendMessage('assistant', rbText);
            if (rbJson.requires_restart) {
              renderCodeAssistCards(rbHandle, { requires_restart: true }, rbText);
            }
            showToast(rbJson.ok ? 'Đã hoàn tác mã nguồn an toàn.' : rbText);
          } catch (rbErr) {
            btnRollback.disabled = false;
            showToast((rbErr && rbErr.message) || 'Lỗi kết nối khi hoàn tác.');
          }
        });
        actionsBar.appendChild(btnRollback);
      }

      wrap.appendChild(actionsBar);
    }

    botHandle.bodyWrap.appendChild(wrap);
  }

  async function submitConversationMessage(rawText, overrideImageUrl) {
    if (state.isEstop) {
      showToast('Hệ thống đang ở trạng thái Dừng khẩn cấp. Hãy mở khóa trước khi gửi.');
      return;
    }
    if (state.isGenerating) {
      abortActiveChatRequest();
      return;
    }

    const cleanText = String(rawText || '').trim();
    const attachedImg = overrideImageUrl !== undefined ? overrideImageUrl : state.pendingImageUrl;
    if (!cleanText && !attachedImg) return;

    hideChatError();
    const displayPrompt = cleanText || 'Hãy phân tích ngắn gọn nội dung hình ảnh đính kèm.';
    state.lastFailedPayload = { text: displayPrompt, imageUrl: attachedImg };

    appendMessage('user', displayPrompt, attachedImg);

    if (orbComposerInput) {
      orbComposerInput.value = '';
      orbComposerInput.style.height = 'auto';
    }
    if (overrideImageUrl === undefined && state.pendingImageUrl) {
      clearUploadPreview();
    }

    const isBrowserOfflineChat = (typeof navigator !== 'undefined' && navigator.onLine === false);
    const ketQuaOfflineChat = (!attachedImg && isBrowserOfflineChat) ? xuLyOfflineThongMinh(cleanText) : null;
    if (ketQuaOfflineChat) {
      appendMessage('assistant', ketQuaOfflineChat);
      window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });
      if (state.ttsEnabled) {
        docGiongNoiOffline(ketQuaOfflineChat, state.lang);
      }
      return;
    }

    const copy = LANG_COPY[state.lang] || LANG_COPY.vi;
    const botTime = currentClockLabel();
    const botHandle = renderMessageDOM('assistant', copy.thinking, '', botTime, true);
    window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' });

    state.isGenerating = true;
    const controller = new AbortController();
    state.activeAbortController = controller;
    triggerSendLaunchAnimation();
    syncSystemStatusUI();
    syncSendButtonState();

    let liveReply = '';
    try {
      const res = await requestLumiReply(displayPrompt, attachedImg, {
        signal: controller.signal,
        onChunk: function (partial) {
          liveReply = partial;
          botHandle.update(liveReply, false);
        }
      });

      const finalText = (res && res.reply) || liveReply || 'Lumi đã tiếp nhận yêu cầu của bạn.';
      botHandle.update(finalText, true);
      persistMessageToSession('assistant', finalText, '', botTime);
      if (res && res.payload) {
        renderCodeAssistCards(botHandle, res.payload, finalText);
        executeStudioAction(res.payload, finalText);
      }
      state.lastFailedPayload = null;
    } catch (err) {
      if (err && err.name === 'AbortError') {
        const stoppedText = liveReply || '[Đã dừng tạo phản hồi]';
        botHandle.update(stoppedText, true);
        persistMessageToSession('assistant', stoppedText, '', botTime);
        showToast('Đã dừng luồng sinh phản hồi.');
      } else {
        botHandle.remove();
        showChatError((err && err.message) || 'Không thể kết nối máy chủ Robot Lumi. Vui lòng thử lại.');
      }
    } finally {
      if (typeof window.__lumiClientTaskEnd === 'function') window.__lumiClientTaskEnd();
      if (state.activeAbortController === controller) {
        state.activeAbortController = null;
      }
      state.isGenerating = false;
      syncSystemStatusUI();
      syncSendButtonState();
    }
  }

  function clearUploadPreview() {
    state.pendingImageUrl = '';
    if (uploadPreviewRow) uploadPreviewRow.hidden = true;
    if (imageFileInput) imageFileInput.value = '';
    syncSendButtonState();
  }

  /* 5B. CHÉP LỜI GIỌNG NÓI INLINE TRÊN COMPOSER (SpeechRecognition + Waveform 24 vạch) */
  function stopInlineDictation() {
    const wasActive = state.isVoiceActive;
    state.isVoiceActive = false;
    if (state.dictationRecognition) {
      try { state.dictationRecognition.onend = null; state.dictationRecognition.stop(); } catch (_e) {}
      state.dictationRecognition = null;
    }
    if (state.dictationRecorder) {
      const dRec = state.dictationRecorder;
      state.dictationRecorder = null;
      try {
        if (dRec.state !== 'inactive') dRec.stop();
      } catch (_e) {}
    }
    if (state.dictationStream) {
      const sRef = state.dictationStream;
      state.dictationStream = null;
      setTimeout(function () {
        sRef.getTracks().forEach(function (tr) { tr.stop(); });
      }, wasActive ? 180 : 0);
    }
    if (state.dictationSilentSink) {
      try { state.dictationSilentSink.disconnect(); } catch (err) { recordClientDiag('dictationSinkDisconnect', err); }
      state.dictationSilentSink = null;
    }
    if (state.dictationAudioCtx) {
      try { state.dictationAudioCtx.close(); } catch (err) { recordClientDiag('dictationCtxClose', err); }
      state.dictationAudioCtx = null;
    }
    state.dictationAnalyser = null;
    state.dictationFreqData = null;
    if (btnToggleVoice) btnToggleVoice.setAttribute('aria-pressed', 'false');
    if (voiceWaveform) voiceWaveform.hidden = true;
    syncSystemStatusUI();
  }

  async function startInlineDictation() {
    state.isVoiceActive = true;
    state.dictationGotWebSpeech = false;
    state.dictationChunks = [];
    state.dictationBaseText = orbComposerInput ? orbComposerInput.value.trim() : '';
    if (btnToggleVoice) btnToggleVoice.setAttribute('aria-pressed', 'true');
    if (voiceWaveform) voiceWaveform.hidden = false;
    syncSystemStatusUI();

    if (navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === 'function') {
      try {
        let stream = await acquireLiveMicStream();
        if (!state.isVoiceActive) {
          stream.getTracks().forEach(function (tr) { tr.stop(); });
          return;
        }
        const pTrack = stream.getAudioTracks()[0];
        if (pTrack && !state.selectedMicId && !isPreferredBuiltinArrayMicLabel(pTrack.label) && !isExternalHeadsetOrUsbMicLabel(pTrack.label)) {
          const devs = await navigator.mediaDevices.enumerateDevices().catch(function () { return []; });
          const arrMic = devs.find(function (d) {
            return d.kind === 'audioinput' && d.deviceId && d.deviceId !== 'default' && d.deviceId !== 'communications' &&
              !isVirtualLoopbackMicLabel(d.label) && isPreferredBuiltinArrayMicLabel(d.label);
          });
          if (arrMic) {
            try {
              const arrStream = await acquireLiveMicStream(arrMic.deviceId);
              stream.getTracks().forEach(function (tr) { tr.stop(); });
              stream = arrStream;
            } catch (_e) {}
          }
        }
        state.dictationStream = stream;
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (AudioCtx) {
          const actx = new AudioCtx();
          if (actx.state === 'suspended') {
            try { await actx.resume(); } catch (err) { recordClientDiag('dictationCtxResume', err); }
          }
          const source = actx.createMediaStreamSource(stream);
          const preG = actx.createGain();
          preG.gain.value = 2.2;
          const analyser = actx.createAnalyser();
          analyser.fftSize = 64;
          analyser.smoothingTimeConstant = 0.72;
          const silentSink = actx.createGain();
          silentSink.gain.value = 0;
          source.connect(preG);
          preG.connect(analyser);
          analyser.connect(silentSink);
          silentSink.connect(actx.destination);
          state.dictationAudioCtx = actx;
          state.dictationAnalyser = analyser;
          state.dictationSilentSink = silentSink;
          state.dictationFreqData = new Uint8Array(analyser.frequencyBinCount);
        }

        if (typeof window.MediaRecorder !== 'undefined') {
          const dMime = (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) ? 'audio/webm;codecs=opus' : '';
          const dRec = dMime ? new MediaRecorder(stream, { mimeType: dMime }) : new MediaRecorder(stream);
          state.dictationRecorder = dRec;
          dRec.ondataavailable = function (ev) {
            if (ev.data && ev.data.size > 0) state.dictationChunks.push(ev.data);
          };
          dRec.onstop = async function () {
            const chunks = state.dictationChunks.slice();
            state.dictationChunks = [];
            if (state.dictationGotWebSpeech || !chunks.length || !orbComposerInput) return;
            const blob = new Blob(chunks, { type: dMime || 'audio/webm' });
            if (blob.size < 900) return;
            try {
              showToast('Đang nhận dạng giọng nói...');
              const resp = await fetch('/api/stt?lang=' + encodeURIComponent(state.lang || 'vi') + '&live=1&music=0', {
                method: 'POST',
                headers: { 'Content-Type': blob.type || 'audio/webm' },
                body: blob
              });
              const data = await resp.json().catch(function () { return {}; });
              const txt = String(data.recognized_text || data.text || '').trim();
              if (txt) {
                const prefix = state.dictationBaseText ? state.dictationBaseText + ' ' : '';
                orbComposerInput.value = (prefix + txt).trim();
                orbComposerInput.style.height = 'auto';
                orbComposerInput.style.height = Math.min(132, orbComposerInput.scrollHeight) + 'px';
                syncSendButtonState();
                showToast('Đã chép lời: "' + txt.slice(0, 42) + '"');
              } else {
                showToast('Chưa nghe rõ lời nói — bạn hãy nói gần Micro hơn một chút.');
              }
            } catch (err) {
              recordClientDiag('inlineDictationStt', err);
            }
          };
          dRec.start(160);
        }
      } catch (err) {
        recordClientDiag('startInlineDictationMic', err);
      }
    }

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      showToast('Đang thu giọng nói — nói xong bấm lại nút Micro để chuyển thành chữ.');
      return;
    }

    try {
      const rec = new SpeechRec();
      rec.lang = getBcp47(state.lang);
      rec.continuous = true;
      rec.interimResults = true;
      rec.onresult = function (ev) {
        if (!state.isVoiceActive || !orbComposerInput) return;
        let combined = '';
        for (let i = 0; i < ev.results.length; i++) {
          combined += ev.results[i][0].transcript;
        }
        if (combined.trim()) state.dictationGotWebSpeech = true;
        const prefix = state.dictationBaseText ? state.dictationBaseText + ' ' : '';
        orbComposerInput.value = (prefix + combined).trim();
        orbComposerInput.style.height = 'auto';
        orbComposerInput.style.height = Math.min(132, orbComposerInput.scrollHeight) + 'px';
        syncSendButtonState();
      };
      rec.onerror = function () {};
      rec.onend = function () {};
      rec.start();
      state.dictationRecognition = rec;
      showToast('Đang nghe — nói xong bấm lại nút Micro hoặc Gửi tin.');
    } catch (_e) {
      showToast('Đang thu giọng qua Micro — nói xong bấm lại nút Micro.');
    }
  }

  function toggleVoiceListening() {
    if (state.isEstop) {
      showToast('Không thể bật micro khi đang kích hoạt Dừng khẩn cấp.');
      return;
    }
    if (state.isVoiceActive) {
      stopInlineDictation();
      showToast('Đã dừng chép lời giọng nói.');
    } else {
      startInlineDictation();
    }
  }

  /* 5C. GIAO DIỆN THOẠI AI TRỰC TIẾP VỚI CON NGƯỜI (BAY CHÉO LÊN NỔI + /api/chat/stream + /api/tts) */
  function formatVoiceShortTime(ms) {
    const s = Math.max(0, Math.floor(ms / 1000));
    const mm = String(Math.floor(s / 60)).padStart(2, '0');
    const ss = String(s % 60).padStart(2, '0');
    return mm + ':' + ss;
  }

  function spawnDiagonalAscentParticles(sx, sy, dx, dy) {
    const count = 28;
    state.diagonalFlightStart = performance.now();
    state.diagonalFlightParticles = Array.from({ length: count }, function (_, i) {
      const progressOffset = (i / count) * 0.55;
      return {
        sx: sx,
        sy: sy,
        dx: dx,
        dy: dy,
        delay: progressOffset,
        jitterX: (Math.random() - 0.5) * 26,
        jitterY: (Math.random() - 0.5) * 26,
        r: 1.1 + Math.random() * 1.7,
        rgb: AMBIENT_PALETTE[i % 3]
      };
    });
  }

  function setLiveVoiceTurn(nextTurn, subtitleText) {
    const prevTurn = state.liveVoiceTurn;
    state.liveVoiceTurn = nextTurn;
    if (nextTurn === 'listening' && prevTurn !== 'listening') {
      state.liveNoiseSpec = null;
      state.liveNoiseSubBass = 0;
      state.liveVadWarmFrames = 0;
      state.liveNoteHoldStreak = 0;
      state.livePitchLagPrev = 0;
      state.liveEnvActiveHist = [];
      state.liveVoicedStreak = 0;
    }
    if (liveVoiceOverlay) liveVoiceOverlay.setAttribute('data-turn', nextTurn);
    const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;

    if (voiceTurnStateLabel && voiceTopDot) {
      if (nextTurn === 'listening') {
        voiceTurnStateLabel.textContent = lvCopy.listening;
        voiceTopDot.className = 'status-dot dot-sky';
      } else if (nextTurn === 'thinking') {
        voiceTurnStateLabel.textContent = lvCopy.thinking;
        voiceTopDot.className = 'status-dot dot-emerald';
      } else if (nextTurn === 'speaking') {
        voiceTurnStateLabel.textContent = lvCopy.speaking;
        voiceTopDot.className = 'status-dot dot-amber';
      } else if (nextTurn === 'muted') {
        voiceTurnStateLabel.textContent = lvCopy.muted;
        voiceTopDot.className = 'status-dot';
      }
    }

    if (typeof subtitleText === 'string' && voiceLiveTranscript) {
      voiceLiveTranscript.textContent = subtitleText;
    }
    syncSystemStatusUI();
  }

  function ensureLiveAudioGraphReady() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return null;
      if (!state.voiceAudioCtx || state.voiceAudioCtx.state === 'closed') {
        state.voiceAudioCtx = new AudioCtx();
      }
      if (state.voiceAudioCtx.state === 'suspended') {
        state.voiceAudioCtx.resume().catch(function (err) {
          recordClientDiag('audioCtxResume', err);
        });
      }
      return state.voiceAudioCtx;
    } catch (err) {
      recordClientDiag('ensureLiveAudioGraphReady', err);
      return null;
    }
  }

  function emitLiveEarconNodes(actx, kind) {
    try {
      const nowT = actx.currentTime;
      const osc = actx.createOscillator();
      const gain = actx.createGain();
      osc.type = 'sine';
      if (kind === 'open') {
        osc.frequency.setValueAtTime(520, nowT);
        osc.frequency.exponentialRampToValueAtTime(720, nowT + 0.09);
        gain.gain.setValueAtTime(0.001, nowT);
        gain.gain.linearRampToValueAtTime(0.055, nowT + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0008, nowT + 0.12);
        osc.connect(gain);
        gain.connect(actx.destination);
        osc.start(nowT);
        osc.stop(nowT + 0.13);
      } else if (kind === 'send') {
        osc.frequency.setValueAtTime(640, nowT);
        gain.gain.setValueAtTime(0.035, nowT);
        gain.gain.exponentialRampToValueAtTime(0.0008, nowT + 0.06);
        osc.connect(gain);
        gain.connect(actx.destination);
        osc.start(nowT);
        osc.stop(nowT + 0.065);
      } else if (kind === 'interrupt' || kind === 'close') {
        osc.frequency.setValueAtTime(460, nowT);
        osc.frequency.exponentialRampToValueAtTime(330, nowT + 0.08);
        gain.gain.setValueAtTime(0.036, nowT);
        gain.gain.exponentialRampToValueAtTime(0.0008, nowT + 0.09);
        osc.connect(gain);
        gain.connect(actx.destination);
        osc.start(nowT);
        osc.stop(nowT + 0.1);
      }
    } catch (err) {
      recordClientDiag('playLiveEarcon', err);
    }
  }

  function playLiveEarcon(kind) {
    if (!state.liveSpeakerOn) return;
    const actx = ensureLiveAudioGraphReady();
    if (!actx) return;
    if (actx.state === 'running') {
      emitLiveEarconNodes(actx, kind);
    } else if (actx.state === 'suspended') {
      actx.resume().then(function () {
        if (actx.state === 'running') emitLiveEarconNodes(actx, kind);
      }).catch(function (err) {
        recordClientDiag('earconResume', err);
      });
    }
  }

  function applyAudioOutputSink(audioEl) {
    if (!audioEl || !state.selectedSpeakerId || typeof audioEl.setSinkId !== 'function') return;
    try {
      const sinkPromise = audioEl.setSinkId(state.selectedSpeakerId);
      if (sinkPromise && typeof sinkPromise.catch === 'function') {
        sinkPromise.catch(function (err) {
          recordClientDiag('applyAudioOutputSink', err);
        });
      }
    } catch (err) {
      recordClientDiag('applyAudioOutputSinkSync', err);
    }
  }

  function refreshEffectiveStudioMediaVolume() {
    if (!state.studioMediaAudio) return;
    try {
      const defaultBase = (Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95) / 100) * 0.9;
      const baseVol = Math.max(0.05, Math.min(1, state.mediaVolumeOverride !== null ? Number(state.mediaVolumeOverride) : defaultBase));
      if (state.mediaDuckedForBotSpeech) {
        state.studioMediaAudio.volume = Math.min(0.16, baseVol * 0.22);
      } else if (state.mediaDuckedForUserVoice) {
        state.studioMediaAudio.volume = Math.min(0.20, baseVol * 0.26);
      } else {
        state.studioMediaAudio.volume = baseVol;
      }
    } catch (err) {
      recordClientDiag('refreshEffectiveStudioMediaVolume', err);
    }
  }

  function duckStudioMedia(ducked) {
    state.mediaDuckedForBotSpeech = Boolean(ducked);
    refreshEffectiveStudioMediaVolume();
  }

  function duckStudioMediaForUserVoice(holdMs) {
    if (!state.studioMediaAudio || state.studioMediaAudio.paused) return;
    state.mediaDuckedForUserVoice = true;
    refreshEffectiveStudioMediaVolume();
    if (state.mediaUserDuckTimer) clearTimeout(state.mediaUserDuckTimer);
    state.mediaUserDuckTimer = setTimeout(function () {
      state.mediaUserDuckTimer = null;
      if (!state.liveVadRecording) {
        state.mediaDuckedForUserVoice = false;
        refreshEffectiveStudioMediaVolume();
      }
    }, Math.max(320, Number(holdMs) || 2000));
  }

  function clearLiveFillerTimer() {
    if (state.liveFillerTimer) {
      clearTimeout(state.liveFillerTimer);
      state.liveFillerTimer = null;
    }
  }

  function stopDuplexAudioOutput() {
    if (Array.isArray(state.liveDuplexSources) && state.liveDuplexSources.length) {
      for (let i = 0; i < state.liveDuplexSources.length; i++) {
        try {
          state.liveDuplexSources[i].onended = null;
          state.liveDuplexSources[i].stop(0);
          state.liveDuplexSources[i].disconnect();
        } catch (_e) {}
      }
      state.liveDuplexSources = [];
    }
    state.liveDuplexNextTime = 0;
    state.liveDuplexSpeaking = false;
  }

  function cancelLiveSpeechOutput() {
    clearLiveFillerTimer();
    const hadActiveAudio = Boolean(state.voiceQueueSession || state.voiceAudioEl || state.voiceTtsSourceNode || state.liveWebAudioSpeaking || state.liveDuplexSpeaking);
    stopDuplexAudioOutput();
    if (hadActiveAudio) {
      state.liveSpeechEndedAt = Date.now();
    }
    duckStudioMedia(false);

    if (state.voiceTtsSourceNode) {
      try {
        state.voiceTtsSourceNode.onended = null;
        state.voiceTtsSourceNode.stop(0);
        state.voiceTtsSourceNode.disconnect();
      } catch (_e) {}
      state.voiceTtsSourceNode = null;
    }
    if (state.voiceTtsGainNode) {
      try { state.voiceTtsGainNode.disconnect(); } catch (_e) {}
      state.voiceTtsGainNode = null;
    }
    state.liveWebAudioSpeaking = false;

    if (state.voiceQueueSession) {
      state.voiceQueueSession.cancelled = true;
      const queued = state.voiceQueueSession.items || [];
      for (let i = 0; i < queued.length; i++) {
        const a = queued[i] && queued[i].audio;
        if (a) {
          try {
            a.onplaying = null;
            a.onended = null;
            a.onerror = null;
            a.pause();
            a.removeAttribute('src');
          } catch (err) {
            recordClientDiag('cancelQueueItem', err);
          }
        }
      }
      state.voiceQueueSession.items = [];
      state.voiceQueueSession = null;
    }
    if (state.voiceAbortController) {
      try { state.voiceAbortController.abort(); } catch (err) { recordClientDiag('abortVoiceTurn', err); }
      state.voiceAbortController = null;
    }
    if (state.liveSttAbortController) {
      try { state.liveSttAbortController.abort(); } catch (err) { recordClientDiag('abortLiveStt', err); }
      state.liveSttAbortController = null;
    }
    if (state.voiceSpeechTimer) {
      clearTimeout(state.voiceSpeechTimer);
      state.voiceSpeechTimer = null;
    }
    if (state.voiceAudioEl) {
      try {
        state.voiceAudioEl.onplaying = null;
        state.voiceAudioEl.onended = null;
        state.voiceAudioEl.onerror = null;
        state.voiceAudioEl.pause();
        state.voiceAudioEl.removeAttribute('src');
      } catch (err) {
        recordClientDiag('cancelActiveVoiceAudio', err);
      }
      state.voiceAudioEl = null;
    }
    if ('speechSynthesis' in window) {
      try { window.speechSynthesis.cancel(); } catch (err) { recordClientDiag('cancelSpeechSynthesis', err); }
    }
  }

  function returnToVoiceListeningPrompt() {
    if (!state.liveVoiceOpen || state.liveVoiceClosing) return;
    // Chỉ làm mới 2 khung (~80ms) sau khi Lumi dứt câu để bắt nhạy ngay từ âm tiết đầu tiên người dùng đáp lại
    state.liveVadWarmFrames = Math.min(Number(state.liveVadWarmFrames) || 0, 4);
    state.liveVoicedStreak = 0;
    const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
    setLiveVoiceTurn(
      state.liveMicMuted ? 'muted' : 'listening',
      state.liveMicMuted ? lvCopy.mutedHint : lvCopy.yourTurn
    );
  }

  function shouldUseFastLiveTts() {
    // Cho phep fast TTS trong Live Voice de phan hoi tuc thi
    const prov = String(state.ttsProvider || 'auto').toLowerCase();
    return prov === '' || prov === 'auto' || prov === 'edge_neural' || prov === 'edge' || prov === 'fast' || prov === 'turbo' || prov === 'google';
  }

  function getEffectiveTtsRate() {
    const base = Math.max(0.7, Math.min(1.4, Number(state.ttsRate) || 1.0));
    if (state.chatMode === 'practice') return Number(Math.max(0.72, base * 0.92).toFixed(2));
    if (state.chatMode === 'translate') return Number(Math.max(0.76, base * 0.96).toFixed(2));
    return Number(base.toFixed(2));
  }

  function buildStudioTtsUrl(sentenceText, langCode, opts) {
    const cfg = opts || {};
    const safeLang = langCode || state.lang || 'vi';
    const pitchVal = Math.round(Number(state.ttsPitchHz) || 0);
    const pitchParam = (pitchVal >= 0 ? '+' : '') + pitchVal + 'Hz';
    const effRate = cfg.rate !== undefined ? cfg.rate : getEffectiveTtsRate();
    const rawProv = String(state.ttsProvider || 'auto');
    const curStyle = String(state.ttsVoiceStyle || '');
    const isNgocHuyenLocked = isNgocHuyenVoiceActive(safeLang);
    const effStyle = isNgocHuyenLocked
      ? (curStyle.indexOf('ngoc_huyen') === 0 ? curStyle : 'ngoc_huyen')
      : curStyle;
    const useFast = Boolean(cfg.fast) && !isNgocHuyenLocked;
    const engineParam = isNgocHuyenLocked
      ? (effStyle === 'ngoc_huyen_edge' ? 'edge' : 'ngoc_huyen_neural')
      : (useFast && shouldUseFastLiveTts()
        ? 'auto'
        : (rawProv === 'edge_neural' ? 'edge' : (rawProv || 'auto')));
    let ttsUrl = '/api/tts?lang=' + encodeURIComponent(safeLang) +
      '&gender=' + encodeURIComponent(isNgocHuyenLocked ? 'nu' : (state.ttsGender || 'nu')) +
      '&engine=' + encodeURIComponent(engineParam) +
      '&rate=' + encodeURIComponent(String(effRate)) +
      '&pitch=' + encodeURIComponent(pitchParam) +
      '&text=' + encodeURIComponent(sentenceText);
    if (useFast) {
      ttsUrl += '&fast=1';
    }
    if (effStyle) ttsUrl += '&style=' + encodeURIComponent(effStyle);
    return ttsUrl;
  }

  function normalizeVoiceCompare(raw) {
    return String(raw || '')
      .toLowerCase()
      .replace(/đ/g, 'd')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\s]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function isUserInterruptCue(rawText) {
    const norm = normalizeVoiceCompare(rawText);
    if (!norm) return false;
    return /^(dung|dung lai|khoan|khoan da|doi da|doi chut|thoi|im|ngat|lumi oi|hey lumi|ok lumi|stop|wait|hold on|pause|ちょっと待って|止めて|잠깐|멈춰|停一下|等一下)\b/.test(norm);
  }

  const SHORT_HUMAN_AFFIRMATIONS = new Set([
    'co', 'khong', 'dung', 'sai', 'u', 'vang', 'da', 'roi', 'chua', 'tiep', 'ok', 'okay',
    'yes', 'no', 'yep', 'nope', 'sure', 'next', 'repeat', 'again',
    '好', '对', '行', '不', '好的', '네', '예', '아니요', '다음', 'はい', 'いいえ', '次'
  ]);

  const DIRECT_MEDIA_VOICE_CMD_RE = /^(?:lumi\s+|lumi\s+oi\s+|hey\s+lumi\s+|robot\s+)?(?:(?:cho|van|ha|bot)\s+)?(?:tat\s+nhac|dung\s+nhac|tam\s+dung(?:\s+nhac)?|ngung\s+nhac|tat\s+bai\s+hat|tat\s+mp3|phat\s+tiep(?:\s+nhac)?|mo\s+tiep(?:\s+nhac)?|tiep\s+tuc\s+nhac|bat\s+lai\s+nhac|mo\s+lai\s+nhac|doi\s+bai(?:\s+hat|\s+khac|\s+tiep(?:\s+theo)?)?|chuyen\s+bai(?:\s+khac|\s+tiep(?:\s+theo)?)?|qua\s+bai(?:\s+khac|\s+tiep(?:\s+theo)?)?|bai\s+tiep(?:\s+theo)?|bai\s+ke(?:\s+tiep)?|bai\s+khac|nhac\s+khac|doi\s+nhac|nho\s+nhac(?:\s+xuong|\s+lai|\s+bot)?|to\s+nhac(?:\s+len)?|(?:giam|tang|chinh)?\s*am\s+luong(?:\s+nhac|\s+xuong|\s+len|\s+ve|\s+muc)*(?:\s+\d{1,3}\s*(?:%|phan\s+tram)?)?|phat\s+lai\s+tu\s+dau|nghe\s+lai\s+tu\s+dau|tua\s+lai\s+tu\s+dau|(?:tua\s+di|tua\s+nhanh|tua\s+tiep|tua\s+lui|lui\s+lai|tua\s+toi|tua\s+den|tua)\s+[\d\sphutgiay]+|(?:them|xep\s+hang|mo\s+tiep|phat\s+tiep(?:\s+theo)?)\s+(?:bai\s+hat|ca\s+khuc|bai)\s+.+|(?:mo|bat|phat)\s+(?:bai|nhac|ca\s+khuc)\s+\S+.*|stop\s+music|pause\s+music|resume\s+music|replay\s+song|restart\s+song|next\s+(?:song|track)|skip\s+(?:song|track)|volume\s+(?:up|down|\d{1,3}))(?:\s+(?:mot\s+chut|chut|ti|mot\s+lat|di|nhe|nha|lumi|oi))*$/;

  function isDirectMediaVoiceCommand(rawText) {
    const norm = normalizeVoiceCompare(rawText);
    if (!norm) return false;
    return DIRECT_MEDIA_VOICE_CMD_RE.test(norm);
  }

  function hasExplicitWakeWord(normText) {
    if (!normText) return false;
    const wakeList = Array.isArray(state.tuningWakeWords) && state.tuningWakeWords.length
      ? state.tuningWakeWords
      : ['lumi', 'ban lumi', 'hey lumi', 'lumi oi'];
    return wakeList.some(function (w) {
      const nw = normalizeVoiceCompare(w);
      return nw && normText.indexOf(nw) !== -1;
    });
  }

  function isLikelyActiveSongLyricEcho(candidateText) {
    const cand = normalizeVoiceCompare(candidateText);
    if (!cand) return false;
    if (isUserInterruptCue(cand) || isDirectMediaVoiceCommand(cand) || hasExplicitWakeWord(cand)) {
      return false;
    }

    const isPlayingNow = Boolean(state.studioMediaAudio && !state.studioMediaAudio.paused && !state.studioMediaAudio.ended);
    if (isPlayingNow) state.mediaLastPlayingAt = Date.now();
    const recentlyPlayed = isPlayingNow || Boolean(state.mediaBarLoading && state.activeMediaTrack) || ((Date.now() - (state.mediaLastPlayingAt || 0)) < 2400);
    if (!recentlyPlayed || !state.activeMediaTrack) return false;

    const snippets = [];
    if (state.mediaLastLyricRendered && state.mediaLastLyricRendered !== state.mediaSpokenIntro) {
      snippets.push(state.mediaLastLyricRendered);
    }
    if (state.activeMediaTrack.title) snippets.push(state.activeMediaTrack.title);
    if (state.activeMediaTrack.artist) snippets.push(state.activeMediaTrack.artist);

    const lines = state.mediaLyricsLines;
    if (Array.isArray(lines) && lines.length > 0) {
      if (state.mediaLyricsSynced && state.studioMediaAudio) {
        const curT = Number(state.studioMediaAudio.currentTime) || 0;
        for (let i = 0; i < lines.length; i++) {
          const ln = lines[i];
          if (ln && typeof ln.t === 'number' && ln.text && ln.t >= (curT - 9.0) && ln.t <= (curT + 5.0)) {
            snippets.push(ln.text);
          }
        }
      } else {
        for (let i = 0; i < Math.min(lines.length, 40); i++) {
          if (lines[i] && lines[i].text) snippets.push(lines[i].text);
        }
      }
    }
    if (!snippets.length) return false;

    const lyricCorpus = normalizeVoiceCompare(snippets.join(' '));
    if (!lyricCorpus) return false;
    const candWords = cand.split(' ').filter(Boolean);
    if (candWords.length === 1 && SHORT_HUMAN_AFFIRMATIONS.has(cand)) {
      return false;
    }
    if (cand.length >= 4 && lyricCorpus.indexOf(cand) !== -1) {
      return true;
    }
    if (candWords.length >= 2) {
      const lyricSet = new Set(lyricCorpus.split(' ').filter(Boolean));
      let hit = 0;
      for (let w = 0; w < candWords.length; w++) {
        if (lyricSet.has(candWords[w])) hit += 1;
      }
      if ((hit / candWords.length) >= 0.58) return true;
    }
    return false;
  }

  function isLikelySelfEcho(candidateText) {
    const cand = normalizeVoiceCompare(candidateText);
    if (!cand) return true;
    if (isLikelyActiveSongLyricEcho(candidateText)) return true;
    const cooldownMs = Math.max(110, Math.min(900, Number(state.liveEchoCooldownMs) || 140));
    const isSpeakingOrCooldown = (state.liveVoiceTurn === 'speaking') || ((Date.now() - state.liveSpeechEndedAt) < cooldownMs);
    if (!isSpeakingOrCooldown) return false;
    if (isUserInterruptCue(cand)) return false;

    const candWords = cand.split(' ').filter(Boolean);
    const bot = normalizeVoiceCompare(state.liveLastBotSpokenText);

    if (candWords.length === 1 && SHORT_HUMAN_AFFIRMATIONS.has(cand)) {
      return Boolean(bot && (bot === cand || bot.endsWith(' ' + cand)));
    }
    if (bot && bot.indexOf(cand) !== -1) return true;
    if (candWords.length <= 1) {
      if (!bot) return false;
      const botWords = new Set(bot.split(' ').filter(Boolean));
      return botWords.has(cand);
    }

    if (bot) {
      const botSet = new Set(bot.split(' ').filter(Boolean));
      let overlap = 0;
      for (let i = 0; i < candWords.length; i++) {
        if (botSet.has(candWords[i])) overlap += 1;
      }
      const simRatio = Math.max(0.45, Math.min(0.95, (Number(state.liveEchoSimilarityPct) || 74) / 100));
      if ((overlap / candWords.length) >= simRatio) return true;
    }
    return false;
  }

  function passesWakeWordGate(rawText) {
    if (isLikelyActiveSongLyricEcho(rawText)) {
      return '';
    }
    const isMediaPlaying = Boolean(
      (state.studioMediaAudio && !state.studioMediaAudio.paused && !state.studioMediaAudio.ended) ||
      (state.mediaBarLoading && state.activeMediaTrack)
    );
    // Khi người dùng đã chủ động bật màn hình đàm thoại trực tiếp Lumi Live và không phát nhạc nền, luôn tiếp nhận lời nói tự nhiên
    if (state.liveVoiceOpen && !isMediaPlaying) {
      return rawText;
    }
    const needsWake = (state.tuningListenMode === 'WAKE_WORD') ||
      (isMediaPlaying && state.tuningMusicGuard && state.tuningWakeDuringMusic);
    if (!needsWake) return rawText;

    const now = Date.now();
    const followupMs = Math.max(5, Number(state.tuningFollowupSec) || 25) * 1000;
    if (now < state.liveFollowupUntil) {
      state.liveFollowupUntil = now + followupMs;
      return rawText;
    }

    // Khi đang mở nhạc ở chế độ AUTO_FREE: cho phép nói thẳng các lệnh điều khiển nhạc (Tắt nhạc, Đổi bài, Tạm dừng...) không cần gọi "Lumi ơi"
    if (state.tuningListenMode !== 'WAKE_WORD' && isMediaPlaying && isDirectMediaVoiceCommand(rawText)) {
      return rawText;
    }

    const norm = normalizeVoiceCompare(rawText);
    if (!hasExplicitWakeWord(norm)) {
      return '';
    }
    state.liveFollowupUntil = now + followupMs;
    return rawText;
  }

  function clearLiveEndpointTimer() {
    if (state.liveEndpointTimer) {
      clearTimeout(state.liveEndpointTimer);
      state.liveEndpointTimer = null;
    }
  }

  function clearLiveRecRestartTimer() {
    if (state.liveRecRestartTimer) {
      clearTimeout(state.liveRecRestartTimer);
      state.liveRecRestartTimer = null;
    }
  }

  const SILENT_UNLOCK_WAV_URI = 'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA';

  function unlockLiveAudioPlayback() {
    state.liveAudioUnlocked = true;
    const actx = ensureLiveAudioGraphReady();
    if (actx) {
      if (actx.state === 'suspended') {
        try { actx.resume().catch(function () {}); } catch (_e) {}
      }
      if (state.selectedSpeakerId && typeof actx.setSinkId === 'function') {
        try { actx.setSinkId(state.selectedSpeakerId).catch(function () {}); } catch (_e) {}
      }
    }
    if (typeof window.Audio === 'function') {
      try {
        if (!state.sharedUnlockedAudioEl) {
          const a = new Audio();
          a.preload = 'auto';
          state.sharedUnlockedAudioEl = a;
        }
        if (!state.sharedAudioGestureBlessed && (!state.voiceAudioEl || state.voiceAudioEl.paused)) {
          const el = state.sharedUnlockedAudioEl;
          el.src = SILENT_UNLOCK_WAV_URI;
          el.volume = 0.01;
          const p = el.play();
          if (p && typeof p.then === 'function') {
            p.then(function () {
              state.sharedAudioGestureBlessed = true;
            }).catch(function () {});
          } else {
            state.sharedAudioGestureBlessed = true;
          }
        }
      } catch (_e) {}
    }
  }

  function arrayBufferToDataAudioUrl(buf, mimeType) {
    const bytes = new Uint8Array(buf);
    let bin = '';
    const step = 4096;
    for (let i = 0; i < bytes.length; i += step) {
      const slice = bytes.subarray(i, Math.min(bytes.length, i + step));
      bin += String.fromCharCode.apply(null, slice);
    }
    return 'data:' + (mimeType || 'audio/mpeg') + ';base64,' + window.btoa(bin);
  }

  function splitTextForVoiceQueue(rawText) {
    const clean = String(rawText || '').replace(/\s+/g, ' ').trim().slice(0, 2400);
    if (!clean) return [];
    const rawParts = clean.split(/(?<=[.!?。！？])\s+/);
    const out = [];
    for (let i = 0; i < rawParts.length; i++) {
      const part = String(rawParts[i] || '').trim();
      if (!part) continue;
      if (part.length <= 240) {
        out.push(part);
      } else {
        const sub = part.split(/(?<=[,;:])\s+/);
        let acc = '';
        for (let j = 0; j < sub.length; j++) {
          if (acc && (acc.length + sub[j].length + 1) > 220) {
            out.push(acc);
            acc = sub[j];
          } else {
            acc = acc ? (acc + ' ' + sub[j]) : sub[j];
          }
        }
        if (acc) out.push(acc);
      }
    }
    return out.length ? out : [clean];
  }

  function createLiveVoiceStreamQueue(defaultLang, onAllDone) {
    const MAX_PRELOAD_AHEAD = 3;
    const session = {
      cancelled: false,
      streamDone: false,
      playing: false,
      finished: false,
      enqueuedCount: 0,
      items: []
    };
    state.voiceQueueSession = session;

    function finishOnce() {
      if (session.finished) return;
      session.finished = true;
      state.liveSpeechEndedAt = Date.now();
      duckStudioMedia(false);
      if (state.voiceQueueSession === session) state.voiceQueueSession = null;
      if (!session.cancelled && typeof onAllDone === 'function') onAllDone();
    }

    function prepareItemAudio(item) {
      if (!item || item.audioPrepared || state.ttsProvider === 'browser_native' || (typeof navigator !== 'undefined' && navigator.onLine === false)) return;
      item.audioPrepared = true;
      try {
        const bakedRate = getEffectiveTtsRate();
        const useFast = shouldUseFastLiveTts();
        const ttsUrl = buildStudioTtsUrl(item.text, item.lang, {
          fast: useFast,
          rate: bakedRate
        });
        item.ttsUrl = ttsUrl;
        item.bakedRate = bakedRate;
        item.useFast = useFast;
        const fetchOnce = function (extraFast) {
          const targetUrl = extraFast ? (ttsUrl + (ttsUrl.indexOf('&fast=') === -1 ? '&fast=1' : '')) : ttsUrl;
          return fetch(targetUrl, { headers: studioApiHeaders() }).then(function (resp) {
            if (!resp.ok) return null;
            const mime = resp.headers.get('Content-Type') || 'audio/mpeg';
            return resp.arrayBuffer().then(function (ab) {
              return (ab && ab.byteLength > 200) ? { ab: ab, mime: mime } : null;
            });
          });
        };
        item.fetchPromise = fetchOnce(false).then(function (res) {
          if (res) return res;
          return new Promise(function (resolve) { setTimeout(resolve, 180); }).then(function () { return fetchOnce(true); });
        }).catch(function () {
          return new Promise(function (resolve) { setTimeout(resolve, 180); }).then(function () { return fetchOnce(true); });
        }).catch(function (err) {
          recordClientDiag('fetchTtsBuffer', err);
          return null;
        });
      } catch (err) {
        recordClientDiag('prepareItemAudio', err);
        item.fetchPromise = Promise.resolve(null);
      }
    }

    function preloadLookaheadWindow() {
      const limit = Math.min(session.items.length, MAX_PRELOAD_AHEAD);
      for (let i = 0; i < limit; i++) {
        prepareItemAudio(session.items[i]);
      }
    }

    function playBrowserSegment(text, lang, nextCb) {
      if (session.cancelled || !state.liveSpeakerOn) {
        nextCb();
        return;
      }
      const isOnlineMode = (typeof navigator === 'undefined' || navigator.onLine !== false);
      if (isOnlineMode && state.ttsProvider !== 'browser_native') {
        phatAmThanhDuPhongLocal(text, lang || defaultLang || 'vi', nextCb);
        return;
      }
      if ('speechSynthesis' in window) {
        let settled = false;
        let watchdog = null;
        const doneOnce = function () {
          if (settled) return;
          settled = true;
          if (watchdog) clearTimeout(watchdog);
          nextCb();
        };
        try {
          if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn !== 'speaking') {
            setLiveVoiceTurn('speaking');
          }
          const utter = new SpeechSynthesisUtterance(text);
          const bcp = getBcp47(lang || defaultLang || 'vi');
          utter.lang = bcp;
          utter.rate = Math.max(1.05, getEffectiveTtsRate());
          utter.pitch = Math.max(0.6, Math.min(1.4, 1.0 + (Number(state.ttsPitchHz) || 0) * 0.03));
          utter.volume = Math.max(0, Math.min(1, (Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95)) / 100));
          const cachedVoice = getCachedSpeechVoice(bcp);
          if (!cachedVoice && bcp.toLowerCase().startsWith('vi')) {
            phatAmThanhDuPhongLocal(text, lang || defaultLang || 'vi', doneOnce);
            return;
          }
          if (cachedVoice) utter.voice = cachedVoice;
          state.activeBrowserUtterance = utter;
          utter.onend = doneOnce;
          utter.onerror = doneOnce;
          watchdog = setTimeout(doneOnce, Math.max(4500, text.length * 135));
          window.speechSynthesis.speak(utter);
          return;
        } catch (err) {
          recordClientDiag('playBrowserSegment', err);
          doneOnce();
          return;
        }
      }
      nextCb();
    }

    function pump() {
      if (session.cancelled || session.playing) return;
      if (!session.items.length) {
        if (session.streamDone) finishOnce();
        return;
      }
      if (!state.liveSpeakerOn) {
        session.items = [];
        if (session.streamDone) finishOnce();
        return;
      }
      session.playing = true;
      duckStudioMedia(true);
      const item = session.items.shift();
      prepareItemAudio(item);
      preloadLookaheadWindow();

      const advance = function () {
        session.playing = false;
        state.liveWebAudioSpeaking = false;
        if (state.voiceAudioEl && state.voiceAudioEl === item.audio) state.voiceAudioEl = null;
        if (session.cancelled) return;
        const pauseMs = Math.max(0, Number(item.pauseAfterMs) || 0);
        if (pauseMs > 0 && session.items.length > 0) {
          state.voiceSpeechTimer = setTimeout(function () {
            if (!session.cancelled) pump();
          }, pauseMs);
        } else {
          pump();
        }
      };

      if (state.ttsProvider === 'browser_native') {
        playBrowserSegment(item.text, item.lang, advance);
        return;
      }

      (async function playFetchedTtsItem() {
        const fetched = item.fetchPromise ? await item.fetchPromise : null;
        if (session.cancelled || !state.liveSpeakerOn) {
          advance();
          return;
        }
        if (!fetched || !fetched.ab) {
          if (state.ttsProvider === 'browser_native' || (typeof navigator !== 'undefined' && navigator.onLine === false)) {
            playBrowserSegment(item.text, item.lang, advance);
          } else {
            phatAmThanhDuPhongLocal(item.text, item.lang, advance);
          }
          return;
        }

        const volNorm = Math.max(0.15, Math.min(1, (Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95)) / 100));
        const actx = ensureLiveAudioGraphReady();
        const needsElemSink = Boolean(state.selectedSpeakerId && actx && typeof actx.setSinkId !== 'function');

        if (actx && !needsElemSink && typeof actx.decodeAudioData === 'function') {
          try {
            if (actx.state === 'suspended') {
              await Promise.race([
                actx.resume().catch(function () {}),
                new Promise(function (r) { setTimeout(r, 220); })
              ]);
            }
            if (actx.state === 'running') {
              if (state.selectedSpeakerId && typeof actx.setSinkId === 'function') {
                try {
                  await Promise.race([
                    actx.setSinkId(state.selectedSpeakerId).catch(function () {}),
                    new Promise(function (r) { setTimeout(r, 180); })
                  ]);
                } catch (_e) {}
              }
              const decodedBuf = await Promise.race([
                actx.decodeAudioData(fetched.ab.slice(0)),
                new Promise(function (_, rej) { setTimeout(function () { rej(new Error('DECODE_TIMEOUT')); }, 1600); })
              ]);
              if (session.cancelled || !state.liveSpeakerOn) {
                advance();
                return;
              }
              const effPlayRate = item.useFast ? (item.bakedRate || 1.0) : 1.0;
              const srcNode = actx.createBufferSource();
              srcNode.buffer = decodedBuf;
              srcNode.playbackRate.value = effPlayRate;
              const gainNode = actx.createGain();
              gainNode.gain.value = volNorm;
              srcNode.connect(gainNode);
              gainNode.connect(actx.destination);

              state.voiceTtsSourceNode = srcNode;
              state.voiceTtsGainNode = gainNode;
              state.liveWebAudioSpeaking = true;
              clearLiveFillerTimer();
              if (!session.cancelled && state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn !== 'speaking') {
                setLiveVoiceTurn('speaking');
              }
              let nodeSettled = false;
              let nodeWatchdog = null;
              const settleNode = function () {
                if (nodeSettled) return;
                nodeSettled = true;
                if (nodeWatchdog) clearTimeout(nodeWatchdog);
                if (state.voiceTtsSourceNode === srcNode) state.voiceTtsSourceNode = null;
                if (state.voiceTtsGainNode === gainNode) state.voiceTtsGainNode = null;
                try { srcNode.disconnect(); gainNode.disconnect(); } catch (_e) {}
                advance();
              };
              srcNode.onended = settleNode;
              const durMs = Math.max(4000, Math.ceil(((decodedBuf.duration || 2.5) / Math.max(0.5, effPlayRate)) * 1000) + 1500);
              nodeWatchdog = setTimeout(settleNode, durMs);
              srcNode.start(0);
              return;
            }
          } catch (waErr) {
            recordClientDiag('webAudioTtsDecodeFallback', waErr);
          }
        }

        // Dự phòng qua phần tử Audio tái sử dụng đã mở khóa cùng data:audio/mpeg;base64
        try {
          const audio = state.sharedUnlockedAudioEl || new Audio();
          item.audio = audio;
          state.voiceAudioEl = audio;
          audio.src = arrayBufferToDataAudioUrl(fetched.ab, fetched.mime);
          audio._bakedRate = item.bakedRate || 1.0;
          audio.playbackRate = item.useFast ? (item.bakedRate || 1.0) : 1.0;
          audio.volume = volNorm;
          applyAudioOutputSink(audio);
          audio.onplaying = function () {
            clearLiveFillerTimer();
            if (!session.cancelled && state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn !== 'speaking') {
              setLiveVoiceTurn('speaking');
            }
          };
          audio.onended = advance;
          audio.onerror = function () {
            if (state.voiceAudioEl === audio) state.voiceAudioEl = null;
            if (state.ttsProvider === 'browser_native' || (typeof navigator !== 'undefined' && navigator.onLine === false)) {
              playBrowserSegment(item.text, item.lang, advance);
            } else {
              advance();
            }
          };
          const playPromise = audio.play();
          if (playPromise && typeof playPromise.catch === 'function') {
            playPromise.catch(function (err) {
              recordClientDiag('ttsAudioPlayFallback', err);
              if (state.voiceAudioEl === audio) state.voiceAudioEl = null;
              if (state.ttsProvider === 'browser_native' || (typeof navigator !== 'undefined' && navigator.onLine === false)) {
                playBrowserSegment(item.text, item.lang, advance);
              } else {
                advance();
              }
            });
          }
        } catch (elErr) {
          recordClientDiag('ttsElemFallback', elErr);
          if (state.ttsProvider === 'browser_native' || (typeof navigator !== 'undefined' && navigator.onLine === false)) {
            playBrowserSegment(item.text, item.lang, advance);
          } else {
            advance();
          }
        }
      })();
    }

    function enqueue(sentenceText, langCode, segOpts) {
      if (session.cancelled || !state.liveSpeakerOn) return;
      const trimmed = String(sentenceText || '').trim().slice(0, 360);
      if (!trimmed) return;
      const safeLang = langCode || defaultLang || state.lang || 'vi';
      const pauseAfterMs = (segOpts && segOpts.pauseAfterMs) ? Number(segOpts.pauseAfterMs) : 0;
      const newItem = {
        text: trimmed,
        lang: safeLang,
        pauseAfterMs: pauseAfterMs,
        audio: null,
        audioPrepared: false
      };
      session.enqueuedCount += 1;
      session.items.push(newItem);
      preloadLookaheadWindow();
      pump();
    }

    function markStreamDone(fallbackSpokenText, fallbackLang, speechSegments) {
      if (session.cancelled) return;
      const effPrimaryLang = fallbackLang || defaultLang || state.lang || 'vi';
      const keepSingleNgocHuyenVoice = (effPrimaryLang === 'vi') && (
        state.ttsProvider === 'ngoc_huyen_neural' ||
        String(state.ttsVoiceStyle || '').indexOf('ngoc_huyen') === 0 ||
        state.personaStyle === 'ngoc_huyen'
      );
      if (session.enqueuedCount === 0 && state.liveSpeakerOn) {
        if (!keepSingleNgocHuyenVoice && Array.isArray(speechSegments) && speechSegments.length > 1) {
          for (let s = 0; s < speechSegments.length; s++) {
            const seg = speechSegments[s];
            if (seg && seg.text) {
              enqueue(seg.text, seg.lang || effPrimaryLang, {
                pauseAfterMs: s < speechSegments.length - 1 ? 160 : 0
              });
            }
          }
        } else if (fallbackSpokenText) {
          const parts = splitTextForVoiceQueue(fallbackSpokenText);
          for (let i = 0; i < parts.length; i++) {
            enqueue(parts[i], effPrimaryLang);
          }
        }
      }
      session.streamDone = true;
      pump();
    }

    return {
      enqueue: enqueue,
      markStreamDone: markStreamDone,
      isCancelled: function () { return session.cancelled; }
    };
  }

  /* 5C-2. TRÌNH PHÁT NHẠC MP3 ĐA SẮC (CHAT + LUMI LIVE), LỜI CHẠY ĐỒNG BỘ & LIVE VISION PIP */
  function formatMediaClock(sec) {
    const total = Math.max(0, Math.floor(Number(sec) || 0));
    const mins = Math.floor(total / 60);
    const rem = total % 60;
    return (mins < 10 ? '0' + mins : String(mins)) + ':' + (rem < 10 ? '0' + rem : String(rem));
  }

  function applyChatMp3LyricLine(nextLine, forceFresh) {
    const clean = String(nextLine || '').replace(/\s+/g, ' ').trim();
    if (!clean || !chatMp3LyricText) return;
    if (!forceFresh && clean === state.mediaLastLyricRendered) return;
    state.mediaLastLyricRendered = clean;

    chatMp3LyricText.classList.remove('is-scrolling');
    chatMp3LyricText.classList.remove('is-fresh');
    chatMp3LyricText.style.removeProperty('--lyric-scroll-dist');
    chatMp3LyricText.style.removeProperty('--lyric-scroll-dur');
    chatMp3LyricText.textContent = clean;
    void chatMp3LyricText.offsetWidth;
    chatMp3LyricText.classList.add('is-fresh');

    requestAnimationFrame(function () {
      if (!chatMp3LyricViewport || !chatMp3LyricText || state.mediaLastLyricRendered !== clean) return;
      const viewW = chatMp3LyricViewport.clientWidth || 0;
      const textW = chatMp3LyricText.scrollWidth || 0;
      if (viewW > 40 && textW > viewW + 8) {
        const dist = -(textW - viewW + 18);
        const durSec = Math.max(5.5, Math.min(16, Math.abs(dist) / 34 + 3.6));
        chatMp3LyricText.classList.remove('is-fresh');
        chatMp3LyricText.style.setProperty('--lyric-scroll-dist', dist + 'px');
        chatMp3LyricText.style.setProperty('--lyric-scroll-dur', durSec.toFixed(1) + 's');
        chatMp3LyricText.classList.add('is-scrolling');
      }
    });
  }

  function updateMediaProgressAndLyric() {
    const audio = state.studioMediaAudio;
    const track = state.activeMediaTrack;
    if (!audio || !track) return;

    const curSec = Number(audio.currentTime) || 0;
    const rawDur = Number(audio.duration);
    const durSec = (Number.isFinite(rawDur) && rawDur > 0) ? rawDur : (Number(track.duration_sec) || 0);

    if (chatMp3Time) {
      chatMp3Time.textContent = formatMediaClock(curSec) + ' / ' + (durSec > 0 ? formatMediaClock(durSec) : '--:--');
    }
    if (chatMp3ProgressFill) {
      const pct = durSec > 0 ? Math.max(0, Math.min(100, (curSec / durSec) * 100)) : 0;
      chatMp3ProgressFill.style.width = pct.toFixed(2) + '%';
      if (chatMp3ProgressTrack) chatMp3ProgressTrack.setAttribute('aria-valuenow', String(Math.round(pct)));
    }

    if (audio.paused && !state.mediaBarLoading && curSec > 0.05) {
      return;
    }

    const lines = state.mediaLyricsLines;
    let targetLine = '';
    if (Array.isArray(lines) && lines.length > 0) {
      const lookahead = curSec + 0.22;
      if (lookahead < lines[0].t) {
        targetLine = state.mediaSpokenIntro
          ? (state.mediaSpokenIntro + '  ·  Giai điệu mở đầu: ' + (track.title || 'Đang phát'))
          : ('Giai điệu mở đầu: ' + (track.title || 'Đang phát') + (track.artist ? (' · ' + track.artist) : ''));
      } else {
        let activeIdx = 0;
        for (let i = 0; i < lines.length; i++) {
          if (lines[i].t <= lookahead) activeIdx = i;
          else break;
        }
        targetLine = lines[activeIdx] && lines[activeIdx].text ? lines[activeIdx].text : '';
      }
    } else {
      const baseIntro = state.mediaSpokenIntro || ('Lumi đang phát bài ' + (track.title || 'nhạc') + ' cho bạn thư giãn');
      const songCredit = (track.title || 'Nhạc trực tuyến') + (track.artist ? (' — ' + track.artist) : '');
      targetLine = (Math.floor(curSec / 9) % 2 === 0) ? baseIntro : ('Đang phát: ' + songCredit);
    }

    if (targetLine) {
      applyChatMp3LyricLine(targetLine, false);
    }
  }

  function tickChatMp3Visualizer(now) {
    if (!chatMp3Bar || chatMp3Bar.hidden || !chatMp3EqSpans || !chatMp3EqSpans.length) return;
    if (now - state.mediaEqLastTick < 42) return;
    state.mediaEqLastTick = now;

    const isPlaying = Boolean(
      state.studioMediaAudio &&
      !state.studioMediaAudio.paused &&
      !state.studioMediaAudio.ended &&
      state.studioMediaAudio.readyState >= 2
    );
    for (let i = 0; i < chatMp3EqSpans.length; i++) {
      let lv = 0.2;
      if (isPlaying) {
        const w1 = Math.sin(now * 0.0085 + i * 0.68) * 0.34;
        const w2 = Math.sin(now * 0.0145 - i * 0.43) * 0.24;
        const w3 = Math.cos(now * 0.0052 + i * 1.1) * 0.14;
        lv = Math.max(0.18, Math.min(1, 0.52 + w1 + w2 + w3));
      } else if (state.mediaBarLoading) {
        lv = Math.max(0.18, Math.min(0.75, 0.38 + Math.sin(now * 0.007 + i * 0.55) * 0.22));
      }
      chatMp3EqSpans[i].style.setProperty('--eq-level', lv.toFixed(2));
    }
  }

  function mountMp3BarToActiveStage() {
    if (!chatMp3Bar) return;
    const inLiveStage = Boolean(state.liveVoiceOpen && !state.liveVoiceClosing);
    const targetSlot = inLiveStage ? liveVoiceMp3Slot : chatMp3HomeSlot;
    if (targetSlot && chatMp3Bar.parentNode !== targetSlot) {
      targetSlot.appendChild(chatMp3Bar);
    }
  }

  function syncLiveMediaBarUI() {
    const hasMedia = Boolean((state.activeMediaTrack && state.studioMediaAudio) || state.mediaBarLoading);
    const isPaused = Boolean(state.studioMediaAudio && state.studioMediaAudio.paused && !state.mediaBarLoading);
    const titleStr = (state.activeMediaTrack && state.activeMediaTrack.title) || 'Đang phát nhạc';
    const artistStr = (state.activeMediaTrack && state.activeMediaTrack.artist) ? (' · ' + state.activeMediaTrack.artist) : '';

    mountMp3BarToActiveStage();
    if (liveVoiceMediaBar) {
      // Dùng chung thanh MP3 đa sắc #chatMp3Bar (có sóng nhạc 12 vạch & lời chạy) trên cả Chat lẫn Lumi Live
      liveVoiceMediaBar.hidden = true;
    }

    if (chatMp3Bar) {
      if (!hasMedia) {
        chatMp3Bar.hidden = true;
        chatMp3Bar.classList.remove('is-paused');
        if (body) body.removeAttribute('data-media-bar');
      } else {
        chatMp3Bar.hidden = false;
        chatMp3Bar.classList.toggle('is-paused', isPaused);
        if (body) body.setAttribute('data-media-bar', 'open');
        if (chatMp3Title) {
          chatMp3Title.textContent = titleStr + artistStr;
        }
        if (chatMp3Badge) {
          const baseBadge = state.mediaBarLoading ? 'Đang tải' : (isPaused ? 'Tạm dừng' : 'Đang phát');
          const qCount = Array.isArray(state.mediaQueue) ? state.mediaQueue.length : 0;
          chatMp3Badge.textContent = qCount > 0 ? (baseBadge + ' · Hàng đợi: ' + qCount) : baseBadge;
        }
        if (btnChatMp3Toggle) {
          btnChatMp3Toggle.textContent = isPaused ? 'Phát tiếp' : 'Tạm dừng';
          btnChatMp3Toggle.disabled = Boolean(state.mediaBarLoading && !state.studioMediaAudio);
        }
        updateMediaProgressAndLyric();
      }
    }
  }

  function stopStudioMediaPlayback() {
    state.mediaReqSeq += 1;
    state.mediaBarLoading = false;
    state.mediaQueue = [];
    state.mediaPreResolvedNext = null;
    if (state.mediaPreResolveTimer) {
      clearTimeout(state.mediaPreResolveTimer);
      state.mediaPreResolveTimer = null;
    }
    state.mediaLyricsLines = [];
    state.mediaLyricsSynced = false;
    state.mediaLastLyricRendered = '';
    if (state.studioMediaAudio) {
      try {
        state.studioMediaAudio.ontimeupdate = null;
        state.studioMediaAudio.onloadedmetadata = null;
        state.studioMediaAudio.onplay = null;
        state.studioMediaAudio.onpause = null;
        state.studioMediaAudio.onended = null;
        state.studioMediaAudio.onerror = null;
        state.studioMediaAudio.pause();
        state.studioMediaAudio.removeAttribute('src');
      } catch (err) {
        recordClientDiag('stopStudioMediaPlayback', err);
      }
      state.studioMediaAudio = null;
    }
    state.activeMediaTrack = null;
    if (chatMp3ProgressFill) chatMp3ProgressFill.style.width = '0%';
    if (chatMp3Time) chatMp3Time.textContent = '00:00 / 00:00';
    syncLiveMediaBarUI();
  }

  function toggleStudioMediaPlayback() {
    if (!state.studioMediaAudio) return;
    if (state.studioMediaAudio.paused) {
      state.studioMediaAudio.play().then(syncLiveMediaBarUI).catch(function (err) {
        recordClientDiag('resumeStudioMedia', err);
      });
    } else {
      state.studioMediaAudio.pause();
      syncLiveMediaBarUI();
    }
  }

  async function fetchLyricsForActiveTrack(track, query, mySeq) {
    if (!track || mySeq !== state.mediaReqSeq) return;
    const url = '/api/media/lyrics?tid=' + encodeURIComponent(track.track_id || '') +
      '&title=' + encodeURIComponent(track.title || '') +
      '&artist=' + encodeURIComponent(track.artist || '') +
      '&duration=' + encodeURIComponent(String(track.duration_sec || 0)) +
      '&q=' + encodeURIComponent(query || '');
    try {
      const resp = await fetch(url, { headers: studioApiHeaders() });
      const data = await resp.json().catch(function () { return null; });
      if (mySeq !== state.mediaReqSeq || !state.activeMediaTrack) return;
      if (resp.ok && data && Array.isArray(data.lines) && data.lines.length > 0) {
        state.mediaLyricsLines = data.lines;
        state.mediaLyricsSynced = Boolean(data.synced);
        updateMediaProgressAndLyric();
      }
    } catch (err) {
      recordClientDiag('fetchLyricsForActiveTrack', err);
    }
  }

  async function playResolvedStudioMedia(actObj, spokenHint) {
    const query = String((actObj && (actObj.query || actObj.title)) || '').trim();
    const artist = String((actObj && actObj.artist) || '').trim();
    const isNext = Boolean(actObj && actObj.is_next);
    if (!query && !isNext) return;

    const mySeq = ++state.mediaReqSeq;
    state.mediaBarLoading = true;
    state.mediaLyricsLines = [];
    state.mediaLyricsSynced = false;
    state.mediaLastLyricRendered = '';
    const cleanSpoken = String(spokenHint || '').replace(/\s+/g, ' ').trim();
    if (cleanSpoken) {
      state.mediaSpokenIntro = cleanSpoken;
    } else if (!state.mediaSpokenIntro || isNext) {
      state.mediaSpokenIntro = isNext
        ? 'Lumi đang chuyển sang bài hát kế tiếp cho bạn...'
        : ('Lumi đang mở ' + ((actObj && actObj.title) || query || 'nhạc') + ' cho bạn thư giãn...');
    }

    if (state.studioMediaAudio) {
      try {
        state.studioMediaAudio.ontimeupdate = null;
        state.studioMediaAudio.onended = null;
        state.studioMediaAudio.onerror = null;
        state.studioMediaAudio.pause();
      } catch (err) {
        recordClientDiag('replaceMediaAudioPre', err);
      }
    }
    state.activeMediaTrack = {
      track_id: '',
      title: (actObj && actObj.title) || query || 'Đang tìm bài hát...',
      artist: artist,
      duration_sec: 0,
      query: query
    };
    if (chatMp3ProgressFill) chatMp3ProgressFill.style.width = '0%';
    if (chatMp3Time) chatMp3Time.textContent = '00:00 / --:--';
    syncLiveMediaBarUI();
    applyChatMp3LyricLine(state.mediaSpokenIntro, true);

    let resolveUrl = (actObj && actObj.resolve_url) || '';
    if (!resolveUrl) {
      resolveUrl = '/api/media/resolve?q=' + encodeURIComponent(query || 'vpop ballad official audio') +
        (artist ? '&artist=' + encodeURIComponent(artist) : '') +
        (isNext ? '&next=1' : '') +
        (state.playedMediaIds.length ? '&exclude=' + encodeURIComponent(state.playedMediaIds.slice(-12).join(',')) : '') +
        (state.playedMediaTitles.length ? '&exclude_titles=' + encodeURIComponent(state.playedMediaTitles.slice(-12).join('||')) : '');
    }

    try {
      let track = (actObj && actObj._preResolvedTrack) || null;
      if (!track) {
        const resp = await fetch(resolveUrl, { headers: studioApiHeaders() });
        const json = await resp.json().catch(function () { return {}; });
        if (mySeq !== state.mediaReqSeq) return;

        if (resp.ok && json && (json.track_id || json.stream_url)) {
          track = json;
        } else if (actObj && actObj.stream_url) {
          track = {
            track_id: '',
            title: actObj.title || query,
            artist: artist,
            duration_sec: 0,
            stream_url: actObj.stream_url
          };
        }
      }
      if (!track) {
        state.mediaBarLoading = false;
        stopStudioMediaPlayback();
        showToast((json && json.error) || 'Không tìm thấy nguồn nhạc phù hợp.');
        return;
      }

      if (state.studioMediaAudio) {
        try {
          state.studioMediaAudio.onended = null;
          state.studioMediaAudio.onerror = null;
          state.studioMediaAudio.pause();
        } catch (err) {
          recordClientDiag('replaceMediaAudio', err);
        }
      }

      const streamUrl = track.stream_url || (track.track_id ? ('/api/media/stream?tid=' + encodeURIComponent(track.track_id)) : ('/api/media/stream?q=' + encodeURIComponent(query)));
      const mediaAudio = new Audio(streamUrl);
      mediaAudio.preload = 'auto';
      applyAudioOutputSink(mediaAudio);
      state.studioMediaAudio = mediaAudio;
      state.mediaBarLoading = false;
      state.activeMediaTrack = {
        track_id: track.track_id || '',
        title: track.title || (actObj && actObj.title) || query,
        artist: track.artist || artist,
        duration_sec: Number(track.duration_sec) || 0,
        query: query
      };
      if (track.track_id && state.playedMediaIds.indexOf(track.track_id) === -1) {
        state.playedMediaIds.push(track.track_id);
      }
      if (state.activeMediaTrack.title && state.playedMediaTitles.indexOf(state.activeMediaTrack.title) === -1) {
        state.playedMediaTitles.push(state.activeMediaTrack.title);
      }
      duckStudioMedia(state.liveVoiceTurn === 'speaking');
      syncLiveMediaBarUI();
      if (actObj && actObj._preResolvedLyrics && Array.isArray(actObj._preResolvedLyrics.lines) && actObj._preResolvedLyrics.lines.length) {
        state.mediaLyricsLines = actObj._preResolvedLyrics.lines;
        state.mediaLyricsSynced = Boolean(actObj._preResolvedLyrics.synced);
        updateMediaProgressAndLyric();
      } else {
        fetchLyricsForActiveTrack(state.activeMediaTrack, query, mySeq);
      }

      mediaAudio.onplay = function () {
        if (mySeq !== state.mediaReqSeq) return;
        syncLiveMediaBarUI();
        schedulePreResolveNextMedia();
      };
      mediaAudio.onpause = function () {
        if (mySeq !== state.mediaReqSeq) return;
        syncLiveMediaBarUI();
      };
      mediaAudio.onloadedmetadata = function () {
        if (mySeq !== state.mediaReqSeq) return;
        updateMediaProgressAndLyric();
      };
      mediaAudio.ontimeupdate = function () {
        if (mySeq !== state.mediaReqSeq) return;
        updateMediaProgressAndLyric();
      };
      mediaAudio.onended = function () {
        if (mySeq !== state.mediaReqSeq) return;
        playNextStudioMedia();
      };
      mediaAudio.onerror = function (err) {
        if (mySeq !== state.mediaReqSeq) return;
        recordClientDiag('studioMediaAudioError', err);
        if (!actObj || !actObj._retriedStreamOnce) {
          const retryObj = Object.assign({}, actObj || {}, {
            query: query || (track && track.title) || 'nhạc trẻ việt nam',
            resolve_url: '',
            _preResolvedTrack: null,
            _retriedStreamOnce: true
          });
          playResolvedStudioMedia(retryObj, 'Đang kết nối sang nguồn phát dự phòng...');
          return;
        }
        showToast('Luồng nhạc tạm thời không khả dụng.');
        stopStudioMediaPlayback();
      };
      const playProm = mediaAudio.play();
      if (playProm && typeof playProm.catch === 'function') {
        playProm.catch(function (err) {
          recordClientDiag('studioMediaAutoplayBlocked', err);
          syncLiveMediaBarUI();
        });
      }
    } catch (err) {
      if (mySeq !== state.mediaReqSeq) return;
      recordClientDiag('playResolvedStudioMedia', err);
      stopStudioMediaPlayback();
      showToast('Không thể kết nối bộ phát nhạc Lumi.');
    }
  }

  async function preFetchTrackAndLyrics(resolveUrl, queryHint) {
    try {
      const resp = await fetch(resolveUrl);
      const track = await resp.json().catch(function () { return null; });
      if (!resp.ok || !track || !(track.track_id || track.stream_url)) return null;
      let lyrics = null;
      try {
        const lyrUrl = '/api/media/lyrics?tid=' + encodeURIComponent(track.track_id || '') +
          '&title=' + encodeURIComponent(track.title || '') +
          '&artist=' + encodeURIComponent(track.artist || '') +
          '&duration=' + encodeURIComponent(String(track.duration_sec || 0)) +
          '&q=' + encodeURIComponent(queryHint || '');
        const lResp = await fetch(lyrUrl);
        const lData = await lResp.json().catch(function () { return null; });
        if (lResp.ok && lData && Array.isArray(lData.lines) && lData.lines.length > 0) {
          lyrics = lData;
        }
      } catch (_e) {}
      return { track: track, lyrics: lyrics };
    } catch (_e) {
      return null;
    }
  }

  function schedulePreResolveNextMedia() {
    if (state.mediaPreResolveTimer) clearTimeout(state.mediaPreResolveTimer);
    const snapSeq = state.mediaReqSeq;
    state.mediaPreResolveTimer = setTimeout(async function () {
      state.mediaPreResolveTimer = null;
      if (snapSeq !== state.mediaReqSeq || (!state.activeMediaTrack && !state.mediaQueue.length)) return;

      if (state.mediaQueue.length > 0) {
        const head = state.mediaQueue[0];
        if (head && !head._preResolvedTrack && !head._resolving) {
          head._resolving = true;
          const qUrl = head.resolve_url || ('/api/media/resolve?q=' + encodeURIComponent(head.query || head.title || 'vpop ballad'));
          const bundle = await preFetchTrackAndLyrics(qUrl, head.query || head.title);
          head._resolving = false;
          if (bundle && bundle.track) {
            head._preResolvedTrack = bundle.track;
            head._preResolvedLyrics = bundle.lyrics;
          }
        }
        return;
      }

      if (state.mediaPreResolvedNext) return;
      const cur = state.activeMediaTrack || {};
      const nextQuery = cur.query || cur.title || 'vpop ballad official audio';
      const nextUrl = '/api/media/resolve?q=' + encodeURIComponent(nextQuery) +
        (cur.artist ? '&artist=' + encodeURIComponent(cur.artist) : '') +
        '&next=1' +
        (state.playedMediaIds.length ? '&exclude=' + encodeURIComponent(state.playedMediaIds.slice(-12).join(',')) : '') +
        (state.playedMediaTitles.length ? '&exclude_titles=' + encodeURIComponent(state.playedMediaTitles.slice(-12).join('||')) : '');
      const bundle = await preFetchTrackAndLyrics(nextUrl, nextQuery);
      if (snapSeq === state.mediaReqSeq && bundle && bundle.track) {
        state.mediaPreResolvedNext = {
          query: nextQuery,
          artist: bundle.track.artist || cur.artist || '',
          title: bundle.track.title || nextQuery,
          is_next: true,
          _preResolvedTrack: bundle.track,
          _preResolvedLyrics: bundle.lyrics
        };
      }
    }, 750);
  }

  function enqueueStudioMediaTrack(actObj, spokenHint) {
    if (!actObj || typeof actObj !== 'object') return;
    const hasActive = Boolean((state.activeMediaTrack && state.studioMediaAudio) || state.mediaBarLoading);
    if (!hasActive) {
      playResolvedStudioMedia(actObj, spokenHint);
      return;
    }
    const qItem = {
      title: String(actObj.title || actObj.query || 'Bài hát tiếp theo').trim(),
      artist: String(actObj.artist || '').trim(),
      query: String(actObj.query || actObj.title || '').trim(),
      resolve_url: String(actObj.resolve_url || '').trim(),
      _preResolvedTrack: null,
      _preResolvedLyrics: null,
      _resolving: false
    };
    state.mediaQueue.push(qItem);
    syncLiveMediaBarUI();
    showToast('Đã xếp "' + qItem.title + '" vào hàng đợi (' + state.mediaQueue.length + ' bài).');
    schedulePreResolveNextMedia();
  }

  function playNextStudioMedia() {
    if (state.mediaQueue.length > 0) {
      const nextQueued = state.mediaQueue.shift();
      syncLiveMediaBarUI();
      playResolvedStudioMedia(nextQueued, 'Đang phát bài trong hàng đợi: ' + (nextQueued.title || ''));
      return;
    }
    if (state.mediaPreResolvedNext && state.mediaPreResolvedNext._preResolvedTrack) {
      const readyNext = state.mediaPreResolvedNext;
      state.mediaPreResolvedNext = null;
      playResolvedStudioMedia(readyNext, 'Chuyển nhanh sang: ' + (readyNext.title || 'bài kế tiếp'));
      return;
    }
    const cur = state.activeMediaTrack || {};
    playResolvedStudioMedia({
      query: cur.query || cur.title || 'vpop ballad official audio',
      artist: cur.artist || '',
      is_next: true
    }, 'Đang chuyển sang bài kế tiếp cho bạn...');
  }

  function executeSingleStudioAction(act, spokenHint, skipSecondary) {
    if (!act || typeof act !== 'object') return;
    const actType = String(act.type || '').toUpperCase();
    if (actType === 'OPEN_MEDIA') {
      state.mediaPreResolvedNext = null;
      playResolvedStudioMedia(act, spokenHint);
    } else if (actType === 'QUEUE_MEDIA') {
      enqueueStudioMediaTrack(act, spokenHint);
    } else if (actType === 'STOP_MEDIA') {
      if (String(act.status || '').toUpperCase() === 'PAUSED') {
        if (state.studioMediaAudio && !state.studioMediaAudio.paused) {
          state.studioMediaAudio.pause();
          if (spokenHint) applyChatMp3LyricLine(spokenHint, true);
          syncLiveMediaBarUI();
        }
      } else {
        stopStudioMediaPlayback();
      }
    } else if (actType === 'RESUME_MEDIA') {
      if (state.studioMediaAudio && state.studioMediaAudio.paused) {
        if (spokenHint) state.mediaSpokenIntro = String(spokenHint).trim();
        state.studioMediaAudio.play().then(syncLiveMediaBarUI).catch(function (err) {
          recordClientDiag('actionResumeMedia', err);
        });
      }
    } else if (actType === 'SET_MEDIA_VOLUME') {
      const volPct = Number(act.volume_pct !== undefined ? act.volume_pct : act.volume);
      const deltaPct = Number(act.delta_pct);
      const defaultBase = (Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95) / 100) * 0.9;
      const curBase = state.mediaVolumeOverride !== null ? Number(state.mediaVolumeOverride) : defaultBase;
      if (Number.isFinite(volPct)) {
        state.mediaVolumeOverride = Math.max(0.05, Math.min(1, volPct > 1 ? volPct / 100 : volPct));
        refreshEffectiveStudioMediaVolume();
      } else if (Number.isFinite(deltaPct)) {
        state.mediaVolumeOverride = Math.max(0.05, Math.min(1, curBase + (deltaPct / 100)));
        refreshEffectiveStudioMediaVolume();
      }
    } else if (actType === 'SEEK_MEDIA') {
      if (state.studioMediaAudio) {
        const audio = state.studioMediaAudio;
        const dur = (Number.isFinite(audio.duration) && audio.duration > 0)
          ? audio.duration
          : (Number(state.activeMediaTrack && state.activeMediaTrack.duration_sec) || 3600);
        const mode = String(act.mode || '').toLowerCase();
        if (mode === 'restart') {
          audio.currentTime = 0;
          if (audio.paused) audio.play().catch(function () {});
        } else if (mode === 'absolute' && Number.isFinite(Number(act.position_sec))) {
          audio.currentTime = Math.max(0, Math.min(Math.max(0, dur - 1), Number(act.position_sec)));
        } else if (Number.isFinite(Number(act.delta_sec))) {
          audio.currentTime = Math.max(0, Math.min(Math.max(0, dur - 1), (Number(audio.currentTime) || 0) + Number(act.delta_sec)));
        }
        updateMediaProgressAndLyric();
      }
    } else if (actType === 'SWITCH_LANGUAGE' && act.lang) {
      applyStudioLanguage(String(act.lang).toLowerCase().slice(0, 2), true);
    } else if (actType === 'CHANGE_VOICE') {
      if (act.gender === 'nam' || act.gender === 'nu') state.ttsGender = act.gender;
      if (act.style) {
        state.ttsVoiceStyle = String(act.style);
        if (String(act.style).indexOf('ngoc_huyen') === 0) {
          state.ttsProvider = 'ngoc_huyen_neural';
          state.personaStyle = 'ngoc_huyen';
        }
      }
      saveAudioPrefs();
      syncQuickSettingsUI();
    } else if (actType === 'OPEN_SCREEN_SHARE') {
      openLiveScreenSharePip();
    } else if (actType === 'OPEN_CAMERA') {
      if (state.liveVoiceOpen) openLiveVisionPip();
      else openDualCameraOverlay();
    }
    if (!skipSecondary && act.secondary_action && typeof act.secondary_action === 'object') {
      executeSingleStudioAction(act.secondary_action, spokenHint, false);
    }
  }

  function executeStudioAction(payload, spokenHint) {
    if (!payload || typeof payload !== 'object') return;
    const hint = spokenHint || payload.display_text || payload.reply || payload.text || '';
    if (Array.isArray(payload.actions) && payload.actions.length > 0) {
      for (let i = 0; i < payload.actions.length; i++) {
        executeSingleStudioAction(payload.actions[i], hint, true);
      }
    } else {
      const act = payload.action || (payload.type ? payload : null);
      if (act) executeSingleStudioAction(act, hint, false);
    }
    const intentStr = String(payload.intent || '').toLowerCase();
    if (intentStr.indexOf('language_switch') !== -1 && payload.detected_lang && payload.detected_lang !== state.lang) {
      applyStudioLanguage(payload.detected_lang, true);
    }
  }

  const PIP_SIZE_PRESETS = [
    { label: 'Nhỏ', w: 224, h: 140 },
    { label: 'Vừa', w: 304, h: 190 },
    { label: 'Lớn', w: 456, h: 285 }
  ];

  function clampPipGeometry(left, top, width, height) {
    const vw = Math.max(320, window.innerWidth || 1280);
    const vh = Math.max(320, window.innerHeight || 720);
    const maxW = Math.max(184, Math.min(740, vw - 16));
    const maxH = Math.max(118, Math.min(520, vh - 110));
    const w = Math.round(Math.max(184, Math.min(maxW, Number(width) || 288)));
    const h = Math.round(Math.max(118, Math.min(maxH, Number(height) || Math.round(w * 0.625))));
    const clampedLeft = Math.round(Math.max(8, Math.min(vw - w - 8, Number(left))));
    const clampedTop = Math.round(Math.max(8, Math.min(vh - h - 8, Number(top))));
    return { left: clampedLeft, top: clampedTop, width: w, height: h };
  }

  function applyLivePipGeometry(opts) {
    if (!liveVoiceVisionPip) return;
    const cfg = opts || {};
    const vw = Math.max(320, window.innerWidth || 1280);
    const defaultW = vw <= 640 ? 216 : (state.livePipWidth || 304);
    const defaultH = vw <= 640 ? 136 : (state.livePipHeight || 190);
    const curLeft = (state.livePipCustomPos && state.livePipLeft !== null)
      ? state.livePipLeft
      : (vw - defaultW - (vw <= 640 ? 12 : 24));
    const curTop = (state.livePipCustomPos && state.livePipTop !== null)
      ? state.livePipTop
      : (vw <= 640 ? 66 : 76);
    const nextW = cfg.width !== undefined ? cfg.width : defaultW;
    const nextH = cfg.height !== undefined ? cfg.height : defaultH;
    const nextL = cfg.left !== undefined ? cfg.left : curLeft;
    const nextT = cfg.top !== undefined ? cfg.top : curTop;
    const g = clampPipGeometry(nextL, nextT, nextW, nextH);
    state.livePipWidth = g.width;
    state.livePipHeight = g.height;
    if (cfg.left !== undefined || cfg.top !== undefined || state.livePipCustomPos) {
      state.livePipCustomPos = true;
      state.livePipLeft = g.left;
      state.livePipTop = g.top;
      liveVoiceVisionPip.style.left = g.left + 'px';
      liveVoiceVisionPip.style.top = g.top + 'px';
      liveVoiceVisionPip.style.right = 'auto';
    }
    liveVoiceVisionPip.style.width = g.width + 'px';
    liveVoiceVisionPip.style.height = g.height + 'px';
    if (liveVoicePipSizeLabel) {
      liveVoicePipSizeLabel.textContent = g.width + ' × ' + g.height;
    }
  }

  function cycleLivePipSizePreset() {
    state.livePipSizePresetIdx = (Number(state.livePipSizePresetIdx || 0) + 1) % PIP_SIZE_PRESETS.length;
    const preset = PIP_SIZE_PRESETS[state.livePipSizePresetIdx];
    const rect = liveVoiceVisionPip ? liveVoiceVisionPip.getBoundingClientRect() : null;
    let nextLeft = state.livePipLeft;
    let nextTop = state.livePipTop;
    if (rect && rect.width > 0) {
      // Giữ neo phải-trên mượt khi chưa kéo hoặc neo tâm khi đã kéo
      nextLeft = state.livePipCustomPos
        ? (rect.left + (rect.width - preset.w) * 0.5)
        : (window.innerWidth - preset.w - (window.innerWidth <= 640 ? 12 : 24));
      nextTop = rect.top;
    }
    applyLivePipGeometry({ left: nextLeft, top: nextTop, width: preset.w, height: preset.h });
    if (btnLiveVisionSizeCycle) {
      btnLiveVisionSizeCycle.textContent = preset.label;
    }
  }

  function animateOpenLivePipFrame() {
    if (!liveVoiceVisionPip) return;
    if (state.livePipCloseTimer) {
      clearTimeout(state.livePipCloseTimer);
      state.livePipCloseTimer = null;
    }
    state.livePipClosing = false;
    liveVoiceVisionPip.classList.remove('is-closing');
    const wasHidden = liveVoiceVisionPip.hidden;
    liveVoiceVisionPip.hidden = false;
    applyLivePipGeometry({});
    if (wasHidden || !liveVoiceVisionPip.classList.contains('is-open')) {
      liveVoiceVisionPip.classList.remove('is-open');
      void liveVoiceVisionPip.offsetWidth;
      requestAnimationFrame(function () {
        if (state.livePipOpen && !state.livePipClosing && liveVoiceVisionPip) {
          liveVoiceVisionPip.classList.add('is-open');
        }
      });
    }
  }

  function renderLivePipSimulatedOptics(now) {
    if (!state.livePipOpen || state.livePipHasWebcam || !liveVoiceCamSim || !liveVoiceCamSimCtx) return;
    const cw = liveVoiceCamSim.width || 360;
    const ch = liveVoiceCamSim.height || 225;
    const sec = now * 0.001;
    const g = liveVoiceCamSimCtx.createRadialGradient(cw * 0.5, ch * 0.5, 12, cw * 0.5, ch * 0.5, cw * 0.68);
    g.addColorStop(0, '#132038');
    g.addColorStop(0.6, '#0b1222');
    g.addColorStop(1, '#060911');
    liveVoiceCamSimCtx.fillStyle = g;
    liveVoiceCamSimCtx.fillRect(0, 0, cw, ch);

    const cx = cw * 0.5;
    const cy = ch * 0.5;
    const pulse = Math.sin(sec * 2.1) * 4;
    liveVoiceCamSimCtx.strokeStyle = 'rgba(56, 189, 248, 0.34)';
    liveVoiceCamSimCtx.lineWidth = 1.3;
    liveVoiceCamSimCtx.beginPath();
    liveVoiceCamSimCtx.arc(cx, cy, 48 + pulse, 0, Math.PI * 2);
    liveVoiceCamSimCtx.stroke();

    liveVoiceCamSimCtx.strokeStyle = 'rgba(168, 85, 247, 0.28)';
    liveVoiceCamSimCtx.beginPath();
    liveVoiceCamSimCtx.arc(cx, cy, 26 - pulse * 0.5, 0, Math.PI * 2);
    liveVoiceCamSimCtx.stroke();

    const scanY = ((sec * 48) % ch);
    const sg = liveVoiceCamSimCtx.createLinearGradient(0, scanY - 8, 0, scanY + 8);
    sg.addColorStop(0, 'rgba(56, 189, 248, 0)');
    sg.addColorStop(0.5, 'rgba(56, 189, 248, 0.35)');
    sg.addColorStop(1, 'rgba(56, 189, 248, 0)');
    liveVoiceCamSimCtx.fillStyle = sg;
    liveVoiceCamSimCtx.fillRect(0, scanY - 8, cw, 16);
  }

  async function openLiveVisionPip() {
    if (!liveVoiceVisionPip) return;
    // Giải phóng ngay luồng Camera kép nếu đang giữ khóa phần cứng webcam
    if (state.mediaStream) {
      try { stopDualWebcam(); } catch (_e) {}
    }
    if (state.livePipStream && state.livePipMode === 'screen') {
      state.livePipStream.getTracks().forEach(function (t) { t.onended = null; t.stop(); });
      state.livePipStream = null;
    }
    state.livePipOpen = true;
    state.livePipMode = 'camera';
    liveVoiceVisionPip.setAttribute('data-pip-mode', 'camera');
    if (btnVoiceSwitchCam) btnVoiceSwitchCam.setAttribute('aria-pressed', 'true');
    if (btnVoiceScreenShare) btnVoiceScreenShare.setAttribute('aria-pressed', 'false');
    animateOpenLivePipFrame();

    if (state.livePipStream) {
      state.livePipHasWebcam = true;
      if (liveVoiceCamVideo) liveVoiceCamVideo.hidden = false;
      if (liveVoiceCamSim) liveVoiceCamSim.hidden = true;
      return;
    }
    if (liveVoicePipBadge) liveVoicePipBadge.textContent = 'Đang mở ống kính...';
    if (navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === 'function') {
      let vStream = null;
      try {
        vStream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
          audio: false
        });
      } catch (firstErr) {
        recordClientDiag('openLiveVisionPipPrimary', firstErr);
        try {
          vStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        } catch (fallbackErr) {
          recordClientDiag('openLiveVisionPipWebcam', fallbackErr);
        }
      }
      if (vStream) {
        if (!state.livePipOpen || !state.liveVoiceOpen || state.livePipMode !== 'camera') {
          vStream.getTracks().forEach(function (t) { t.stop(); });
          return;
        }
        state.livePipStream = vStream;
        state.livePipHasWebcam = true;
        if (liveVoiceCamSim) liveVoiceCamSim.hidden = true;
        if (liveVoiceCamVideo) {
          liveVoiceCamVideo.hidden = false;
          liveVoiceCamVideo.srcObject = vStream;
          liveVoiceCamVideo.play().catch(function (err) { recordClientDiag('pipVideoPlay', err); });
        }
        if (liveVoicePipBadge) liveVoicePipBadge.textContent = 'Ống kính trực tiếp';
        return;
      }
    }
    state.livePipHasWebcam = false;
    if (liveVoiceCamVideo) liveVoiceCamVideo.hidden = true;
    if (liveVoiceCamSim) liveVoiceCamSim.hidden = false;
    if (liveVoicePipBadge) liveVoicePipBadge.textContent = 'Quang học mô phỏng';
  }

  async function openLiveScreenSharePip() {
    if (!liveVoiceVisionPip) return false;
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getDisplayMedia !== 'function') {
      showToast('Trình duyệt hiện tại không hỗ trợ API Chia sẻ màn hình (getDisplayMedia).');
      return false;
    }
    try {
      const dStream = await navigator.mediaDevices.getDisplayMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 15, max: 30 } },
        audio: true
      });
      try {
        const tabAudioTracks = dStream.getAudioTracks ? dStream.getAudioTracks() : [];
        if (tabAudioTracks.length && state.voiceAudioCtx && state.voiceAnalyser) {
          const tabSrc = state.voiceAudioCtx.createMediaStreamSource(new MediaStream(tabAudioTracks));
          const tabGain = state.voiceAudioCtx.createGain();
          tabGain.gain.value = 0.65;
          tabSrc.connect(tabGain);
          tabGain.connect(state.voiceAnalyser);
        }
      } catch (_tabAudioErr) {}
      if (!state.liveVoiceOpen || state.liveVoiceClosing) {
        dStream.getTracks().forEach(function (t) { t.stop(); });
        return false;
      }
      if (state.livePipStream) {
        state.livePipStream.getTracks().forEach(function (t) { t.onended = null; t.stop(); });
      }
      state.livePipOpen = true;
      state.livePipMode = 'screen';
      state.livePipStream = dStream;
      state.livePipHasWebcam = true;
      liveVoiceVisionPip.setAttribute('data-pip-mode', 'screen');
      if (liveVoiceCamSim) liveVoiceCamSim.hidden = true;
      if (liveVoiceCamVideo) liveVoiceCamVideo.hidden = false;
      animateOpenLivePipFrame();
      if (btnVoiceSwitchCam) btnVoiceSwitchCam.setAttribute('aria-pressed', 'false');
      if (btnVoiceScreenShare) btnVoiceScreenShare.setAttribute('aria-pressed', 'true');
      if (liveVoicePipBadge) liveVoicePipBadge.textContent = 'Chia sẻ màn hình';

      const vTrack = dStream.getVideoTracks && dStream.getVideoTracks()[0];
      if (vTrack) {
        vTrack.onended = function () {
          if (state.livePipMode === 'screen') {
            closeLiveVisionPip();
          }
        };
      }
      if (liveVoiceCamVideo) {
        liveVoiceCamVideo.srcObject = dStream;
        liveVoiceCamVideo.play().catch(function (err) { recordClientDiag('screenShareVideoPlay', err); });
      }
      showToast('Đã bật Chia sẻ màn hình — bạn có thể kéo và chỉnh kích cỡ khung tùy ý.');
      return true;
    } catch (err) {
      recordClientDiag('openLiveScreenSharePip', err);
      if (btnVoiceScreenShare) btnVoiceScreenShare.setAttribute('aria-pressed', 'false');
      return false;
    }
  }

  function closeLiveVisionPip(immediate) {
    state.livePipOpen = false;
    state.livePipMode = '';
    state.livePipHasWebcam = false;
    if (btnVoiceSwitchCam) btnVoiceSwitchCam.setAttribute('aria-pressed', 'false');
    if (btnVoiceScreenShare) btnVoiceScreenShare.setAttribute('aria-pressed', 'false');
    if (state.livePipStream) {
      state.livePipStream.getTracks().forEach(function (t) { t.onended = null; t.stop(); });
      state.livePipStream = null;
    }
    if (liveVoiceVisionPip) {
      if (state.livePipCloseTimer) {
        clearTimeout(state.livePipCloseTimer);
        state.livePipCloseTimer = null;
      }
      liveVoiceVisionPip.removeAttribute('data-dragging');
      liveVoiceVisionPip.removeAttribute('data-resizing');
      if (immediate || liveVoiceVisionPip.hidden) {
        state.livePipClosing = false;
        liveVoiceVisionPip.classList.remove('is-open', 'is-closing');
        liveVoiceVisionPip.removeAttribute('data-pip-mode');
        liveVoiceVisionPip.hidden = true;
        if (liveVoiceCamVideo) liveVoiceCamVideo.srcObject = null;
      } else {
        state.livePipClosing = true;
        liveVoiceVisionPip.classList.remove('is-open');
        liveVoiceVisionPip.classList.add('is-closing');
        state.livePipCloseTimer = setTimeout(function () {
          state.livePipCloseTimer = null;
          state.livePipClosing = false;
          if (!state.livePipOpen && liveVoiceVisionPip) {
            liveVoiceVisionPip.classList.remove('is-closing');
            liveVoiceVisionPip.removeAttribute('data-pip-mode');
            liveVoiceVisionPip.hidden = true;
            if (liveVoiceCamVideo) liveVoiceCamVideo.srcObject = null;
          }
        }, 240);
      }
    }
  }

  function toggleLiveVisionPip() {
    if (state.livePipOpen && state.livePipMode === 'camera') closeLiveVisionPip();
    else openLiveVisionPip();
  }

  function toggleLiveScreenSharePip() {
    if (state.livePipOpen && state.livePipMode === 'screen') closeLiveVisionPip();
    else openLiveScreenSharePip();
  }

  function captureLiveVisionPipDataUrl() {
    const isScreen = state.livePipMode === 'screen';
    const w = isScreen ? 1152 : 640;
    const h = isScreen ? 648 : 480;
    const snap = document.createElement('canvas');
    snap.width = w;
    snap.height = h;
    const sctx = snap.getContext('2d');
    sctx.fillStyle = '#0c1220';
    sctx.fillRect(0, 0, w, h);
    if (liveVoiceCamVideo && state.livePipStream && liveVoiceCamVideo.readyState >= 2) {
      sctx.drawImage(liveVoiceCamVideo, 0, 0, w, h);
    } else {
      const cx = w * 0.5;
      const cy = h * 0.5;
      const grad = sctx.createRadialGradient(cx, cy, 20, cx, cy, Math.min(w, h) * 0.55);
      grad.addColorStop(0, '#1e293b');
      grad.addColorStop(1, '#090d16');
      sctx.fillStyle = grad;
      sctx.fillRect(0, 0, w, h);
      sctx.strokeStyle = 'rgba(56, 189, 248, 0.45)';
      sctx.lineWidth = 2;
      sctx.beginPath();
      sctx.arc(cx, cy, 86, 0, Math.PI * 2);
      sctx.stroke();
    }
    return snap.toDataURL('image/jpeg', isScreen ? 0.86 : 0.84);
  }

  async function evaluateLivePronunciation(spokenText, targetHint) {
    if (!liveVoicePronCard || state.chatMode !== 'practice' || !spokenText) return;
    try {
      const resp = await fetch('/api/pedagogy/assessment', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          spoken_text: spokenText,
          target_text: targetHint || spokenText,
          lang: state.lang
        })
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok || !state.liveVoiceOpen || state.chatMode !== 'practice') return;
      const score = Math.round(Number(json.accuracy_score !== undefined ? json.accuracy_score : (json.score || 0)));
      const grade = json.grade ? (' · Hạng ' + json.grade) : '';
      const tip = (Array.isArray(json.phonetic_tips) && json.phonetic_tips[0]) || json.feedback || 'Phát âm rõ ràng, hãy giữ nhịp tự nhiên.';
      if (liveVoicePronScore) liveVoicePronScore.textContent = 'Điểm phát âm: ' + score + '/100' + grade;
      if (liveVoicePronDetail) liveVoicePronDetail.textContent = String(tip).slice(0, 140);
      liveVoicePronCard.hidden = false;
    } catch (err) {
      recordClientDiag('evaluateLivePronunciation', err);
    }
  }

  function clearLiveCoalesceTimer() {
    if (state.liveCoalesceTimer) {
      clearTimeout(state.liveCoalesceTimer);
      state.liveCoalesceTimer = null;
    }
  }

  const BARE_WAKE_LEADIN_RE = /^(?:alo|ơi|này|ê)?\s*(?:lumi|bạn\s+lumi|robot\s+lumi|hey\s+lumi)\s*[.,!?…]*\s*(?:ơi|à|ạ|nha|nhé|hả)?\s*[.,!?…]*$/i;

  function queueOrCommitLiveUtterance(rawText, sourceTag) {
    if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
    const frag = String(rawText || '').replace(/\s+/g, ' ').trim();
    if (!frag) return;
    if (isLikelySelfEcho(frag)) return;

    const merged = state.liveCoalescedPrefix
      ? (state.liveCoalescedPrefix + ' ' + frag).replace(/\s+/g, ' ').trim()
      : frag;

    // Chỉ chờ ngắn 320ms khi người dùng mới gọi độc tiếng "Lumi ơi" chưa kèm câu hỏi;
    // Mọi câu nói khác (kể cả câu ngắn 1-3 từ như "Xin chào", "Mấy giờ rồi", "Tắt nhạc") đều chốt trả lời NGAY LẬP TỨC!
    if (BARE_WAKE_LEADIN_RE.test(merged)) {
      state.liveCoalescedPrefix = merged;
      if (voiceUserLastLine) {
        const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
        voiceUserLastLine.textContent = lvCopy.userPrefix + merged + '...';
        voiceUserLastLine.hidden = false;
      }
      clearLiveCoalesceTimer();
      let waitRetries = 0;
      const tryFlushLeadIn = function () {
        if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) {
          state.liveCoalescedPrefix = '';
          return;
        }
        if (state.liveVadRecording && waitRetries < 3) {
          waitRetries += 1;
          state.liveCoalesceTimer = setTimeout(tryFlushLeadIn, 280);
          return;
        }
        const readyText = state.liveCoalescedPrefix;
        state.liveCoalescedPrefix = '';
        if (readyText) commitLiveVoiceUtterance(readyText, sourceTag);
      };
      state.liveCoalesceTimer = setTimeout(tryFlushLeadIn, 320);
      return;
    }

    clearLiveCoalesceTimer();
    state.liveCoalescedPrefix = '';
    commitLiveVoiceUtterance(merged, sourceTag);
  }

  function int16ToBase64(int16Arr) {
    if (!int16Arr || !int16Arr.length) return '';
    const bytes = new Uint8Array(int16Arr.buffer, int16Arr.byteOffset, int16Arr.byteLength);
    let bin = '';
    const step = 4096;
    for (let i = 0; i < bytes.length; i += step) {
      const slice = bytes.subarray(i, Math.min(bytes.length, i + step));
      bin += String.fromCharCode.apply(null, slice);
    }
    return btoa(bin);
  }

  function scheduleDuplexPcm24kChunk(b64Data, sampleRate) {
    if (!b64Data || !state.liveSpeakerOn || !state.liveVoiceOpen || state.liveVoiceClosing) return;
    const actx = ensureLiveAudioGraphReady();
    if (!actx) return;
    try {
      const bin = atob(b64Data);
      const byteLen = bin.length - (bin.length % 2);
      if (byteLen < 4) return;
      const sampleCount = byteLen >> 1;
      const sr = Number(sampleRate) || 24000;
      const audioBuf = actx.createBuffer(1, sampleCount, sr);
      const chData = audioBuf.getChannelData(0);
      for (let i = 0; i < sampleCount; i++) {
        const lo = bin.charCodeAt(i * 2);
        const hi = bin.charCodeAt(i * 2 + 1);
        let val = (hi << 8) | lo;
        if (val >= 0x8000) val -= 0x10000;
        chData[i] = val / 32768.0;
      }

      const src = actx.createBufferSource();
      src.buffer = audioBuf;
      if ((state.personaStyle === 'ngoc_huyen' || String(state.ttsVoiceStyle || '').indexOf('ngoc_huyen') === 0) && src.detune) {
        src.detune.value = 165;
      }
      const gainNode = actx.createGain();
      gainNode.gain.value = Math.max(0.15, Math.min(1, (Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95)) / 100));
      src.connect(gainNode);
      gainNode.connect(actx.destination);

      const nowT = actx.currentTime;
      const startAt = Math.max(nowT + 0.018, state.liveDuplexNextTime || 0);
      state.liveDuplexNextTime = startAt + audioBuf.duration;
      state.liveDuplexSpeaking = true;
      duckStudioMedia(true);
      if (state.liveVoiceTurn !== 'speaking') {
        setLiveVoiceTurn('speaking');
      }

      state.liveDuplexSources.push(src);
      src.onended = function () {
        const idx = state.liveDuplexSources.indexOf(src);
        if (idx !== -1) state.liveDuplexSources.splice(idx, 1);
        if (state.liveDuplexSources.length === 0) {
          state.liveDuplexSpeaking = false;
          state.liveSpeechEndedAt = Date.now();
          duckStudioMedia(false);
          if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn === 'speaking') {
            returnToVoiceListeningPrompt();
          }
        }
      };
      src.start(startAt);
    } catch (err) {
      recordClientDiag('scheduleDuplexPcm24kChunk', err);
    }
  }

  function clearLiveWsFallbackTimer() {
    if (state.liveWsFallbackSttTimer) {
      clearTimeout(state.liveWsFallbackSttTimer);
      state.liveWsFallbackSttTimer = null;
    }
    state.livePendingWsFallbackBlob = null;
  }

  function closeLiveWebSocketBridge() {
    clearLiveWsFallbackTimer();
    state.liveWsReady = false;
    state.liveWsStreamingClip = false;
    if (state.liveWs) {
      const ws = state.liveWs;
      state.liveWs = null;
      try {
        ws.onopen = null;
        ws.onmessage = null;
        ws.onerror = null;
        ws.onclose = null;
        ws.close();
      } catch (_e) {}
    }
  }

  function openLiveWebSocketBridge() {
    closeLiveWebSocketBridge();
    if (!state.liveVoiceOpen || state.liveVoiceClosing || typeof window.WebSocket === 'undefined') return;
    const wsProto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsMode = (state.ttsProvider === 'gemini_4_live' && !isNgocHuyenVoiceActive()) ? 'duplex' : 'transcribe';
    state.liveWsMode = wsMode;
    const wsUrl = wsProto + '//' + window.location.host +
      '/api/live/ws?mode=' + encodeURIComponent(wsMode) +
      '&lang=' + encodeURIComponent(state.lang || 'vi') +
      '&persona=' + encodeURIComponent(state.personaStyle || 'ngoc_huyen');
    try {
      const ws = new WebSocket(wsUrl);
      state.liveWs = ws;
      ws.onmessage = function (ev) {
        if (state.liveWs !== ws || !state.liveVoiceOpen || state.liveVoiceClosing) return;
        let msg = null;
        try { msg = JSON.parse(ev.data); } catch (_e) { return; }
        if (!msg || typeof msg !== 'object') return;

        if (msg.type === 'ready') {
          state.liveWsReady = true;
          // Chỉ tắt Chrome WebSpeech khi chạy chế độ duplex âm thanh 2 chiều hoặc đang dùng Micro phụ ngoài IN[0];
          // Ở chế độ mặc định (transcribe), giữ Chrome WebSpeech chạy SONG SONG với Live WS/VAD để nhận chữ tức thì <150ms!
          if (state.liveWsMode === 'duplex' || state.usingNonDefaultMic) {
            state.liveVadMode = true;
            if (state.voiceRecognition) {
              try {
                state.voiceRecognition.onend = null;
                state.voiceRecognition.onerror = null;
                state.voiceRecognition.abort();
              } catch (_e) {}
              state.voiceRecognition = null;
            }
          }
        } else if (msg.type === 'standby') {
          state.liveWsReady = true;
        } else if (msg.type === 'fallback') {
          state.liveWsReady = false;
          if (!state.usingNonDefaultMic && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
            state.liveVadMode = false;
            ensureLiveSpeechRecognitionRunning();
          }
        } else if (msg.type === 'interim' && msg.text) {
          if (state.liveMicMuted || isLikelySelfEcho(msg.text)) return;
          const preview = state.liveCoalescedPrefix
            ? (state.liveCoalescedPrefix + ' ' + msg.text).trim()
            : String(msg.text).trim();
          state.livePendingInterim = preview;
          if (voiceLiveTranscript && state.liveVoiceTurn === 'listening') {
            voiceLiveTranscript.textContent = preview;
          }
          if (voiceUserLastLine) {
            const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
            voiceUserLastLine.textContent = lvCopy.userPrefix + preview;
            voiceUserLastLine.hidden = false;
          }
          if (state.liveInterimAutoCommitTimer) clearTimeout(state.liveInterimAutoCommitTimer);
          state.liveInterimAutoCommitTimer = setTimeout(function () {
            state.liveInterimAutoCommitTimer = null;
            const pTxt = String(state.livePendingInterim || '').trim();
            if (pTxt.length >= 2 && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted && state.liveVoiceTurn === 'listening') {
              state.livePendingInterim = '';
              queueOrCommitLiveUtterance(pTxt, 'interim_auto_commit');
            }
          }, 620);
        } else if (msg.type === 'final' && msg.text) {
          if (state.liveInterimAutoCommitTimer) { clearTimeout(state.liveInterimAutoCommitTimer); state.liveInterimAutoCommitTimer = null; }
          clearLiveWsFallbackTimer();
          state.livePendingInterim = '';
          queueOrCommitLiveUtterance(msg.text, 'gemini_live_ws');
        } else if (msg.type === 'no_speech') {
          const pendingTxt = String(state.livePendingInterim || '').trim();
          const fbBlob = state.livePendingWsFallbackBlob;
          clearLiveWsFallbackTimer();
          if (pendingTxt.length >= 2) {
            state.livePendingInterim = '';
            queueOrCommitLiveUtterance(pendingTxt, 'gemini_live_ws_interim');
          } else if (fbBlob && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
            enqueueLiveVoiceBlobForStt(fbBlob);
          } else if (!state.liveCoalescedPrefix && state.liveVoiceTurn === 'listening') {
            returnToVoiceListeningPrompt();
          }
        } else if (msg.type === 'interrupted') {
          stopDuplexAudioOutput();
          if (state.liveVoiceTurn === 'speaking') {
            returnToVoiceListeningPrompt();
          }
        } else if (msg.type === 'user_tx' && msg.text) {
          if (isLikelyActiveSongLyricEcho(msg.text)) return;
          if (voiceUserLastLine) {
            const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
            voiceUserLastLine.textContent = lvCopy.userPrefix + msg.text;
            voiceUserLastLine.hidden = false;
          }
          if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn === 'listening') {
            queueOrCommitLiveUtterance(msg.text, 'user_tx_auto');
          }
        } else if (msg.type === 'bot_tx' && msg.text) {
          state.liveLastBotSpokenText = String(msg.text).slice(-500);
          if (voiceLiveTranscript) voiceLiveTranscript.textContent = msg.text;
        } else if (msg.type === 'audio' && msg.data) {
          scheduleDuplexPcm24kChunk(msg.data, msg.rate || 24000);
        } else if (msg.type === 'action' && msg.action) {
          executeStudioAction({ action: msg.action }, state.liveLastBotSpokenText);
        } else if (msg.type === 'turn_done') {
          if (msg.user_text) appendMessage('user', msg.user_text);
          if (msg.bot_text) appendMessage('assistant', msg.bot_text);
        }
      };
      ws.onerror = function () {
        if (state.liveWs === ws) state.liveWsReady = false;
      };
      ws.onclose = function () {
        if (state.liveWs === ws) {
          state.liveWsReady = false;
          state.liveWs = null;
          if (state.liveVoiceOpen && !state.liveVoiceClosing) {
            if (state.liveWsReconnectTimer) clearTimeout(state.liveWsReconnectTimer);
            state.liveWsReconnectTimer = setTimeout(function () {
              state.liveWsReconnectTimer = null;
              if (state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveWs) {
                openLiveWebSocketBridge();
              }
            }, 900);
          }
        }
      };
    } catch (err) {
      recordClientDiag('openLiveWebSocketBridge', err);
      state.liveWsReady = false;
    }
  }

  function commitLiveVoiceUtterance(rawText, sourceTag) {
    if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
    const clean = String(rawText || '').replace(/\s+/g, ' ').trim();
    if (!clean) return;
    if (isLikelySelfEcho(clean)) return;

    const gatedText = passesWakeWordGate(clean);
    if (!gatedText) return;

    const norm = normalizeVoiceCompare(gatedText);
    const now = Date.now();
    const prevNorm = state.liveLastCommittedText || '';
    const isNearDup = Boolean(
      norm && prevNorm && (now - state.liveLastCommittedAt) < 1200 &&
      (norm === prevNorm || (norm.length >= 6 && prevNorm.indexOf(norm) !== -1) || (prevNorm.length >= 6 && norm.indexOf(prevNorm) !== -1))
    );
    if (isNearDup) {
      return;
    }
    state.liveLastCommittedText = norm;
    state.liveLastCommittedAt = now;
    state.liveTurnCommitCount += 1;
    state.livePendingInterim = '';
    clearLiveEndpointTimer();
    stopLiveVadRecorder(true);
    if (sourceTag === 'webspeech') state.liveRecGotTextThisTurn = true;
    touchUserActivity();
    playLiveEarcon('send');
    respondInLiveVoice(gatedText);
  }

  const NON_VISUAL_MEDIA_OR_CHAT_RE = /\b(mo nhac|bat nhac|phat nhac|mo bai|bat bai|phat bai|bai hat|ca khuc|cho toi nghe|cho minh nghe|nghe nhac|nghe bai|tam dung nhac|tat nhac|dung nhac|doi bai|chuyen bai|bai tiep|play music|play song|cam on)\b/;
  const VISUAL_QUERY_RAW_RE = /(?:camera|webcam|bức ảnh|tấm ảnh|tấm hình|khung hình|trên màn hình|màn hình này|trước mặt(?:\s+(?:tôi|mình|robot|lumi))?|trên tay(?:\s+(?:tôi|mình))?|đang cầm|cầm gì|mặc gì|(?:tôi|mình|em)\s+mặc\s+áo|áo\s+(?:tôi|mình|này)\s+màu\s+gì|khuôn mặt\s+(?:này|tôi|mình)|đọc chữ trên|nhìn xem|bạn thấy gì|thấy tôi|thấy mình|giơ\s+\d*\s*ngón tay|mấy ngón tay|đây là số mấy|trong phòng này có ai|trước cam có ai)/i;
  const VISUAL_QUERY_NORM_RE = /\b(camera|webcam|qua cam|trong cam|tren cam|truoc cam|may anh|ong kinh|khung hinh|tren man hinh|man hinh nay|truoc mat|ban thay gi|nhin thay gi|nhin xem|quan sat qua|tren tay|dang cam|cam gi|mac gi|(?:toi|minh|em)\s+mac\s+ao|ao\s+(?:toi|minh|nay)\s+mau\s+gi|may ngon tay|gio ngon tay|doc chu tren|what do you see|look at me|on my screen|in front of you|what am i holding|what am i wearing)\b/;

  function utteranceNeedsVisualFrame(utteranceText) {
    const raw = String(utteranceText || '').trim();
    const norm = normalizeVoiceCompare(raw);
    if (!norm) return false;
    if (NON_VISUAL_MEDIA_OR_CHAT_RE.test(norm)) return false;
    return VISUAL_QUERY_RAW_RE.test(raw) || VISUAL_QUERY_NORM_RE.test(norm);
  }

  function xuLyLichOffline(rawText) {
    let text = String(rawText || '').toLowerCase().trim()
      .replace(/(^|\s)(mại|mài)(?=\s|$|[?.!,])/g, '$1mai')
      .replace(/(^|\s)(thủ|thư|thu)(?=\s+(mấy|mây|máy|hai|ba|tư|năm|sáu|bảy))/g, '$1thứ')
      .replace(/(^|\s)(mây|máy)(?=\s*$|[?.!,]|\s+(giờ|giơ|dờ|rồi|ròi))/g, '$1mấy')
      .replace(/(^|\s)(giơ|dờ)(?=\s|$|[?.!,])/g, '$1giờ')
      .replace(/(^|\s)ngay(?=\s+(mai|kia|mốt|mấy|bao|nhiêu|\d))/g, '$1ngày')
      .replace(/\s+/g, ' ');

    if (!text) return null;

    if (/(^|\s)(nhiệt độ|thời tiết|mấy độ|bao nhiêu độ|trời mưa|nắng|nóng|lạnh|độ ẩm|gió|dự báo|giá vàng|giá xăng|tỷ giá|bitcoin|btc|cổ phiếu|chứng khoán|tin tức|thời sự|kết quả|bóng đá|vì sao|tại sao|là gì|là ai|ai là|như thế nào|làm sao|so sánh|cách|nấu|viết|code|dịch|bằng tiếng|mở|bật|phát|tắt)(?=\s|$|[?.!,])/.test(text)) {
      return null;
    }

    const thuTrongTuan = ['Chủ Nhật', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy'];
    const now = new Date();
    const formatNgay = function (dateObj, tienTo) {
      const thu = thuTrongTuan[dateObj.getDay()];
      const ngay = dateObj.getDate();
      const thang = dateObj.getMonth() + 1;
      const nam = dateObj.getFullYear();
      return tienTo + ' là ' + thu + ', ngày ' + ngay + ' tháng ' + thang + ' năm ' + nam + ' bạn nhé.';
    };

    if (/(mấy giờ|giờ rồi|giờ ròi|bây giờ là mấy|hiện tại mấy giờ)/.test(text)) {
      const gio = now.getHours();
      const phut = now.getMinutes();
      return phut === 0
        ? ('Bây giờ là ' + gio + ' giờ đúng bạn nhé.')
        : ('Bây giờ là ' + gio + ' giờ ' + phut + ' phút bạn nhé.');
    }

    const matchCuThe = text.match(/(?:ngày\s*)?(\d{1,2})\s*(?:\/|tháng\s*)(\d{1,2})(?:\s*(?:\/|năm\s*)(\d{4}))?/);
    if (matchCuThe && /(thứ mấy|là thứ|ngày nào)/.test(text)) {
      const d = parseInt(matchCuThe[1], 10);
      const m = parseInt(matchCuThe[2], 10);
      const y = matchCuThe[3] ? parseInt(matchCuThe[3], 10) : now.getFullYear();
      const dt = new Date(y, m - 1, d);
      if (dt.getFullYear() === y && dt.getMonth() === m - 1 && dt.getDate() === d) {
        return 'Ngày ' + d + ' tháng ' + m + ' năm ' + y + ' là ' + thuTrongTuan[dt.getDay()] + ' bạn nhé.';
      }
    }

    const matchSoNgay = text.match(/(\d+)\s*ngày\s*(nữa|tới|sau|trước|qua)/);
    if (matchSoNgay) {
      const soNgay = parseInt(matchSoNgay[1], 10);
      const huong = matchSoNgay[2];
      const target = new Date(now);
      const isTuongLai = ['nữa', 'tới', 'sau'].indexOf(huong) !== -1;
      target.setDate(now.getDate() + (isTuongLai ? soNgay : -soNgay));
      const nhan = isTuongLai ? (soNgay + ' ngày nữa sẽ') : (soNgay + ' ngày trước');
      return formatNgay(target, nhan);
    }

    const matchSoTuan = text.match(/(\d+)\s*tuần\s*(nữa|tới|sau|trước|qua)/);
    if (matchSoTuan) {
      const soTuan = parseInt(matchSoTuan[1], 10);
      const huong = matchSoTuan[2];
      const target = new Date(now);
      const isTuongLai = ['nữa', 'tới', 'sau'].indexOf(huong) !== -1;
      target.setDate(now.getDate() + (isTuongLai ? soTuan * 7 : -soTuan * 7));
      const nhan = isTuongLai ? (soTuan + ' tuần nữa sẽ') : (soTuan + ' tuần trước');
      return formatNgay(target, nhan);
    }

    const coYeuCauLich = /(ngày mấy|ngày bao nhiêu|thứ mấy|là ngày|mùng mấy|mấy dương|mấy âm)/.test(text);
    const mocNgay = [
      { regex: /(hôm kia|hôm kìa)/, offset: -2, label: 'Hôm kia', requireDateIntent: true },
      { regex: /(hôm qua)/, offset: -1, label: 'Hôm qua', requireDateIntent: true },
      { regex: /(ngày kia|ngày mốt|(^|\s)mốt(?=\s|$|[?.!,]))/, offset: 2, label: 'Ngày kia', requireDateIntent: true },
      { regex: /(ngày mai|mai thứ|mai là|mai ngày)/, offset: 1, label: 'Ngày mai', requireDateIntent: true },
      { regex: /(tuần sau|tuần tới)/, offset: 7, label: 'Ngày này tuần sau', requireDateIntent: true },
      { regex: /(tuần trước)/, offset: -7, label: 'Ngày này tuần trước', requireDateIntent: true },
      { regex: /(hôm nay|ngày mấy|ngày bao nhiêu|thứ mấy)/, offset: 0, label: 'Hôm nay', checkNotOther: true, requireDateIntent: true }
    ];

    for (let i = 0; i < mocNgay.length; i++) {
      const item = mocNgay[i];
      if (item.regex.test(text)) {
        if (item.requireDateIntent && !coYeuCauLich && !/(mai thứ|mai là ngày)/.test(text)) {
          continue;
        }
        if (item.checkNotOther && /(mai|kia|mốt|qua|tuần|tháng|năm\s+\d)/.test(text)) {
          continue;
        }
        const target = new Date(now);
        target.setDate(now.getDate() + item.offset);
        return formatNgay(target, item.label);
      }
    }

    return null;
  }

  let lumiCachedVoices = [];
  function refreshLumiSpeechVoices() {
    if (typeof window === 'undefined' || !('speechSynthesis' in window) || !window.speechSynthesis.getVoices) return [];
    const list = window.speechSynthesis.getVoices() || [];
    if (list.length > 0) lumiCachedVoices = list;
    return lumiCachedVoices;
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    refreshLumiSpeechVoices();
    try {
      window.speechSynthesis.addEventListener('voiceschanged', refreshLumiSpeechVoices);
    } catch (_e) {
      window.speechSynthesis.onvoiceschanged = refreshLumiSpeechVoices;
    }
  }

  function getCachedSpeechVoice(bcp47, requireLocal) {
    const voices = lumiCachedVoices.length ? lumiCachedVoices : refreshLumiSpeechVoices();
    if (!voices.length) return null;
    const pool = requireLocal ? voices.filter(function (v) { return v.localService === true; }) : voices;
    if (!pool.length) return null;
    const target = String(bcp47 || 'vi-VN').toLowerCase();
    const prefix = target.slice(0, 2);
    return pool.find(function (v) {
      const n = String(v.name || '').toLowerCase();
      const l = String(v.lang || '').toLowerCase();
      return (l === target || l.indexOf(prefix) === 0) && (n.indexOf('an') !== -1 || n.indexOf('hoaimy') !== -1 || n.indexOf('google') !== -1 || n.indexOf('natural') !== -1);
    }) || pool.find(function (v) {
      return String(v.lang || '').toLowerCase() === target;
    }) || pool.find(function (v) {
      const l = String(v.lang || '').toLowerCase();
      const n = String(v.name || '').toLowerCase();
      return l.indexOf(prefix) === 0 || (prefix === 'vi' && n.indexOf('vietnam') !== -1);
    }) || null;
  }

  function phatAmThanhDuPhongLocal(text, langCode, onDone) {
    const finish = function () { if (typeof onDone === 'function') onDone(); };
    if (!text) { finish(); return; }
    try {
      const rate = Math.max(1.05, getEffectiveTtsRate());
      const ttsUrl = buildStudioTtsUrl(text, langCode || state.lang || 'vi', { fast: true, rate: rate });
      fetch(ttsUrl, { headers: studioApiHeaders() })
        .then(function (resp) { return resp.ok ? resp.blob() : null; })
        .then(function (blob) {
          if (!blob || blob.size < 64) { finish(); return; }
          const objUrl = URL.createObjectURL(blob);
          const audio = new Audio(objUrl);
          audio.volume = Math.max(0, Math.min(1, (Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95)) / 100));
          state.activeFallbackAudio = audio;
          let settled = false;
          const cleanup = function () {
            if (settled) return;
            settled = true;
            try { URL.revokeObjectURL(objUrl); } catch (_e) {}
            if (state.activeFallbackAudio === audio) state.activeFallbackAudio = null;
            finish();
          };
          audio.onended = cleanup;
          audio.onerror = cleanup;
          audio.play().catch(cleanup);
        })
        .catch(finish);
    } catch (_e) {
      finish();
    }
  }

  function docGiongNoiOffline(text, langCode, onDone) {
    const clean = String(text || '').trim();
    const finish = function () { if (typeof onDone === 'function') onDone(); };
    if (!clean) { finish(); return; }
    if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
      phatAmThanhDuPhongLocal(clean, langCode, finish);
      return;
    }
    const bcp = getBcp47(langCode || state.lang || 'vi');
    const isOffline = (typeof navigator !== 'undefined' && navigator.onLine === false);
    if (!isOffline && state.ttsProvider !== 'browser_native') {
      phatAmThanhDuPhongLocal(clean, langCode, finish);
      return;
    }
    const localVoice = getCachedSpeechVoice(bcp, true);
    const chosenVoice = isOffline ? localVoice : (localVoice || getCachedSpeechVoice(bcp, false));

    if (!chosenVoice || (isOffline && !localVoice)) {
      phatAmThanhDuPhongLocal(clean, langCode, finish);
      return;
    }

    try {
      const synth = window.speechSynthesis;
      const wasBusy = Boolean(synth.speaking || synth.pending);
      if (wasBusy) synth.cancel();
      if (synth.paused) synth.resume();

      const utter = new SpeechSynthesisUtterance(clean);
      utter.lang = bcp;
      utter.rate = Math.max(1.05, getEffectiveTtsRate());
      utter.pitch = 1.0;
      utter.volume = Math.max(0, Math.min(1, (Number(state.ttsVolumePct !== undefined ? state.ttsVolumePct : 95)) / 100));
      if (chosenVoice) utter.voice = chosenVoice;

      state.activeBrowserUtterance = utter;
      let settled = false;
      let started = false;
      let watchdog = null;
      let startWatchdog = null;

      const clearTimers = function () {
        if (watchdog) { clearTimeout(watchdog); watchdog = null; }
        if (startWatchdog) { clearTimeout(startWatchdog); startWatchdog = null; }
      };
      const doneOnce = function () {
        if (settled) return;
        settled = true;
        clearTimers();
        if (state.activeBrowserUtterance === utter) state.activeBrowserUtterance = null;
        finish();
      };
      const fallbackToLocal = function () {
        if (settled) return;
        settled = true;
        clearTimers();
        try { synth.cancel(); } catch (_e) {}
        if (state.activeBrowserUtterance === utter) state.activeBrowserUtterance = null;
        phatAmThanhDuPhongLocal(clean, langCode, finish);
      };

      utter.onstart = function () {
        started = true;
        if (startWatchdog) { clearTimeout(startWatchdog); startWatchdog = null; }
      };
      utter.onend = doneOnce;
      utter.onerror = fallbackToLocal;

      watchdog = setTimeout(doneOnce, Math.min(18000, Math.max(3500, clean.length * 135)));
      startWatchdog = setTimeout(function () {
        if (!started && !settled) fallbackToLocal();
      }, 650);

      if (wasBusy) {
        setTimeout(function () {
          if (!settled) {
            if (synth.paused) synth.resume();
            synth.speak(utter);
          }
        }, 45);
      } else {
        synth.speak(utter);
      }
    } catch (_e) {
      phatAmThanhDuPhongLocal(clean, langCode, finish);
    }
  }

  function hienThiVaDocDongBo(text, langCode, onDone) {
    const clean = String(text || '').trim();
    if (!clean) {
      if (typeof onDone === 'function') onDone();
      return;
    }
    const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
    if (voiceLiveTranscript) voiceLiveTranscript.textContent = clean;
    state.liveLastBotSpokenText = clean;
    if (state.liveVoiceOpen && !state.liveVoiceClosing) {
      setLiveVoiceTurn('speaking', lvCopy.speaking);
    }
    const finish = function () {
      if (typeof onDone === 'function') {
        onDone();
      } else if (state.liveVoiceOpen && !state.liveVoiceClosing) {
        returnToVoiceListeningPrompt();
        ensureLiveSpeechRecognitionRunning();
      }
    };
    if (!state.liveSpeakerOn) {
      finish();
      return;
    }
    docGiongNoiOffline(clean, langCode || state.lang || 'vi', finish);
  }

  const lumiOfflineTimers = [];

  function phatChuongHenGioOffline() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      [880, 1174.66, 1318.5].forEach(function (freq, idx) {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.value = freq;
        const t0 = ctx.currentTime + idx * 0.16;
        gain.gain.setValueAtTime(0.001, t0);
        gain.gain.exponentialRampToValueAtTime(0.18, t0 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.001, t0 + 0.22);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(t0);
        osc.stop(t0 + 0.24);
      });
    } catch (_e) {}
  }

  function formatSoThuanViet(num) {
    if (!Number.isFinite(num)) return null;
    const rounded = Math.abs(num) >= 1e9 ? num : Math.round(num * 10000) / 10000;
    if (Number.isInteger(rounded)) return rounded.toLocaleString('vi-VN');
    return rounded.toLocaleString('vi-VN', { maximumFractionDigits: 4 });
  }

  function formatThoiLuongGiay(totalSec) {
    const s = Math.max(0, Math.round(totalSec));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    const parts = [];
    if (h > 0) parts.push(h + ' giờ');
    if (m > 0) parts.push(m + ' phút');
    if (sec > 0 || parts.length === 0) parts.push(sec + ' giây');
    return parts.join(' ');
  }

  function xuLyHenGioOffline(rawText) {
    const text = String(rawText || '').toLowerCase().trim().replace(/\s+/g, ' ');
    if (!text) return null;

    if (/(hủy|xóa|dừng|tắt)\s*(tất cả\s*)?(hẹn giờ|đếm ngược|báo thức)/.test(text)) {
      if (lumiOfflineTimers.length === 0) return 'Hiện không có hẹn giờ nào đang chạy bạn nhé.';
      const count = lumiOfflineTimers.length;
      while (lumiOfflineTimers.length > 0) clearTimeout(lumiOfflineTimers.pop().timerId);
      return 'Mình đã hủy ' + count + ' hẹn giờ đang chạy bạn nhé.';
    }

    if (/(còn bao lâu|còn mấy phút|còn mấy giây|kiểm tra hẹn giờ|xem hẹn giờ)/.test(text) && /(hẹn giờ|đếm ngược|hết giờ|báo thức)/.test(text)) {
      if (lumiOfflineTimers.length === 0) return 'Hiện không có hẹn giờ nào đang chạy bạn nhé.';
      const next = lumiOfflineTimers.slice().sort(function (a, b) { return a.endAt - b.endAt; })[0];
      const remainSec = Math.max(0, Math.ceil((next.endAt - Date.now()) / 1000));
      const nhan = next.label ? (' cho ' + next.label) : '';
      return 'Hẹn giờ' + nhan + ' còn ' + formatThoiLuongGiay(remainSec) + ' nữa bạn nhé.';
    }

    if (!/(hẹn giờ|đếm ngược|báo thức|nhắc mình|nhắc tôi|nhắc sau)/.test(text)) return null;

    let totalSeconds = 0;
    let matchedAny = false;
    const reDur = /(\d+(?:[.,]\d+)?)\s*(giờ|tiếng|phút|giây)/g;
    let m;
    let lastIndex = 0;
    while ((m = reDur.exec(text)) !== null) {
      matchedAny = true;
      lastIndex = reDur.lastIndex;
      const val = parseFloat(m[1].replace(',', '.'));
      const unit = m[2];
      if (unit === 'giờ' || unit === 'tiếng') totalSeconds += val * 3600;
      else if (unit === 'phút') totalSeconds += val * 60;
      else if (unit === 'giây') totalSeconds += val;
    }
    if (!matchedAny || totalSeconds <= 0) return null;
    if (totalSeconds > 86400) return 'Hẹn giờ cục bộ hỗ trợ tối đa 24 giờ bạn nhé.';

    let label = text.slice(lastIndex).replace(/^(nữa|sau|để|nhé|nha|giúp mình|cho mình|nhắc mình|nhắc tôi)\s*/g, '').trim();
    label = label.replace(/[?.!]+$/, '').trim();
    const ms = Math.round(totalSeconds * 1000);
    const entry = { id: Date.now() + Math.random(), label: label, endAt: Date.now() + ms, timerId: null };

    entry.timerId = setTimeout(function () {
      const idx = lumiOfflineTimers.indexOf(entry);
      if (idx !== -1) lumiOfflineTimers.splice(idx, 1);
      const alertText = entry.label ? ('Hết giờ rồi bạn nhé, đến lúc ' + entry.label + '.') : 'Hết giờ hẹn rồi bạn nhé.';
      phatChuongHenGioOffline();
      if (typeof appendMessage === 'function') appendMessage('assistant', alertText);
      if (typeof voiceLiveTranscript !== 'undefined' && voiceLiveTranscript) voiceLiveTranscript.textContent = alertText;
      docGiongNoiOffline(alertText, (typeof state !== 'undefined' && state.lang) ? state.lang : 'vi');
    }, ms);

    lumiOfflineTimers.push(entry);
    const desc = formatThoiLuongGiay(totalSeconds);
    return label ? ('Mình đã hẹn giờ ' + desc + ' nữa để ' + label + ' bạn nhé.') : ('Mình đã bắt đầu đếm ngược ' + desc + ' bạn nhé.');
  }

  function xuLyQuyDoiDonViOffline(rawText) {
    const text = String(rawText || '').toLowerCase().trim().replace(/\s+/g, ' ');
    if (!text) return null;

    const unitGroups = {
      length: { mm: 0.001, milimet: 0.001, 'mi li mét': 0.001, cm: 0.01, centimet: 0.01, 'xen ti mét': 0.01, 'xăng ti mét': 0.01, dm: 0.1, decimet: 0.1, m: 1, met: 1, 'mét': 1, km: 1000, kilomet: 1000, 'ki lô mét': 1000, 'cây số': 1000, inch: 0.0254, in: 0.0254, ft: 0.3048, foot: 0.3048, feet: 0.3048, mile: 1609.344, miles: 1609.344, 'dặm': 1609.344 },
      mass: { mg: 0.001, miligam: 0.001, g: 1, gam: 1, gram: 1, 'lạng': 100, kg: 1000, 'ký': 1000, 'cân': 1000, kilogam: 1000, 'ki lô gam': 1000, 'yến': 10000, 'tạ': 100000, 'tấn': 1000000, lb: 453.59237, pound: 453.59237, oz: 28.349523125, ounce: 28.349523125 },
      volume: { ml: 1, mililit: 1, 'mi li lít': 1, l: 1000, lit: 1000, 'lít': 1000, gallon: 3785.411784, gal: 3785.411784 },
      data: { b: 1, byte: 1, kb: 1024, mb: 1048576, gb: 1073741824, tb: 1099511627776 },
      time: { 'giây': 1, s: 1, 'phút': 60, min: 60, 'giờ': 3600, 'tiếng': 3600, h: 3600, 'ngày': 86400 }
    };

    const tempMatch = text.match(/(-?\d+(?:[.,]\d+)?)\s*(?:độ\s*)?(c|f|k|celsius|fahrenheit|kelvin)\b.*?(?:bằng bao nhiêu|ra|sang|đổi sang|thành|là mấy)\s*(?:độ\s*)?(c|f|k|celsius|fahrenheit|kelvin)\b/);
    if (tempMatch) {
      const val = parseFloat(tempMatch[1].replace(',', '.'));
      const fromU = tempMatch[2][0];
      const toU = tempMatch[3][0];
      if (fromU !== toU) {
        let cVal = val;
        if (fromU === 'f') cVal = (val - 32) * 5 / 9;
        else if (fromU === 'k') cVal = val - 273.15;
        let out = cVal;
        if (toU === 'f') out = cVal * 9 / 5 + 32;
        else if (toU === 'k') out = cVal + 273.15;
        const nameMap = { c: 'độ C', f: 'độ F', k: 'độ K' };
        return formatSoThuanViet(val) + ' ' + nameMap[fromU] + ' bằng ' + formatSoThuanViet(out) + ' ' + nameMap[toU] + ' bạn nhé.';
      }
    }

    const allUnits = [];
    Object.keys(unitGroups).forEach(function (g) { Object.keys(unitGroups[g]).forEach(function (u) { allUnits.push(u); }); });
    allUnits.sort(function (a, b) { return b.length - a.length; });
    const unitAlt = allUnits.map(function (u) { return u.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|');
    const reConv = new RegExp('(-?\\d+(?:[.,]\\d+)?)\\s*(' + unitAlt + ')(?=\\s|$)\\s*(?:bằng bao nhiêu|bằng mấy|là bao nhiêu|là mấy|đổi ra|đổi sang|sang|ra|thành)\\s*(' + unitAlt + ')(?=\\s|$|[?.!,])');
    const m = text.match(reConv);
    if (!m) return null;

    const val = parseFloat(m[1].replace(',', '.'));
    const u1 = m[2];
    const u2 = m[3];
    if (u1 === u2) return null;

    const groupNames = Object.keys(unitGroups);
    for (let i = 0; i < groupNames.length; i++) {
      const grp = unitGroups[groupNames[i]];
      if (Object.prototype.hasOwnProperty.call(grp, u1) && Object.prototype.hasOwnProperty.call(grp, u2)) {
        const res = (val * grp[u1]) / grp[u2];
        return formatSoThuanViet(val) + ' ' + u1 + ' bằng ' + formatSoThuanViet(res) + ' ' + u2 + ' bạn nhé.';
      }
    }
    return null;
  }

  function tinhBieuThucAnToan(expr) {
    const tokens = [];
    let i = 0;
    const s = String(expr || '').replace(/\s+/g, '');
    while (i < s.length) {
      const ch = s[i];
      if ((ch >= '0' && ch <= '9') || ch === '.') {
        let numStr = '';
        while (i < s.length && ((s[i] >= '0' && s[i] <= '9') || s[i] === '.')) numStr += s[i++];
        const n = parseFloat(numStr);
        if (!Number.isFinite(n)) return null;
        tokens.push({ type: 'num', val: n });
        continue;
      }
      if ('+-*/^%()'.indexOf(ch) !== -1) {
        if (ch === '-' && (tokens.length === 0 || tokens[tokens.length - 1].type === 'op' || tokens[tokens.length - 1].val === '(')) {
          tokens.push({ type: 'num', val: 0 });
        }
        tokens.push({ type: (ch === '(' || ch === ')') ? 'paren' : 'op', val: ch });
        i++;
        continue;
      }
      return null;
    }

    const prec = { '+': 1, '-': 1, '*': 2, '/': 2, '%': 2, '^': 3 };
    const rightAssoc = { '^': true };
    const output = [];
    const ops = [];

    for (let k = 0; k < tokens.length; k++) {
      const tk = tokens[k];
      if (tk.type === 'num') output.push(tk);
      else if (tk.type === 'op') {
        while (ops.length > 0 && ops[ops.length - 1].type === 'op') {
          const top = ops[ops.length - 1].val;
          if ((!rightAssoc[tk.val] && prec[tk.val] <= prec[top]) || (rightAssoc[tk.val] && prec[tk.val] < prec[top])) output.push(ops.pop());
          else break;
        }
        ops.push(tk);
      } else if (tk.val === '(') ops.push(tk);
      else if (tk.val === ')') {
        while (ops.length > 0 && ops[ops.length - 1].val !== '(') output.push(ops.pop());
        if (ops.length === 0) return null;
        ops.pop();
      }
    }
    while (ops.length > 0) {
      const top = ops.pop();
      if (top.type === 'paren') return null;
      output.push(top);
    }

    const stack = [];
    for (let k = 0; k < output.length; k++) {
      const tk = output[k];
      if (tk.type === 'num') stack.push(tk.val);
      else {
        if (stack.length < 2) return null;
        const b = stack.pop();
        const a = stack.pop();
        if (tk.val === '+') stack.push(a + b);
        else if (tk.val === '-') stack.push(a - b);
        else if (tk.val === '*') stack.push(a * b);
        else if (tk.val === '/') { if (b === 0) return 'DIV_ZERO'; stack.push(a / b); }
        else if (tk.val === '%') { if (b === 0) return 'DIV_ZERO'; stack.push(a % b); }
        else if (tk.val === '^') stack.push(Math.pow(a, b));
      }
    }
    return stack.length === 1 && Number.isFinite(stack[0]) ? stack[0] : null;
  }

  function xuLyToanHocOffline(rawText) {
    let text = String(rawText || '').toLowerCase().trim().replace(/\s+/g, ' ');
    if (!text) return null;

    text = text.replace(/(\d+),(\d+)/g, '$1.$2');
    text = text.replace(/(\d+(?:\.\d+)?)\s*(tỷ|tỉ)(?=\s|$|[?.!,])/g, function (_m, n) { return String(parseFloat(n) * 1e9); });
    text = text.replace(/(\d+(?:\.\d+)?)\s*triệu(?=\s|$|[?.!,])/g, function (_m, n) { return String(parseFloat(n) * 1e6); });
    text = text.replace(/(\d+(?:\.\d+)?)\s*(nghìn|ngàn)(?=\s|$|[?.!,])/g, function (_m, n) { return String(parseFloat(n) * 1e3); });
    text = text.replace(/(\d+(?:\.\d+)?)\s*trăm(?=\s|$|[?.!,])/g, function (_m, n) { return String(parseFloat(n) * 1e2); });

    const sqrtMatch = text.match(/căn(?:\s+bậc\s+(?:hai|2))?\s*(?:của\s*)?(-?\d+(?:\.\d+)?)/);
    if (sqrtMatch) {
      const val = parseFloat(sqrtMatch[1]);
      if (val < 0) return 'Không thể tính căn bậc hai của số âm trong tập số thực bạn nhé.';
      return 'Căn bậc hai của ' + formatSoThuanViet(val) + ' bằng ' + formatSoThuanViet(Math.sqrt(val)) + ' bạn nhé.';
    }

    const pctMatch = text.match(/(\d+(?:\.\d+)?)\s*(?:%|phần trăm)\s*(?:của|x|nhân)\s*(\d+(?:\.\d+)?)/);
    if (pctMatch) {
      const p = parseFloat(pctMatch[1]);
      const base = parseFloat(pctMatch[2]);
      return formatSoThuanViet(p) + ' phần trăm của ' + formatSoThuanViet(base) + ' là ' + formatSoThuanViet((p / 100) * base) + ' bạn nhé.';
    }

    let expr = text
      .replace(/^(tính|tính giúp mình|tính hộ|cho hỏi|hỏi|bằng bao nhiêu)\s*/g, '')
      .replace(/(bằng bao nhiêu|bằng mấy|là bao nhiêu|là mấy|ra bao nhiêu|kết quả là gì|\?|!|\.)+/g, ' ')
      .replace(/(^|\s)cộng(?=\s|$)/g, '$1+ ')
      .replace(/(^|\s)trừ(?=\s|$)/g, '$1- ')
      .replace(/(^|\s)(nhân|lần)(?=\s|$)/g, '$1* ')
      .replace(/(^|\s)chia lấy dư(?=\s|$)/g, '$1% ')
      .replace(/(^|\s)chia(?=\s|$)/g, '$1/ ')
      .replace(/(^|\s)(mũ|lũy thừa)(?=\s|$)/g, '$1^ ')
      .replace(/×/g, ' * ')
      .replace(/÷|:/g, ' / ')
      .replace(/(\d)\s*x\s*(\d)/g, '$1 * $2')
      .replace(/\s+/g, ' ')
      .trim();

    if (!/[+\-*/^%]/.test(expr) || !/\d/.test(expr)) return null;
    if (!/^[\d.\s+\-*/^%()]+$/.test(expr)) return null;

    const val = tinhBieuThucAnToan(expr);
    if (val === 'DIV_ZERO') return 'Không thể chia cho 0 bạn nhé.';
    if (val === null) return null;
    return 'Kết quả bằng ' + formatSoThuanViet(val) + ' bạn nhé.';
  }

  function xuLyOfflineThongMinh(rawText) {
    return xuLyHenGioOffline(rawText)
      || xuLyQuyDoiDonViOffline(rawText)
      || xuLyToanHocOffline(rawText)
      || xuLyLichOffline(rawText);
  }

  async function respondInLiveVoice(userUtterance, overrideImageUrl) {
    if (!state.liveVoiceOpen || state.liveVoiceClosing) return;
    const cleanUtterance = String(userUtterance || '').trim();
    if (!cleanUtterance) return;

    touchUserActivity();
    const mySeq = ++state.liveTurnSeq;
    cancelLiveSpeechOutput();
    state.liveLastBotSpokenText = '';

    let visionDataUrl = overrideImageUrl || '';
    if (!visionDataUrl && state.livePipOpen && utteranceNeedsVisualFrame(cleanUtterance)) {
      visionDataUrl = captureLiveVisionPipDataUrl();
    } else if (!visionDataUrl && state.pendingImageUrl) {
      visionDataUrl = state.pendingImageUrl;
      clearUploadPreview();
    }

    const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
    if (voiceUserLastLine) {
      voiceUserLastLine.textContent = lvCopy.userPrefix + cleanUtterance;
      voiceUserLastLine.hidden = false;
    }

    const isBrowserOfflineLive = (typeof navigator !== 'undefined' && navigator.onLine === false);
    const ketQuaOffline = (!visionDataUrl && isBrowserOfflineLive) ? xuLyOfflineThongMinh(cleanUtterance) : null;
    if (ketQuaOffline) {
      appendMessage('user', cleanUtterance, '');
      appendMessage('assistant', ketQuaOffline);
      const onDoneOffline = function () {
        if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveTurnSeq === mySeq) {
          state.voiceSpeechTimer = setTimeout(function () {
            if (state.liveTurnSeq !== mySeq) return;
            returnToVoiceListeningPrompt();
            ensureLiveSpeechRecognitionRunning();
          }, 40);
        }
      };
      hienThiVaDocDongBo(ketQuaOffline, state.lang, onDoneOffline);
      return;
    }

    if (state.ttsProvider === 'gemini_4_live' && !isNgocHuyenVoiceActive() && state.liveWsReady && state.liveWs && state.liveWs.readyState === 1 && !visionDataUrl) {
      setLiveVoiceTurn('thinking', lvCopy.thinking);
      try {
        state.liveWs.send(JSON.stringify({ type: 'text', text: cleanUtterance }));
        return;
      } catch (_e) {
        state.liveWsReady = false;
      }
    }

    appendMessage('user', cleanUtterance, visionDataUrl);
    setLiveVoiceTurn('thinking', lvCopy.thinking);

    const fillerDelay = Math.max(700, Math.min(2500, Number(state.liveFillerDelayMs) || 1200));
    state.liveFillerTimer = setTimeout(function () {
      if (state.liveTurnSeq === mySeq && state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn === 'thinking') {
        if (voiceLiveTranscript) voiceLiveTranscript.textContent = lvCopy.fillerThinking;
      }
    }, fillerDelay);

    if (state.chatMode === 'practice') {
      evaluateLivePronunciation(cleanUtterance, '');
    }

    const controller = new AbortController();
    state.voiceAbortController = controller;
    let streamedReply = '';
    let handledLiveAction = false;

    const voiceQueue = createLiveVoiceStreamQueue(state.lang, function () {
      if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveTurnSeq === mySeq) {
        state.voiceSpeechTimer = setTimeout(function () {
          if (state.liveTurnSeq !== mySeq) return;
          returnToVoiceListeningPrompt();
          ensureLiveSpeechRecognitionRunning();
        }, 55);
      }
    });

    try {
      const res = await requestLumiReply(cleanUtterance, visionDataUrl, {
        signal: controller.signal,
        voiceMode: true,
        ttsFast: shouldUseFastLiveTts(),
        onAction: function (actEvt) {
          if (state.liveTurnSeq !== mySeq || !state.liveVoiceOpen || state.liveVoiceClosing) return;
          handledLiveAction = true;
          executeStudioAction(actEvt, streamedReply);
        },
        onSentence: function (sentObj) {
          if (state.liveTurnSeq !== mySeq || !state.liveVoiceOpen || state.liveVoiceClosing || !state.liveSpeakerOn) return;
          clearLiveFillerTimer();
          if (sentObj && sentObj.text) {
            state.liveLastBotSpokenText = (state.liveLastBotSpokenText + ' ' + sentObj.text).trim().slice(-500);
            voiceQueue.enqueue(sentObj.text, sentObj.lang || state.lang);
          }
        },
        onChunk: function (partial) {
          if (state.liveTurnSeq !== mySeq) return;
          clearLiveFillerTimer();
          streamedReply = partial;
          state.liveLastBotSpokenText = String(partial || '').slice(-500);
          if (state.liveVoiceOpen && !state.liveVoiceClosing && voiceLiveTranscript) {
            voiceLiveTranscript.textContent = partial;
          }
        }
      });

      clearLiveFillerTimer();
      if (state.liveTurnSeq !== mySeq || !state.liveVoiceOpen || state.liveVoiceClosing) return;

      const payload = (res && res.payload) || {};
      const finalSpokenReply = (res && res.reply) || streamedReply || '';
      if (!handledLiveAction && payload.action) {
        executeStudioAction(payload, finalSpokenReply);
      } else if (handledLiveAction && finalSpokenReply && state.activeMediaTrack) {
        state.mediaSpokenIntro = finalSpokenReply;
        updateMediaProgressAndLyric();
      } else if (payload.intent && String(payload.intent).toLowerCase().indexOf('language_switch') !== -1) {
        executeStudioAction(payload, finalSpokenReply);
      }

      if (Array.isArray(payload.suggestions) && payload.suggestions.length) {
        renderLiveVoiceSuggestions(payload.suggestions);
      }

      const replyText = (res && res.reply) || streamedReply || 'Lumi đã ghi nhận câu hỏi của bạn.';
      const spokenText = payload.spoken_text || replyText;
      const replyLang = payload.detected_lang || state.lang;
      const speechSegments = Array.isArray(payload.speech_segments) ? payload.speech_segments : null;
      state.liveLastBotSpokenText = String(spokenText || replyText).slice(-500);

      appendMessage('assistant', replyText);
      if (voiceLiveTranscript) voiceLiveTranscript.textContent = replyText;

      if (state.liveSpeakerOn) {
        voiceQueue.markStreamDone(spokenText, replyLang, speechSegments);
      } else {
        state.liveSpeechEndedAt = Date.now();
        state.voiceSpeechTimer = setTimeout(function () {
          if (state.liveTurnSeq !== mySeq) return;
          returnToVoiceListeningPrompt();
          ensureLiveSpeechRecognitionRunning();
        }, 380);
      }
    } catch (err) {
      clearLiveFillerTimer();
      if (err && err.name === 'AbortError') return;
      recordClientDiag('respondInLiveVoice', err);
      if (state.liveTurnSeq !== mySeq) return;
      cancelLiveSpeechOutput();
      const offlineFallbackReply = !visionDataUrl ? xuLyOfflineThongMinh(cleanUtterance) : null;
      if (offlineFallbackReply) {
        appendMessage('assistant', offlineFallbackReply);
        const onDoneErrFallback = function () {
          if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveTurnSeq === mySeq) {
            state.voiceSpeechTimer = setTimeout(function () {
              if (state.liveTurnSeq !== mySeq) return;
              returnToVoiceListeningPrompt();
              ensureLiveSpeechRecognitionRunning();
            }, 40);
          }
        };
        hienThiVaDocDongBo(offlineFallbackReply, state.lang, onDoneErrFallback);
        return;
      }
      if (state.liveVoiceOpen && !state.liveVoiceClosing) {
        setLiveVoiceTurn('listening', 'Không thể kết nối máy chủ Lumi. Hãy thử nói lại.');
        ensureLiveSpeechRecognitionRunning();
      }
    } finally {
      if (state.voiceAbortController === controller) {
        state.voiceAbortController = null;
      }
    }
  }

  function syncManualRecAttr() {
    if (liveVoiceOverlay) {
      liveVoiceOverlay.setAttribute('data-manual-rec', state.liveManualCapture ? 'true' : 'false');
    }
  }

  function downsampleFloat32ToInt16(floatBuf, inRate, outRate) {
    if (!floatBuf || !floatBuf.length) return new Int16Array(0);
    if (inRate <= outRate) {
      const direct = new Int16Array(floatBuf.length);
      for (let i = 0; i < floatBuf.length; i++) {
        const s = Math.max(-1, Math.min(1, floatBuf[i]));
        direct[i] = s < 0 ? Math.round(s * 32768) : Math.round(s * 32767);
      }
      return direct;
    }
    const ratio = inRate / outRate;
    const outLen = Math.max(1, Math.round(floatBuf.length / ratio));
    const out = new Int16Array(outLen);
    let offsetResult = 0;
    let offsetBuffer = 0;
    while (offsetResult < outLen) {
      const nextOffsetBuffer = Math.min(floatBuf.length, Math.round((offsetResult + 1) * ratio));
      let accum = 0;
      let count = 0;
      for (let i = offsetBuffer; i < nextOffsetBuffer; i++) {
        accum += floatBuf[i];
        count += 1;
      }
      const avg = count > 0 ? (accum / count) : 0;
      const clamped = Math.max(-1, Math.min(1, avg));
      out[offsetResult] = clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);
      offsetResult += 1;
      offsetBuffer = nextOffsetBuffer;
    }
    return out;
  }

  function encodePcm16WavBlob(int16Chunks, sampleRate) {
    let totalSamples = 0;
    for (let i = 0; i < int16Chunks.length; i++) {
      totalSamples += int16Chunks[i].length;
    }
    const dataByteLen = totalSamples * 2;
    const buffer = new ArrayBuffer(44 + dataByteLen);
    const view = new DataView(buffer);
    const writeAscii = function (off, str) {
      for (let c = 0; c < str.length; c++) view.setUint8(off + c, str.charCodeAt(c));
    };
    writeAscii(0, 'RIFF');
    view.setUint32(4, 36 + dataByteLen, true);
    writeAscii(8, 'WAVE');
    writeAscii(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeAscii(36, 'data');
    view.setUint32(40, dataByteLen, true);

    let byteOffset = 44;
    for (let k = 0; k < int16Chunks.length; k++) {
      const chunk = int16Chunks[k];
      for (let s = 0; s < chunk.length; s++) {
        view.setInt16(byteOffset, chunk[s], true);
        byteOffset += 2;
      }
    }
    return new Blob([buffer], { type: 'audio/wav' });
  }

  function stopLiveVadRecorder(discard) {
    const wasManual = Boolean(state.liveManualCapture);
    const wasWsStreaming = Boolean(state.liveWsStreamingClip);
    state.liveWsStreamingClip = false;
    if (discard) {
      state.liveManualCapture = false;
      syncManualRecAttr();
      if (wasWsStreaming && state.liveWs && state.liveWs.readyState === 1) {
        try { state.liveWs.send(JSON.stringify({ type: 'reset_turn' })); } catch (_e) {}
      }
    }
    if ((state.voiceWorkletNode || state.voicePcmProcessor) && state.liveVadRecording && !state.liveVadRecorder) {
      const pcmChunks = state.livePcmChunks.slice();
      state.livePcmChunks = [];
      state.liveVadRecording = false;
      state.liveManualCapture = false;
      if (state.mediaDuckedForUserVoice) {
        duckStudioMediaForUserVoice(450);
      }
      syncManualRecAttr();
      if (!discard && state.liveTurnCommitCount === state.livePcmClipCommitRef) {
        const speechMs = Date.now() - state.liveVadSpeechStartAt;
        const trimmedChunks = (!wasManual && pcmChunks.length > 8)
          ? pcmChunks.slice(0, Math.max(5, pcmChunks.length - 5))
          : pcmChunks;
        const wavBlob = pcmChunks.length ? encodePcm16WavBlob(trimmedChunks, 16000) : null;
        if (wasWsStreaming && state.liveWsReady && state.liveWs && state.liveWs.readyState === 1 && (wasManual || speechMs >= 160)) {
          try {
            clearLiveWsFallbackTimer();
            state.livePendingWsFallbackBlob = wavBlob;
            const wsCommitRef = state.liveTurnCommitCount;
            state.liveWsFallbackSttTimer = setTimeout(function () {
              state.liveWsFallbackSttTimer = null;
              const pendingBlob = state.livePendingWsFallbackBlob;
              state.livePendingWsFallbackBlob = null;
              if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
              if (state.liveTurnCommitCount !== wsCommitRef) return;
              const interimNow = String(state.livePendingInterim || '').trim();
              if (interimNow.length >= 2) {
                state.livePendingInterim = '';
                queueOrCommitLiveUtterance(interimNow, 'gemini_live_ws_timeout');
              } else if (pendingBlob) {
                enqueueLiveVoiceBlobForStt(pendingBlob);
              }
            }, 280);
            state.liveWs.send(JSON.stringify({ type: 'speech_end' }));
            return;
          } catch (_e) {
            clearLiveWsFallbackTimer();
          }
        }
        const needsBackendStt = wasManual || state.liveVadMode || state.usingNonDefaultMic || (!state.liveRecGotTextThisTurn && !state.livePendingInterim);
        if (needsBackendStt && wavBlob && (wasManual || speechMs >= 170) && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
          enqueueLiveVoiceBlobForStt(wavBlob);
        }
      }
      return;
    }
    if (state.liveVadRecorder) {
      const rec = state.liveVadRecorder;
      state.liveVadRecorder = null;
      state.liveVadRecording = false;
      if (discard) {
        rec.ondataavailable = null;
        rec.onstop = null;
        state.liveVadChunks = [];
      }
      try {
        if (rec.state !== 'inactive') rec.stop();
      } catch (err) {
        recordClientDiag('stopLiveVadRecorder', err);
      }
    } else {
      state.liveVadRecording = false;
      if (discard) {
        state.liveVadChunks = [];
        state.livePcmChunks = [];
      }
    }
  }

  function enqueueLiveVoiceBlobForStt(blob) {
    if (!blob || blob.size < 900 || !state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
    if (state.liveSttQueue.length >= 3) state.liveSttQueue.shift();
    state.liveSttQueue.push(blob);
    drainLiveSttQueue();
  }

  async function drainLiveSttQueue() {
    if (state.liveVadBusy || !state.liveSttQueue.length) return;
    const nextBlob = state.liveSttQueue.shift();
    await transcribeLiveVoiceBlob(nextBlob);
    if (state.liveSttQueue.length && state.liveVoiceOpen && !state.liveVoiceClosing) {
      drainLiveSttQueue();
    }
  }

  async function transcribeLiveVoiceBlob(blob) {
    if (!blob || blob.size < 900 || !state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
    if (state.liveVadBusy) return;
    state.liveVadBusy = true;
    const prevTurn = state.liveVoiceTurn;
    if (prevTurn === 'listening' && voiceLiveTranscript && !state.liveVadRecording) {
      voiceLiveTranscript.textContent = 'Đang nhận dạng giọng nói...';
    }
    const sttCtrl = new AbortController();
    state.liveSttAbortController = sttCtrl;
    const timeoutId = setTimeout(function () {
      try { sttCtrl.abort(); } catch (_e) {}
    }, 6500);

    try {
      const isMediaPlaying = Boolean(state.studioMediaAudio && !state.studioMediaAudio.paused && !state.studioMediaAudio.ended);
      const sttUrl = '/api/stt?lang=' + encodeURIComponent(state.lang || 'vi') + '&live=1&music=' + (isMediaPlaying ? '1' : '0');
      const resp = await fetch(sttUrl, {
        method: 'POST',
        headers: { 'Content-Type': blob.type || 'audio/wav' },
        body: blob,
        signal: sttCtrl.signal
      });
      const data = await resp.json().catch(function () { return {}; });
      if (data && data.no_speech) {
        if (state.liveCoalescedPrefix && !state.liveVadRecording && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
          const fallbackReady = state.liveCoalescedPrefix;
          state.liveCoalescedPrefix = '';
          commitLiveVoiceUtterance(fallbackReady, 'coalesce_after_nospeech');
          return;
        }
        if (!state.liveCoalescedPrefix && !state.liveVadRecording && state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn === 'listening') {
          returnToVoiceListeningPrompt();
        }
        return;
      }
      const text = String(data.recognized_text || data.text || '').trim();
      if (text && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
        queueOrCommitLiveUtterance(text, 'backend_stt');
      } else if (!state.liveCoalescedPrefix && !state.liveVadRecording && state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn === 'listening') {
        returnToVoiceListeningPrompt();
      }
    } catch (err) {
      if (!(err && err.name === 'AbortError')) {
        recordClientDiag('transcribeLiveVoiceBlob', err);
      }
      if (!state.liveVadRecording && state.liveVoiceOpen && !state.liveVoiceClosing && state.liveVoiceTurn === 'listening') {
        setLiveVoiceTurn('listening', 'Mời bạn nói tiếp — Lumi vẫn đang lắng nghe.');
      }
    } finally {
      clearTimeout(timeoutId);
      if (state.liveSttAbortController === sttCtrl) state.liveSttAbortController = null;
      state.liveVadBusy = false;
    }
  }

  function boostPcm16ChunkForSpeech(pcm16, gainMult) {
    if (!pcm16 || !pcm16.length) return pcm16;
    if (Math.abs(gainMult - 1.0) < 0.05) return pcm16;
    const out = new Int16Array(pcm16.length);
    for (let i = 0; i < pcm16.length; i++) {
      const norm = (pcm16[i] / 32768.0) * gainMult;
      // Soft-saturation tanh limiter bảo toàn âm sắc giọng nhỏ không bao giờ bị vỡ tiếng
      const soft = norm > 0.72 || norm < -0.72 ? Math.tanh(norm) : norm;
      out[i] = soft < 0 ? Math.max(-32768, Math.round(soft * 32768)) : Math.min(32767, Math.round(soft * 32767));
    }
    return out;
  }

  function startLiveVadCaptureClip(skipPreRoll) {
    if (!state.voiceAudioStream) return;
    if (state.liveVadRecording) return;
    if (state.liveCoalescedPrefix) {
      clearLiveCoalesceTimer();
      state.liveCoalesceTimer = setTimeout(function () {
        if (!state.liveVadRecording && state.liveCoalescedPrefix && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
          const pendingLead = state.liveCoalescedPrefix;
          state.liveCoalescedPrefix = '';
          commitLiveVoiceUtterance(pendingLead, 'coalesce_safety');
        }
      }, 1100);
    } else {
      clearLiveCoalesceTimer();
    }
    duckStudioMediaForUserVoice(2600);
    if (state.voiceQueueSession && state.liveVoiceTurn === 'listening') {
      state.liveTurnSeq += 1;
      cancelLiveSpeechOutput();
    }
    if (state.voiceWorkletNode || state.voicePcmProcessor) {
      state.livePcmClipCommitRef = state.liveTurnCommitCount;
      const rawPre = skipPreRoll ? [] : state.livePcmPreRoll.slice(-11);
      const preBoost = Math.max(1.35, Math.min(11.0, state.liveAdaptiveSpeechGain || 3.2));
      const preChunks = rawPre.map(function (ch) {
        return boostPcm16ChunkForSpeech(ch, preBoost);
      });
      state.livePcmChunks = preChunks.slice();
      state.liveVadRecording = true;
      state.liveRecGotTextThisTurn = false;
      state.liveWsStreamingClip = Boolean(state.liveWsReady && state.liveWs && state.liveWs.readyState === 1);
      if (state.liveWsStreamingClip && preChunks.length) {
        for (let i = 0; i < preChunks.length; i++) {
          const b64 = int16ToBase64(preChunks[i]);
          if (b64) {
            try { state.liveWs.send(JSON.stringify({ type: 'pcm', data: b64 })); } catch (_e) { state.liveWsStreamingClip = false; break; }
          }
        }
      }
      syncManualRecAttr();
      if (state.liveVoiceTurn === 'listening' && voiceLiveTranscript && !state.livePendingInterim) {
        const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
        voiceLiveTranscript.textContent = state.liveCoalescedPrefix
          ? (state.liveCoalescedPrefix + '...')
          : (lvCopy.hearingLive || lvCopy.listening);
      }
      return;
    }
    if (typeof window.MediaRecorder === 'undefined') return;
    const mimeCandidates = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus', ''];
    let chosenMime = '';
    for (let i = 0; i < mimeCandidates.length; i++) {
      if (!mimeCandidates[i] || (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(mimeCandidates[i]))) {
        chosenMime = mimeCandidates[i];
        break;
      }
    }
    try {
      const mr = chosenMime
        ? new MediaRecorder(state.voiceAudioStream, { mimeType: chosenMime })
        : new MediaRecorder(state.voiceAudioStream);
      const clipStartCommitCount = state.liveTurnCommitCount;
      state.liveVadChunks = [];
      state.liveVadRecorder = mr;
      state.liveVadRecording = true;
      state.liveRecGotTextThisTurn = false;
      syncManualRecAttr();
      mr.ondataavailable = function (ev) {
        if (ev.data && ev.data.size > 0) state.liveVadChunks.push(ev.data);
      };
      mr.onstop = function () {
        const chunks = state.liveVadChunks.slice();
        state.liveVadChunks = [];
        state.liveVadRecording = false;
        const wasManual = Boolean(state.liveManualCapture);
        state.liveManualCapture = false;
        syncManualRecAttr();
        if (state.liveTurnCommitCount !== clipStartCommitCount) {
          return;
        }
        const speechMs = Date.now() - state.liveVadSpeechStartAt;
        const needsBackendStt = wasManual || state.liveVadMode || state.usingNonDefaultMic || (!state.liveRecGotTextThisTurn && !state.livePendingInterim);
        if (needsBackendStt && chunks.length && (wasManual || speechMs >= 220) && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
          const blob = new Blob(chunks, { type: chosenMime || 'audio/webm' });
          enqueueLiveVoiceBlobForStt(blob);
        }
      };
      mr.start(160);
      if (state.liveVoiceTurn === 'listening' && voiceLiveTranscript && !state.livePendingInterim) {
        const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
        voiceLiveTranscript.textContent = lvCopy.hearingLive || lvCopy.listening;
      }
    } catch (err) {
      recordClientDiag('startLiveVadCaptureClip', err);
      state.liveVadRecorder = null;
      state.liveVadRecording = false;
      state.liveManualCapture = false;
      syncManualRecAttr();
    }
  }

  function evaluateHumanVoiceFrame(analyser, sampleRate) {
    const fftN = analyser.fftSize || 1024;
    if (!state.liveFloatTimeBuf || state.liveFloatTimeBuf.length !== fftN) {
      state.liveFloatTimeBuf = new Float32Array(fftN);
    }
    const freqBins = analyser.frequencyBinCount || (fftN >> 1);
    if (!state.liveFloatFreqBuf || state.liveFloatFreqBuf.length !== freqBins) {
      state.liveFloatFreqBuf = new Float32Array(freqBins);
    }

    const tBuf = state.liveFloatTimeBuf;
    if (typeof analyser.getFloatTimeDomainData === 'function') {
      analyser.getFloatTimeDomainData(tBuf);
    } else {
      if (!state.liveVadTimeData || state.liveVadTimeData.length !== fftN) {
        state.liveVadTimeData = new Uint8Array(fftN);
      }
      analyser.getByteTimeDomainData(state.liveVadTimeData);
      for (let i = 0; i < fftN; i++) tBuf[i] = (state.liveVadTimeData[i] - 128) / 128;
    }

    let sumSq = 0;
    let peak = 0;
    for (let i = 0; i < fftN; i++) {
      const v = tBuf[i];
      const av = v < 0 ? -v : v;
      if (av > peak) peak = av;
      sumSq += v * v;
    }
    const rms = Math.sqrt(sumSq / fftN);
    if (peak > state.voicePeakObserved) state.voicePeakObserved = peak;

    const sr = Number(sampleRate) || 48000;
    const binHz = sr / fftN;
    const bSubLo = Math.max(1, Math.round(45 / binHz));
    const bSubHi = Math.max(bSubLo, Math.round(92 / binHz));
    const bLo = Math.max(3, Math.round(280 / binHz));
    const bHi = Math.min(freqBins - 1, Math.round(3600 / binHz));
    const bFormantHi = Math.min(bHi, Math.max(bLo, Math.round(1850 / binHz)));
    const vCount = Math.max(1, bHi - bLo + 1);
    const formantCount = Math.max(1, bFormantHi - bLo + 1);

    if (!state.liveNoiseSpec || state.liveNoiseSpec.length !== vCount) {
      state.liveNoiseSpec = new Float32Array(vCount);
      state.liveNoiseSubBass = 0;
      state.liveNoiseRms = 0.00035;
      state.liveVadWarmFrames = 0;
    }

    const fBuf = state.liveFloatFreqBuf;
    const curSpec = new Float32Array(vCount);
    let subBassSum = 0;
    if (typeof analyser.getFloatFrequencyData === 'function') {
      analyser.getFloatFrequencyData(fBuf);
      for (let sb = bSubLo; sb <= bSubHi; sb++) {
        const sdb = Number.isFinite(fBuf[sb]) ? Math.max(-120, fBuf[sb]) : -120;
        subBassSum += Math.pow(10, sdb * 0.1);
      }
      for (let b = bLo; b <= bHi; b++) {
        const db = Number.isFinite(fBuf[b]) ? Math.max(-120, fBuf[b]) : -120;
        curSpec[b - bLo] = Math.pow(10, db * 0.1) + 1e-13;
      }
    } else if (state.voiceFreqData) {
      analyser.getByteFrequencyData(state.voiceFreqData);
      for (let sb = bSubLo; sb <= bSubHi; sb++) {
        const sv = state.voiceFreqData[sb] / 255;
        subBassSum += sv * sv;
      }
      for (let b = bLo; b <= bHi; b++) {
        const v = state.voiceFreqData[b] / 255;
        curSpec[b - bLo] = v * v + 1e-13;
      }
    }
    const rawSubBassMean = subBassSum / Math.max(1, bSubHi - bSubLo + 1);

    // Không học khung 0.0000 lúc driver Realtek vừa mở hoặc khi Lumi đang phát loa câu chào;
    // Hiệu chuẩn nhanh 6 khung (~240ms) nền phòng thật ở trạng thái 'listening' để thích nghi mọi mức gain micro (từ -72 dBFS đến -35 dBFS)
    if (rms >= 0.00003) {
      if (state.liveVadWarmFrames === 0) {
        for (let k = 0; k < vCount; k++) state.liveNoiseSpec[k] = curSpec[k];
        state.liveNoiseSubBass = rawSubBassMean;
        state.liveNoiseRms = Math.max(0.00016, Math.min(0.024, rms));
        if (state.liveVoiceTurn === 'listening') state.liveVadWarmFrames = 1;
      } else if (state.liveVadWarmFrames < 6 && state.liveVoiceTurn === 'listening') {
        for (let k = 0; k < vCount; k++) {
          state.liveNoiseSpec[k] = state.liveNoiseSpec[k] * 0.66 + curSpec[k] * 0.34;
        }
        state.liveNoiseSubBass = (state.liveNoiseSubBass || rawSubBassMean) * 0.66 + rawSubBassMean * 0.34;
        state.liveNoiseRms = Math.max(0.00016, Math.min(0.024, (state.liveNoiseRms || rms) * 0.66 + rms * 0.34));
        state.liveVadWarmFrames += 1;
      }
    }
    const isCalibrated = state.liveVadWarmFrames >= 6;

    // 1. Khử phổ nền tĩnh (quạt gió, điều hòa, tiếng ù máy tính) + Đo độ phẳng Wiener Entropy (SFM) & Độ nhọn Formant
    let noiseSum = 0;
    for (let k = 0; k < vCount; k++) noiseSum += state.liveNoiseSpec[k];
    const regFloor = 0.16 * (noiseSum / vCount) + 1e-13;

    let cleanSum = 0;
    let formantCleanSum = 0;
    let cleanLogSum = 0;
    let cleanMax = 0;
    let excessSum = 0;
    for (let k = 0; k < vCount; k++) {
      const nVal = state.liveNoiseSpec[k];
      const cVal = Math.max(0, curSpec[k] - 1.12 * nVal) + regFloor;
      cleanSum += cVal;
      if (k < formantCount) formantCleanSum += cVal;
      cleanLogSum += Math.log(cVal);
      if (cVal > cleanMax) cleanMax = cVal;
      if (curSpec[k] > 1.25 * nVal) {
        excessSum += (curSpec[k] - 1.25 * nVal);
      }
    }
    const cleanMean = cleanSum / vCount + 1e-13;
    const sfm = Math.exp(cleanLogSum / vCount) / cleanMean;
    const crest = cleanMax / cleanMean;
    const excessSnr = excessSum / (noiseSum + 1e-13);

    // 2. Tự tương quan chu kỳ dây thanh quản chuẩn hóa F0 (85Hz..420Hz) + Đo độ giữ nốt ngân ca sĩ (Pitch-Hold)
    let bestPitchCorr = 0;
    let bestPitchLag = 0;
    if (rms >= 0.00018) {
      const n2 = fftN - 3;
      const hp2 = new Float32Array(n2);
      let meanHp = 0;
      for (let i = 0; i < n2; i++) {
        // Lọc thông dải dây thanh & Formant F1/F2 (pre-emphasis bậc 1 + làm mượt 3 điểm khử hiss tần cao khi nói rất bé)
        const p0 = tBuf[i + 1] - 0.94 * tBuf[i];
        const p1 = tBuf[i + 2] - 0.94 * tBuf[i + 1];
        const p2 = tBuf[i + 3] - 0.94 * tBuf[i + 2];
        const val = 0.25 * p0 + 0.50 * p1 + 0.25 * p2;
        hp2[i] = val;
        meanHp += val;
      }
      meanHp /= n2;
      let energy = 0;
      for (let i = 0; i < n2; i++) {
        hp2[i] -= meanHp;
        energy += hp2[i] * hp2[i];
      }
      if (energy > 1e-11) {
        const lagLo = Math.max(16, Math.round(sr / 420));
        const lagHi = Math.min(n2 - 32, Math.round(sr / 85));
        const lagStep = sr >= 32000 ? 4 : 2;
        for (let lag = lagLo; lag <= lagHi; lag += lagStep) {
          let dot = 0;
          const lim = n2 - lag;
          for (let i = 0; i < lim; i += 2) {
            dot += hp2[i] * hp2[i + lag];
          }
          const corr = (dot * 2) / (energy + 1e-11);
          if (corr > bestPitchCorr) {
            bestPitchCorr = corr;
            bestPitchLag = lag;
          }
        }
      }
    }

    // Theo dõi độ ngân nốt nhạc (ca sĩ giữ nguyên nốt F0 cực phẳng <= 2.0% liên tục >= 400ms; tiếng Việt nói chuyện chuyển dấu thanh liên tục)
    if (bestPitchCorr >= 0.30 && bestPitchLag > 0) {
      if (state.livePitchLagPrev > 0 && Math.abs(bestPitchLag - state.livePitchLagPrev) <= Math.max(2, state.livePitchLagPrev * 0.020)) {
        state.liveNoteHoldStreak = Math.min(35, state.liveNoteHoldStreak + 1);
      } else {
        state.liveNoteHoldStreak = Math.max(0, state.liveNoteHoldStreak - 3);
      }
      state.livePitchLagPrev = bestPitchLag;
    } else {
      state.liveNoteHoldStreak = Math.max(0, state.liveNoteHoldStreak - 3);
      state.livePitchLagPrev = 0;
    }

    const isMediaPlayingNow = Boolean(state.studioMediaAudio && !state.studioMediaAudio.paused && !state.studioMediaAudio.ended);
    state.liveEnvActiveHist.push((rms >= 0.014 && excessSnr >= 0.35) ? 1 : 0);
    if (state.liveEnvActiveHist.length > 30) state.liveEnvActiveHist.shift();
    let activeEnvCnt = 0;
    for (let e = 0; e < state.liveEnvActiveHist.length; e++) activeEnvCnt += state.liveEnvActiveHist[e];
    const envFillRatio = state.liveEnvActiveHist.length >= 20 ? (activeEnvCnt / state.liveEnvActiveHist.length) : 0;
    const subBassClean = Math.max(0, rawSubBassMean - 1.18 * (state.liveNoiseSubBass || 0));
    const vocalFormantMean = (formantCleanSum / formantCount) + 1e-13;
    const subBassRatio = subBassClean / vocalFormantMean;

    // 3. Tổng hợp điểm xác suất Giọng nói con người (0..1.4)
    let score = 0;
    if (bestPitchCorr >= 0.17) {
      score += Math.min(0.62, (bestPitchCorr - 0.12) * 1.45);
    }
    if (sfm <= 0.62) {
      score += Math.min(0.28, (0.64 - sfm) * 0.85);
    }
    if (crest >= 3.8) {
      score += Math.min(0.22, (crest - 3.0) * 0.036);
    }
    if (excessSnr >= 0.14) {
      score += Math.min(0.30, excessSnr * 0.28);
    } else if (excessSnr < 0.07) {
      score -= 0.20;
    }

    // CHỈ phạt nhạc nền khi Lumi thực sự đang phát nhạc (hoặc ca sĩ ngân nốt phẳng >= 480ms trên nền nhạc to liên tục)
    const isSustainedSingingBed = isMediaPlayingNow
      ? ((state.liveNoteHoldStreak >= 10 && envFillRatio >= 0.86) || (subBassRatio >= 3.4 && envFillRatio >= 0.88))
      : (state.liveNoteHoldStreak >= 13 && envFillRatio >= 0.92 && rms >= 0.018);
    if (isSustainedSingingBed && excessSnr < 2.2) {
      score -= 0.34;
    }

    const minPitchReq = isMediaPlayingNow ? 0.22 : 0.17;
    const minScoreReq = isMediaPlayingNow ? 0.45 : 0.32;
    const noiseFloorRms = Math.max(0.00016, Math.min(0.024, state.liveNoiseRms || 0.00035));
    const minRmsReq = state.liveVadRecording
      ? Math.max(0.00032, noiseFloorRms * 1.35)
      : Math.max(0.00048, noiseFloorRms * 1.82);
    const minExcessReq = state.liveVadRecording ? 0.09 : 0.16;
    const isVoicedFrame = isCalibrated &&
      (rms >= minRmsReq) &&
      (excessSnr >= minExcessReq) &&
      (bestPitchCorr >= minPitchReq) &&
      (score >= minScoreReq);

    if (!isVoicedFrame) {
      if (state.liveVoiceTurn === 'listening' && rms >= 0.00003 && (bestPitchCorr < 0.19 || excessSnr < 0.32)) {
        for (let k = 0; k < vCount; k++) {
          state.liveNoiseSpec[k] = state.liveNoiseSpec[k] * 0.92 + curSpec[k] * 0.08;
        }
        state.liveNoiseSubBass = (state.liveNoiseSubBass || rawSubBassMean) * 0.92 + rawSubBassMean * 0.08;
        state.liveNoiseRms = Math.max(0.00016, Math.min(0.024, noiseFloorRms * 0.93 + Math.min(rms, noiseFloorRms * 1.9) * 0.07));
      }
      state.liveStationaryFrames = 0;
      state.liveVoicedStreak = Math.max(0, state.liveVoicedStreak - 1);
    } else {
      state.liveStationaryFrames += 1;
      if (state.liveStationaryFrames > 38 && (bestPitchCorr < 0.27 || state.liveNoteHoldStreak >= 12)) {
        const adapt = 0.06;
        for (let k = 0; k < vCount; k++) {
          const capVal = Math.min(state.liveNoiseSpec[k] * 1.4, curSpec[k]);
          state.liveNoiseSpec[k] = state.liveNoiseSpec[k] * (1 - adapt) + capVal * adapt;
        }
        state.liveNoiseRms = Math.max(0.00016, Math.min(0.024, noiseFloorRms * 0.94 + rms * 0.06));
      }
      state.liveVoicedStreak = Math.min(40, state.liveVoicedStreak + 1);
    }

    state.liveHumanVoiceScore = Math.max(0, score);
    if (isVoicedFrame && state.liveVoicedStreak >= 2) {
      // Khuếch đại trực quan ngay cả khi nói rất nhỏ (rms = 0.0015 -> visual ~ 0.48)
      const softNorm = Math.min(1, Math.pow(Math.min(1, rms / 0.035), 0.38));
      state.liveHumanVoiceVisual = Math.max(0.32, Math.min(1, softNorm * 0.65 + Math.min(0.35, score * 0.32)));
    } else if (!state.liveVadRecording) {
      state.liveHumanVoiceVisual = state.liveHumanVoiceVisual * 0.55;
      if (state.liveHumanVoiceVisual < 0.03) state.liveHumanVoiceVisual = 0;
    }

    return {
      rms: rms,
      peak: peak,
      pitchCorr: bestPitchCorr,
      sfm: sfm,
      crest: crest,
      excessSnr: excessSnr,
      score: score,
      isVoicedFrame: isVoicedFrame
    };
  }

  function startLiveVadMonitor() {
    if (state.liveVadTimer) {
      clearInterval(state.liveVadTimer);
      state.liveVadTimer = null;
    }
    state.liveNoiseSpec = null;
    state.liveNoiseRms = 0.00035;
    state.liveVoicedStreak = 0;
    state.liveStationaryFrames = 0;
    state.liveVadWarmFrames = 0;
    state.livePitchLagPrev = 0;
    state.liveNoteHoldStreak = 0;
    state.liveEnvActiveHist = [];
    state.liveHumanVoiceScore = 0;
    state.liveHumanVoiceVisual = 0;
    state.liveVadSpeechStartAt = 0;
    state.liveVadSilenceStartAt = 0;
    state.liveBargeInFrames = 0;

    state.liveVadTimer = setInterval(function () {
      if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted || !state.voiceAnalyser) {
        if (state.liveVadRecording) stopLiveVadRecorder(true);
        state.liveBargeInFrames = 0;
        state.liveHumanVoiceVisual = 0;
        return;
      }

      const sr = (state.voiceAudioCtx && state.voiceAudioCtx.sampleRate) || 48000;
      const vm = evaluateHumanVoiceFrame(state.voiceAnalyser, sr);

      // Barge-In: cho phép ngắt lời cả khi Lumi đang nói hoặc đang suy nghĩ (thinking >= 650ms) khi phát hiện đúng giọng người
      const canBargeThinking = (state.liveVoiceTurn === 'thinking' && (Date.now() - (state.liveLastCommittedAt || 0)) > 300);
      if (state.liveVoiceTurn === 'speaking' || state.liveDuplexSpeaking || canBargeThinking) {
        if (vm.isVoicedFrame && vm.rms >= 0.0045 && vm.pitchCorr >= 0.16 && vm.excessSnr >= 0.22) {
          state.liveBargeInFrames += 1;
          if (state.liveBargeInFrames >= 2) {
            state.liveBargeInFrames = 0;
            state.liveTurnSeq += 1;
            cancelLiveSpeechOutput();
            state.livePcmPreRoll = [];
            state.liveSpeechEndedAt = 0;
            if (state.liveWs && state.liveWs.readyState === 1) {
              try { state.liveWs.send(JSON.stringify({ type: 'reset_turn' })); } catch (_e) {}
            }
            playLiveEarcon('interrupt');
            setLiveVoiceTurn('listening');
            state.liveVadSpeechStartAt = Date.now();
            startLiveVadCaptureClip(true);
          }
        } else {
          state.liveBargeInFrames = Math.max(0, state.liveBargeInFrames - 1);
        }
        return;
      }
      state.liveBargeInFrames = 0;

      const cooldownMs = Math.max(95, Math.min(600, Number(state.liveEchoCooldownMs) || 135));
      if (state.liveVoiceTurn !== 'listening' || (Date.now() - state.liveSpeechEndedAt) < cooldownMs) {
        if (state.liveVadRecording && !state.liveManualCapture) stopLiveVadRecorder(true);
        state.liveVadSpeechStartAt = 0;
        state.liveVadSilenceStartAt = 0;
        return;
      }

      const now = Date.now();
      const mediaOnNow = Boolean(state.studioMediaAudio && !state.studioMediaAudio.paused && !state.studioMediaAudio.ended);
      const minStreak = mediaOnNow ? 3 : 2;
      // Khi chưa thu: cần >= 2 khung giọng người (~80ms khi yên tĩnh, 120ms khi mở nhạc) để bắt nhạy ngay từ âm đầu nhưng vẫn chặn tiếng click chuột;
      // Khi đã vào câu nói: duy trì thu kể cả phụ âm nhẹ cuối từ dù nói rất bé!
      const sustainRmsFloor = Math.max(0.00032, (state.liveNoiseRms || 0.00035) * 1.32);
      const isHumanSpeechActive = state.liveVadRecording
        ? (vm.isVoicedFrame || (vm.rms >= sustainRmsFloor && vm.score >= 0.28 && vm.excessSnr >= 0.09))
        : (vm.isVoicedFrame && state.liveVoicedStreak >= minStreak);

      if (isHumanSpeechActive) {
        state.liveVadSilenceStartAt = 0;
        if (!state.liveVadRecording) {
          state.liveVadSpeechStartAt = now;
          startLiveVadCaptureClip(false);
        } else if (!state.liveManualCapture && (now - state.liveVadSpeechStartAt) >= 7500) {
          stopLiveVadRecorder(false);
        }
      } else if (state.liveVadRecording && !state.liveManualCapture) {
        if (!state.liveVadSilenceStartAt) state.liveVadSilenceStartAt = now;
        const spokenSpan = now - state.liveVadSpeechStartAt;
        const silenceLimit = spokenSpan >= 350 ? 220 : 260;
        if ((now - state.liveVadSilenceStartAt) >= silenceLimit) {
          stopLiveVadRecorder(false);
        }
      }
    }, 40);
  }

  async function refreshLiveSpeakerSelector() {
    if (!liveVoiceSpeakerSelect || !liveVoiceSpeakerPill || !navigator.mediaDevices || typeof navigator.mediaDevices.enumerateDevices !== 'function') return;
    const supportsSinkId = typeof HTMLMediaElement !== 'undefined' && 'setSinkId' in HTMLMediaElement.prototype;
    if (!supportsSinkId) {
      liveVoiceSpeakerPill.hidden = true;
      return;
    }
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const defaultOut = devices.find(function (d) { return d.kind === 'audiooutput' && d.deviceId === 'default'; });
      const outputs = devices.filter(function (d) {
        return d.kind === 'audiooutput' && d.deviceId && d.deviceId !== 'default' && d.deviceId !== 'communications';
      });
      if (!outputs.length) {
        liveVoiceSpeakerPill.hidden = true;
        return;
      }
      liveVoiceSpeakerPill.hidden = false;
      liveVoiceSpeakerSelect.replaceChildren();

      const defOpt = document.createElement('option');
      defOpt.value = '';
      const rawDefLbl = (defaultOut && defaultOut.label) ? defaultOut.label.replace(/^Default\s*-\s*/i, '').trim() : '';
      defOpt.textContent = rawDefLbl ? ('Loa: ' + rawDefLbl.slice(0, 26)) : 'Loa mặc định';
      liveVoiceSpeakerSelect.appendChild(defOpt);

      outputs.forEach(function (d, idx) {
        const opt = document.createElement('option');
        opt.value = d.deviceId;
        opt.textContent = d.label || ('Loa #' + (idx + 1));
        liveVoiceSpeakerSelect.appendChild(opt);
      });

      if (state.selectedSpeakerId && Array.from(liveVoiceSpeakerSelect.options).some(function (o) { return o.value === state.selectedSpeakerId; })) {
        liveVoiceSpeakerSelect.value = state.selectedSpeakerId;
      } else {
        liveVoiceSpeakerSelect.value = '';
      }
    } catch (err) {
      recordClientDiag('refreshLiveSpeakerSelector', err);
    }
  }

  async function refreshLiveMicSelector(activeStream) {
    if (!liveVoiceMicSelect || !navigator.mediaDevices || typeof navigator.mediaDevices.enumerateDevices !== 'function') return;
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const mics = devices.filter(function (d) {
        return d.kind === 'audioinput' && d.deviceId && d.deviceId !== 'default' && d.deviceId !== 'communications' && !isVirtualLoopbackMicLabel(d.label);
      });
      const activeTrack = activeStream && activeStream.getAudioTracks && activeStream.getAudioTracks()[0];
      const activeDevId = (activeTrack && activeTrack.getSettings && activeTrack.getSettings().deviceId) || state.selectedMicId || '';

      liveVoiceMicSelect.replaceChildren();
      const defOpt = document.createElement('option');
      defOpt.value = '';
      defOpt.textContent = 'Micro mặc định';
      liveVoiceMicSelect.appendChild(defOpt);

      mics.forEach(function (d, idx) {
        const opt = document.createElement('option');
        opt.value = d.deviceId;
        opt.textContent = d.label || ('Micro #' + (idx + 1));
        liveVoiceMicSelect.appendChild(opt);
      });

      if (activeDevId && Array.from(liveVoiceMicSelect.options).some(function (o) { return o.value === activeDevId; })) {
        liveVoiceMicSelect.value = activeDevId;
      } else {
        liveVoiceMicSelect.value = state.selectedMicId || '';
      }
    } catch (err) {
      recordClientDiag('refreshLiveMicSelector', err);
    }
  }

  async function acquireLiveMicStream(overrideDeviceId) {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      throw new Error('NO_MEDIA_DEVICES');
    }
    const targetDevId = overrideDeviceId || state.selectedMicId || '';
    const attempts = [];
    const rich = {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: Boolean(state.micAutoGainControl)
    };
    if (targetDevId) {
      attempts.push({ audio: Object.assign({}, rich, { deviceId: { exact: targetDevId } }), video: false });
      attempts.push({ audio: Object.assign({}, rich, { deviceId: { ideal: targetDevId } }), video: false });
    } else {
      attempts.push({ audio: rich, video: false });
    }
    attempts.push({ audio: true, video: false });

    let lastErr = null;
    for (let i = 0; i < attempts.length; i++) {
      try {
        return await navigator.mediaDevices.getUserMedia(attempts[i]);
      } catch (err) {
        lastErr = err;
        const name = (err && err.name) || '';
        if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
          throw err;
        }
      }
    }
    throw lastErr || new Error('MIC_OPEN_FAILED');
  }

  function scheduleLiveSpeechRecRestart(delayMs) {
    clearLiveRecRestartTimer();
    if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted || state.liveVadMode) return;
    state.liveRecRestartTimer = setTimeout(function () {
      state.liveRecRestartTimer = null;
      ensureLiveSpeechRecognitionRunning();
    }, Math.max(160, Number(delayMs) || 220));
  }

  function ensureLiveSpeechRecognitionRunning() {
    if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted || state.liveVadMode) return;
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      state.liveVadMode = true;
      return;
    }
    if (state.voiceRecognition) {
      try {
        state.voiceRecognition.start();
        return;
      } catch (err) {
        if (err && err.name === 'InvalidStateError') return;
      }
    }
    startLiveSpeechRecognition();
  }

  function startLiveSpeechRecognition() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec || !state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) {
      state.liveVadMode = true;
      return;
    }
    if (state.voiceRecognition) {
      try { state.voiceRecognition.onend = null; state.voiceRecognition.onerror = null; state.voiceRecognition.abort(); } catch (_e) {}
      state.voiceRecognition = null;
    }

    try {
      const rec = new SpeechRec();
      rec.lang = getBcp47(state.lang);
      rec.continuous = true;
      rec.interimResults = true;
      rec.maxAlternatives = 1;

      rec.onstart = function () {
        state.liveRecErrorStreak = 0;
      };

      rec.onresult = function (ev) {
        if (state.liveMicMuted || !state.liveVoiceOpen || state.liveVoiceClosing) return;
        let interim = '';
        let finalTranscript = '';
        for (let i = ev.resultIndex; i < ev.results.length; i++) {
          const txt = (ev.results[i][0] && ev.results[i][0].transcript) || '';
          if (ev.results[i].isFinal) finalTranscript += txt;
          else interim += txt;
        }

        const cleanInterim = interim.trim();
        const cleanFinal = finalTranscript.trim();

        if (cleanInterim) {
          if (isLikelySelfEcho(cleanInterim)) return;
          state.liveRecGotTextThisTurn = true;
          if (state.liveVoiceTurn === 'speaking' || state.liveVoiceTurn === 'thinking') {
            state.liveTurnSeq += 1;
            cancelLiveSpeechOutput();
          }
          state.livePendingInterim = cleanInterim;
          setLiveVoiceTurn('listening', cleanInterim);

          clearLiveEndpointTimer();
          const commitDelay = Math.max(120, Math.min(450, Number(state.liveUtteranceDebounceMs) || 140));
          state.liveEndpointTimer = setTimeout(function () {
            if (state.livePendingInterim && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
              commitLiveVoiceUtterance(state.livePendingInterim, 'webspeech');
            }
          }, commitDelay);
        }

        if (cleanFinal) {
          if (isLikelySelfEcho(cleanFinal)) return;
          state.liveRecGotTextThisTurn = true;
          if (state.liveVoiceTurn === 'speaking' || state.liveVoiceTurn === 'thinking') {
            state.liveTurnSeq += 1;
            cancelLiveSpeechOutput();
          }
          commitLiveVoiceUtterance(cleanFinal, 'webspeech');
        }
      };

      rec.onerror = function (ev) {
        const errCode = (ev && ev.error) || '';
        if (errCode === 'no-speech' || errCode === 'aborted') return;
        if (errCode === 'not-allowed' || errCode === 'service-not-allowed') {
          state.liveWebSpeechBlocked = true;
          if (!state.voiceAudioStream) {
            setLiveVoiceTurn('muted', 'Trình duyệt chưa cấp quyền Micro — hãy bấm biểu tượng Micro trên thanh địa chỉ.');
          } else {
            state.liveVadMode = true;
          }
          return;
        }
        state.liveRecErrorStreak += 1;
        // Không bao giờ tắt vĩnh viễn WebSpeech khi chỉ nghẽn mạng tạm thời: tự khởi động lại mềm sau 1.2s trong khi VAD + Live WS vẫn thu song song!
        try { rec.onend = null; rec.abort(); } catch (_e) {}
        if (state.voiceRecognition === rec) state.voiceRecognition = null;
        if (state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted && !state.usingNonDefaultMic && state.liveWsMode !== 'duplex') {
          const backoffMs = Math.min(3500, 750 * state.liveRecErrorStreak);
          scheduleLiveSpeechRecRestart(backoffMs);
        }
      };

      rec.onend = function () {
        if (state.livePendingInterim && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
          commitLiveVoiceUtterance(state.livePendingInterim, 'webspeech');
        }
        if (state.voiceRecognition === rec) state.voiceRecognition = null;
        if (state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted && !state.liveVadMode && !state.liveWebSpeechBlocked) {
          scheduleLiveSpeechRecRestart(180);
        }
      };

      rec.start();
      state.voiceRecognition = rec;
    } catch (err) {
      recordClientDiag('startLiveSpeechRecognition', err);
      state.liveVadMode = true;
    }
  }

  function isPreferredBuiltinArrayMicLabel(rawLabel) {
    return /(microphone\s*array|internal\s*mic|built-in\s*mic|dmic|digital\s*mic)/i.test(String(rawLabel || ''));
  }

  function isExternalHeadsetOrUsbMicLabel(rawLabel) {
    return /(usb|bluetooth|airpods|buds|wireless|headset|webcam|jabra|hyperx|razer|fifine|logitech|rode|shure)/i.test(String(rawLabel || ''));
  }

  async function startLiveVoiceAudioPipeline() {
    state.liveRecErrorStreak = 0;
    state.liveVadMode = false;
    state.usingNonDefaultMic = false;
    state.livePendingInterim = '';
    state.liveManualCapture = false;
    state.liveOrbSmoothLevel = 0;
    state.voicePeakObserved = 0;
    syncManualRecAttr();
    clearLiveEndpointTimer();
    clearLiveRecRestartTimer();
    if (state.voiceZeroWarnTimer) {
      clearTimeout(state.voiceZeroWarnTimer);
      state.voiceZeroWarnTimer = null;
    }

    let micReady = false;
    if (navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === 'function') {
      try {
        let stream = await acquireLiveMicStream();
        if (!state.liveVoiceOpen || state.liveVoiceClosing) {
          stream.getTracks().forEach(function (t) { t.stop(); });
          return;
        }
        let primaryTrack = stream.getAudioTracks()[0];
        const devs = await navigator.mediaDevices.enumerateDevices().catch(function () { return []; });
        const defaultIn = devs.find(function (d) { return d.kind === 'audioinput' && d.deviceId === 'default'; });

        if (primaryTrack && isVirtualLoopbackMicLabel(primaryTrack.label) && !state.liveAutoMicSwitched) {
          const realMic = devs.find(function (d) {
            return d.kind === 'audioinput' && d.deviceId && d.deviceId !== 'default' && d.deviceId !== 'communications' && !isVirtualLoopbackMicLabel(d.label);
          });
          if (realMic) {
            stream.getTracks().forEach(function (t) { t.stop(); });
            state.liveAutoMicSwitched = true;
            state.selectedMicId = realMic.deviceId;
            stream = await acquireLiveMicStream(realMic.deviceId);
            primaryTrack = stream.getAudioTracks()[0];
          }
        } else if (
          primaryTrack &&
          !state.selectedMicId &&
          !state.liveAutoMicSwitched &&
          !isPreferredBuiltinArrayMicLabel(primaryTrack.label) &&
          !isExternalHeadsetOrUsbMicLabel(primaryTrack.label)
        ) {
          // Laptop Windows Realtek có cổng 3.5mm (Microphone) chiếm IN[0] nhưng không thu tiếng -> tự ưu tiên Microphone Array tích hợp trên màn hình
          const arrayMic = devs.find(function (d) {
            return d.kind === 'audioinput' && d.deviceId && d.deviceId !== 'default' && d.deviceId !== 'communications' &&
              !isVirtualLoopbackMicLabel(d.label) && isPreferredBuiltinArrayMicLabel(d.label);
          });
          if (arrayMic) {
            try {
              const arrayStream = await acquireLiveMicStream(arrayMic.deviceId);
              stream.getTracks().forEach(function (t) { t.stop(); });
              stream = arrayStream;
              primaryTrack = stream.getAudioTracks()[0];
              state.liveAutoMicSwitched = true;
            } catch (switchErr) {
              recordClientDiag('preferArrayMic', switchErr);
            }
          }
        }

        if (!state.liveVoiceOpen || state.liveVoiceClosing) {
          stream.getTracks().forEach(function (t) { t.stop(); });
          return;
        }

        if (primaryTrack && defaultIn && defaultIn.groupId && primaryTrack.getSettings) {
          const trackGroup = primaryTrack.getSettings().groupId || '';
          if (trackGroup && trackGroup !== defaultIn.groupId) {
            state.usingNonDefaultMic = true;
          }
        }
        if (state.selectedMicId || state.liveAutoMicSwitched) {
          const stripDefPrefix = function (lbl) {
            return String(lbl || '').replace(/^(?:Default|Mặc\s*định|Communications|Liên\s*lạc)\s*-\s*/i, '').trim().toLowerCase();
          };
          const defClean = defaultIn ? stripDefPrefix(defaultIn.label) : '';
          const curClean = primaryTrack ? stripDefPrefix(primaryTrack.label) : '';
          if (defClean && curClean && defClean !== curClean) {
            state.usingNonDefaultMic = true;
          } else if (!state.selectedMicId) {
            state.usingNonDefaultMic = false;
          }
        }

        state.voiceAudioStream = stream;
        micReady = true;
        refreshLiveMicSelector(stream);
        refreshLiveSpeakerSelector();
        refreshMicrophoneOptions();

        if (primaryTrack) {
          primaryTrack.enabled = !state.liveMicMuted;
          primaryTrack.onended = function () {
            if (!state.liveVoiceOpen || state.liveVoiceClosing) return;
            recordClientDiag('micTrackEnded', 'Physical microphone disconnected');
            showToast('Micro vừa ngắt kết nối — đang chuyển sang thiết bị dự phòng...');
            state.selectedMicId = '';
            stopLiveVoiceAudioPipeline();
            startLiveVoiceAudioPipeline();
          };
        }

        const actx = ensureLiveAudioGraphReady();
        if (actx) {
          const source = actx.createMediaStreamSource(stream);
          // Lọc thông dải giọng nói trung thực (105Hz - 4300Hz), KHÔNG dùng Compressor trước Analyser để không tự khuếch đại tiếng ồn phòng!
          const hpFilter = actx.createBiquadFilter();
          hpFilter.type = 'highpass';
          hpFilter.frequency.value = 60;
          hpFilter.Q.value = 0.707;

          const lpFilter = actx.createBiquadFilter();
          lpFilter.type = 'lowpass';
          lpFilter.frequency.value = 4300;
          lpFilter.Q.value = 0.707;

          const analyser = actx.createAnalyser();
          analyser.fftSize = 1024;
          analyser.smoothingTimeConstant = 0.24;
          const silentSink = actx.createGain();
          silentSink.gain.value = 0;

          source.connect(hpFilter);
          hpFilter.connect(lpFilter);
          lpFilter.connect(analyser);

          state.livePcmPreRoll = [];
          state.livePcmChunks = [];
          state.liveAdaptiveSpeechGain = 3.2;
          state.liveAudioWorkletActive = false;

          const handleCapturedPcm16Chunk = function (rawPcm16, precomputedRms) {
            if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
            if (!rawPcm16 || !rawPcm16.length) return;
            let chunkRms = Number(precomputedRms);
            if (!Number.isFinite(chunkRms)) {
              let sq = 0;
              for (let i = 0; i < rawPcm16.length; i++) {
                const v = rawPcm16[i] / 32768.0;
                sq += v * v;
              }
              chunkRms = Math.sqrt(sq / rawPcm16.length);
            }

            const boostGateRms = Math.max(0.00032, (state.liveNoiseRms || 0.00035) * 1.22);
            if (state.liveVadRecording) {
              if (chunkRms >= boostGateRms) {
                const desiredGain = Math.min(12.0, Math.max(1.30, 0.090 / (chunkRms + 0.0004)));
                state.liveAdaptiveSpeechGain = state.liveAdaptiveSpeechGain * 0.62 + desiredGain * 0.38;
              }
              const effGain = chunkRms >= boostGateRms ? state.liveAdaptiveSpeechGain : 1.0;
              const boosted = boostPcm16ChunkForSpeech(rawPcm16, effGain);
              state.livePcmChunks.push(boosted);
              if (state.liveWsStreamingClip && state.liveWs && state.liveWs.readyState === 1) {
                const b64 = int16ToBase64(boosted);
                if (b64) {
                  try { state.liveWs.send(JSON.stringify({ type: 'pcm', data: b64 })); } catch (_e) { state.liveWsStreamingClip = false; }
                }
              }
            } else {
              if (state.liveVoicedStreak >= 1 && chunkRms >= boostGateRms) {
                const desiredGain = Math.min(12.0, Math.max(1.30, 0.090 / (chunkRms + 0.0004)));
                state.liveAdaptiveSpeechGain = state.liveAdaptiveSpeechGain * 0.6 + desiredGain * 0.4;
              }
              state.livePcmPreRoll.push(rawPcm16);
              if (state.livePcmPreRoll.length > 12) {
                state.livePcmPreRoll.shift();
              }
            }
          };

          let workletAttached = false;
          if (actx.audioWorklet && typeof actx.audioWorklet.addModule === 'function' && typeof window.AudioWorkletNode === 'function') {
            try {
              await actx.audioWorklet.addModule('/assets/js/lumi-pcm-worklet.js?v=26');
              if (state.liveVoiceOpen && !state.liveVoiceClosing) {
                const wNode = new window.AudioWorkletNode(actx, 'lumi-pcm-capture-processor');
                wNode.port.onmessage = function (ev) {
                  const d = ev && ev.data;
                  if (d && d.pcm16) {
                    const arr = d.pcm16 instanceof Int16Array ? d.pcm16 : new Int16Array(d.pcm16);
                    handleCapturedPcm16Chunk(arr, d.rms);
                  }
                };
                analyser.connect(wNode);
                wNode.connect(silentSink);
                state.voiceWorkletNode = wNode;
                state.liveAudioWorkletActive = true;
                workletAttached = true;
              }
            } catch (wErr) {
              recordClientDiag('audioWorkletFallbackToScriptProc', wErr);
            }
          }

          if (!workletAttached && typeof actx.createScriptProcessor === 'function') {
            const pcmProc = actx.createScriptProcessor(2048, 1, 1);
            pcmProc.onaudioprocess = function (ev) {
              if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
              const inCh = ev.inputBuffer.getChannelData(0);
              const rawPcm16 = downsampleFloat32ToInt16(inCh, actx.sampleRate || 48000, 16000);
              handleCapturedPcm16Chunk(rawPcm16, NaN);
            };
            analyser.connect(pcmProc);
            pcmProc.connect(silentSink);
            state.voicePcmProcessor = pcmProc;
          } else if (!workletAttached) {
            analyser.connect(silentSink);
          }
          silentSink.connect(actx.destination);

          state.voiceHighpassFilter = hpFilter;
          state.voicePreGain = lpFilter;
          state.voiceCompressor = null;
          state.voiceAnalyser = analyser;
          state.voiceSilentSink = silentSink;
          state.voiceFreqData = new Uint8Array(analyser.frequencyBinCount);
          state.voiceTimeData = new Uint8Array(analyser.fftSize);
          state.liveVadTimeData = new Uint8Array(analyser.fftSize);
        }
        startLiveVadMonitor();
        openLiveWebSocketBridge();

        state.voiceZeroWarnTimer = setTimeout(async function () {
          if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
          if (state.liveVoiceTurn !== 'listening' || state.liveTurnCommitCount > 0 || state.voicePeakObserved >= 0.020) return;
          if (!state.liveAutoMicSwitched && navigator.mediaDevices && typeof navigator.mediaDevices.enumerateDevices === 'function') {
            try {
              const allDevs = await navigator.mediaDevices.enumerateDevices();
              const activeTrack = state.voiceAudioStream && state.voiceAudioStream.getAudioTracks()[0];
              const curId = (activeTrack && activeTrack.getSettings && activeTrack.getSettings().deviceId) || '';
              const curLabel = ((activeTrack && activeTrack.label) || '').toLowerCase();
              const altMic = allDevs.find(function (d) {
                if (d.kind !== 'audioinput' || !d.deviceId || d.deviceId === 'default' || d.deviceId === 'communications' || d.deviceId === curId) return false;
                if (isVirtualLoopbackMicLabel(d.label)) return false;
                const lbl = (d.label || '').toLowerCase();
                return lbl.indexOf('array') !== -1 || (curLabel.indexOf('array') === -1 && lbl.indexOf('mic') !== -1);
              });
              if (altMic) {
                state.liveAutoMicSwitched = true;
                state.selectedMicId = altMic.deviceId;
                if (liveVoiceMicSelect) liveVoiceMicSelect.value = altMic.deviceId;
                if (qsMicSelect) qsMicSelect.value = altMic.deviceId;
                saveAudioPrefs();
                stopLiveVoiceAudioPipeline();
                setLiveVoiceTurn('listening', 'Đã tự chuyển sang ' + (altMic.label || 'Micro dự phòng') + ' — mời bạn nói thử.');
                startLiveVoiceAudioPipeline();
                return;
              }
            } catch (err) {
              recordClientDiag('autoSwitchZeroMic', err);
            }
          }
          if (voiceLiveTranscript && state.liveVoiceTurn === 'listening' && !state.livePendingInterim && !state.liveVadRecording) {
            voiceLiveTranscript.textContent = 'Hãy nói gần Micro hoặc chọn đúng Micro / Loa ở góc trên bên phải màn hình.';
          }
        }, 3600);
      } catch (err) {
        recordClientDiag('startLiveVoiceAudioPipeline', err);
        const errName = (err && err.name) || '';
        if (errName === 'NotAllowedError' || errName === 'PermissionDeniedError') {
          setLiveVoiceTurn('muted', 'Bạn chưa cấp quyền Micro cho trình duyệt. Bạn vẫn có thể bấm nút Nhập chữ nhanh bên dưới để trò chuyện.');
          return;
        }
        if (voiceLiveTranscript && state.liveVoiceOpen) {
          voiceLiveTranscript.textContent = 'Không mở được Micro (' + (errName || 'thiết bị bận') + '). Hãy thử đổi Micro ở góc trên.';
        }
      }
    }

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (state.usingNonDefaultMic && micReady) {
      // Chrome WebSpeech luôn khóa cứng vào thiết bị IN[0] của hệ điều hành, nên khi thu qua Micro Array phụ ta dùng trực tiếp VAD + Gemini Multimodal STT
      state.liveVadMode = true;
    } else if (SpeechRec && state.liveVoiceOpen && !state.liveVoiceClosing) {
      startLiveSpeechRecognition();
    } else if (micReady) {
      state.liveVadMode = true;
    } else if (state.liveVoiceOpen && !state.liveVoiceClosing) {
      setLiveVoiceTurn('muted', 'Không tìm thấy Micro khả dụng trên thiết bị này.');
    }
    startLiveAlwaysOnWatchdog();
  }

  function startLiveAlwaysOnWatchdog() {
    if (state.liveAlwaysOnWatchdogTimer) {
      clearInterval(state.liveAlwaysOnWatchdogTimer);
      state.liveAlwaysOnWatchdogTimer = null;
    }
    state.liveAlwaysOnWatchdogTimer = setInterval(function () {
      if (!state.liveVoiceOpen || state.liveVoiceClosing || state.liveMicMuted) return;
      // 1. Tự đánh thức AudioContext nếu trình duyệt tạm dừng
      if (state.voiceAudioCtx && state.voiceAudioCtx.state === 'suspended') {
        try { state.voiceAudioCtx.resume().catch(function () {}); } catch (_e) {}
      }
      // 2. Tự mở lại luồng Micro nếu track phần cứng bị tắt hoặc ngắt đột ngột
      const trk = state.voiceAudioStream && state.voiceAudioStream.getAudioTracks && state.voiceAudioStream.getAudioTracks()[0];
      if (!trk || trk.readyState === 'ended') {
        if (!state.liveReopeningMic) {
          state.liveReopeningMic = true;
          startLiveVoiceAudioPipeline().finally(function () { state.liveReopeningMic = false; });
        }
        return;
      }
      if (!trk.enabled) {
        trk.enabled = true;
      }
      // 3. Tự nối lại cầu nối WebSocket /api/live/ws nếu bị rớt kết nối
      if (!state.liveWs || state.liveWs.readyState > 1) {
        openLiveWebSocketBridge();
      }
      // 4. Tự kích hoạt lại Chrome WebSpeech song song nếu bị dừng giữa chừng ở trạng thái đang nghe
      if (
        state.liveVoiceTurn === 'listening' &&
        !state.usingNonDefaultMic &&
        !state.liveVadMode &&
        !state.liveWebSpeechBlocked &&
        state.liveWsMode !== 'duplex' &&
        !state.voiceRecognition &&
        !state.liveRecRestartTimer
      ) {
        ensureLiveSpeechRecognitionRunning();
      }
    }, 1500);
  }

  function stopLiveVoiceAudioPipeline() {
    state.liveTurnSeq += 1;
    if (state.liveAlwaysOnWatchdogTimer) {
      clearInterval(state.liveAlwaysOnWatchdogTimer);
      state.liveAlwaysOnWatchdogTimer = null;
    }
    if (state.liveWsReconnectTimer) {
      clearTimeout(state.liveWsReconnectTimer);
      state.liveWsReconnectTimer = null;
    }
    clearLiveEndpointTimer();
    clearLiveRecRestartTimer();
    clearLiveFillerTimer();
    clearLiveCoalesceTimer();
    state.liveCoalescedPrefix = '';
    state.liveSttQueue = [];
    closeLiveWebSocketBridge();
    if (state.voiceZeroWarnTimer) {
      clearTimeout(state.voiceZeroWarnTimer);
      state.voiceZeroWarnTimer = null;
    }
    state.livePendingInterim = '';
    state.liveManualCapture = false;
    state.liveOrbSmoothLevel = 0;
    syncManualRecAttr();
    if (state.liveVadTimer) {
      clearInterval(state.liveVadTimer);
      state.liveVadTimer = null;
    }
    stopLiveVadRecorder(true);
    cancelLiveSpeechOutput();
    if (state.voiceRecognition) {
      try {
        state.voiceRecognition.onend = null;
        state.voiceRecognition.onerror = null;
        state.voiceRecognition.abort();
      } catch (_e) {}
      state.voiceRecognition = null;
    }
    if (state.voiceHighpassFilter) {
      try { state.voiceHighpassFilter.disconnect(); } catch (_e) {}
      state.voiceHighpassFilter = null;
    }
    if (state.voicePreGain) {
      try { state.voicePreGain.disconnect(); } catch (_e) {}
      state.voicePreGain = null;
    }
    if (state.voiceCompressor) {
      try { state.voiceCompressor.disconnect(); } catch (_e) {}
      state.voiceCompressor = null;
    }
    if (state.voiceWorkletNode) {
      try {
        if (state.voiceWorkletNode.port) state.voiceWorkletNode.port.onmessage = null;
        state.voiceWorkletNode.disconnect();
      } catch (_e) {}
      state.voiceWorkletNode = null;
    }
    state.liveAudioWorkletActive = false;
    if (state.voicePcmProcessor) {
      try {
        state.voicePcmProcessor.onaudioprocess = null;
        state.voicePcmProcessor.disconnect();
      } catch (_e) {}
      state.voicePcmProcessor = null;
    }
    state.livePcmPreRoll = [];
    state.livePcmChunks = [];
    if (state.voiceSilentSink) {
      try { state.voiceSilentSink.disconnect(); } catch (_e) {}
      state.voiceSilentSink = null;
    }
    if (state.voiceAudioStream) {
      state.voiceAudioStream.getTracks().forEach(function (t) {
        t.onended = null;
        t.stop();
      });
      state.voiceAudioStream = null;
    }
    state.voiceAnalyser = null;
    state.voiceFreqData = null;
    state.voiceTimeData = null;
    state.liveVadTimeData = null;
    if (liveVoiceOverlay) {
      liveVoiceOverlay.setAttribute('data-hearing', 'false');
      liveVoiceOverlay.setAttribute('data-manual-rec', 'false');
      liveVoiceOverlay.style.setProperty('--voice-level', '0');
      liveVoiceOverlay.style.setProperty('--voice-vib-x', '0px');
      liveVoiceOverlay.style.setProperty('--voice-vib-y', '0px');
      liveVoiceOverlay.style.setProperty('--voice-scale-x', '1');
      liveVoiceOverlay.style.setProperty('--voice-scale-y', '1');
    }
  }

  function openLiveVoiceMode(triggerEl) {
    if (!liveVoiceOverlay || !voiceOrbSlot || !voiceOrbCarrier) return;
    if (state.isEstop) {
      showToast('Hệ thống đang khóa Dừng khẩn cấp. Hãy mở khóa trước khi thoại.');
      return;
    }

    if (state.liveVoiceClosing) {
      if (state.liveCloseFinishTimer) {
        clearTimeout(state.liveCloseFinishTimer);
        state.liveCloseFinishTimer = null;
      }
      voiceOrbCarrier.classList.remove('is-returning');
      state.liveVoiceClosing = false;
      state.liveVoiceOpen = false;
    } else if (state.liveVoiceOpen) {
      return;
    }

    if (state.liveOpenSettleTimer) {
      clearTimeout(state.liveOpenSettleTimer);
      state.liveOpenSettleTimer = null;
    }
    if (state.isGenerating) abortActiveChatRequest();
    if (state.isVoiceActive) stopInlineDictation();

    touchUserActivity();
    const sourceEl = triggerEl || lumiMiniOrbBtn;
    state.liveVoiceSourceEl = sourceEl;
    state.liveVoiceOpen = true;
    state.liveVoiceClosing = false;
    state.liveMicMuted = false;
    state.liveAutoMicSwitched = false;
    state.liveTurnCommitCount = 0;
    state.liveVoiceStartedAt = performance.now();

    if (btnVoiceMicMute) btnVoiceMicMute.setAttribute('aria-pressed', 'true');
    if (btnVoiceSpeakerToggle) btnVoiceSpeakerToggle.setAttribute('aria-pressed', String(state.liveSpeakerOn));
    if (voiceSessionTimer) voiceSessionTimer.textContent = '00:00';
    if (voiceUserLastLine) {
      voiceUserLastLine.textContent = '';
      voiceUserLastLine.hidden = true;
    }
    if (liveVoicePronCard) liveVoicePronCard.hidden = true;

    syncLiveVoiceLocaleUI();
    syncLiveMediaBarUI();
    const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
    setLiveVoiceTurn('listening', lvCopy.idlePrompt);

    const srcRect = sourceEl ? sourceEl.getBoundingClientRect() : { left: W * 0.5, top: H - 60, width: 38, height: 38 };
    const destRect = voiceOrbSlot.getBoundingClientRect();

    const srcCx = srcRect.left + srcRect.width * 0.5;
    const srcCy = srcRect.top + srcRect.height * 0.5;
    const destCx = destRect.left + destRect.width * 0.5;
    const destCy = destRect.top + destRect.height * 0.5;

    const deltaX = srcCx - destCx;
    const deltaY = srcCy - destCy;
    const startScale = Math.max(0.18, srcRect.width / Math.max(1, destRect.width));

    voiceOrbCarrier.classList.remove('is-gliding', 'is-returning');
    voiceOrbCarrier.style.transform = 'translate3d(' + deltaX.toFixed(1) + 'px, ' + deltaY.toFixed(1) + 'px, 0) scale(' + startScale.toFixed(4) + ')';

    if (sourceEl === lumiMiniOrbBtn && lumiMiniOrbBtn) {
      lumiMiniOrbBtn.classList.add('is-launched');
    }

    body.classList.add('is-voice-launching');
    spawnDiagonalAscentParticles(srcCx, srcCy, destCx, destCy);

    liveVoiceOverlay.classList.remove('is-settled');
    liveVoiceOverlay.classList.add('is-open');
    liveVoiceOverlay.setAttribute('aria-hidden', 'false');

    void voiceOrbCarrier.offsetWidth;
    requestAnimationFrame(function () {
      voiceOrbCarrier.classList.add('is-gliding');
      voiceOrbCarrier.style.transform = 'translate3d(0px, 0px, 0) scale(1)';
    });

    state.liveOpenSettleTimer = setTimeout(function () {
      state.liveOpenSettleTimer = null;
      body.classList.remove('is-voice-launching');
      if (state.liveVoiceOpen && !state.liveVoiceClosing) {
        liveVoiceOverlay.classList.add('is-settled');
        if (btnFloatingVoiceOrb) {
          try { btnFloatingVoiceOrb.focus({ preventScroll: true }); } catch (_e) {}
        }
      }
    }, 620);

    unlockLiveAudioPlayback();
    playLiveEarcon('open');
    refreshLiveSpeakerSelector();
    startLiveVoiceAudioPipeline();
    if (state.liveSpeakerOn && triggerEl && !window.__LUMI_SKIP_OPEN_GREETING) {
      const greetSeq = ++state.liveTurnSeq;
      const isNgocHuyenActive = isNgocHuyenVoiceActive();
      const greetText = (isNgocHuyenActive && lvCopy.openGreetingNgocHuyen)
        ? lvCopy.openGreetingNgocHuyen
        : (lvCopy.openGreeting || lvCopy.idlePrompt);
      state.liveLastBotSpokenText = greetText;
      if (voiceLiveTranscript) voiceLiveTranscript.textContent = greetText;
      const greetQueue = createLiveVoiceStreamQueue(state.lang, function () {
        if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveTurnSeq === greetSeq) {
          returnToVoiceListeningPrompt();
          ensureLiveSpeechRecognitionRunning();
        }
      });
      greetQueue.enqueue(greetText, state.lang);
      greetQueue.markStreamDone(greetText, state.lang, null);
    }
    syncSystemStatusUI();
  }

  function closeLiveVoiceMode() {
    if (!state.liveVoiceOpen || state.liveVoiceClosing || !liveVoiceOverlay || !voiceOrbCarrier) return;
    if (state.liveOpenSettleTimer) {
      clearTimeout(state.liveOpenSettleTimer);
      state.liveOpenSettleTimer = null;
    }
    state.liveVoiceClosing = true;
    playLiveEarcon('close');
    closeLiveVisionPip(true);
    stopLiveVoiceAudioPipeline();
    if (liveVoiceQuickForm) liveVoiceQuickForm.hidden = true;
    if (btnVoiceQuickTextToggle) btnVoiceQuickTextToggle.setAttribute('aria-pressed', 'false');

    liveVoiceOverlay.classList.remove('is-settled');

    const originBtn = (state.liveVoiceSourceEl && document.body.contains(state.liveVoiceSourceEl))
      ? state.liveVoiceSourceEl
      : lumiMiniOrbBtn;
    const origRect = originBtn ? originBtn.getBoundingClientRect() : null;
    const targetRect = (origRect && origRect.width > 0 && origRect.height > 0)
      ? origRect
      : (lumiMiniOrbBtn ? lumiMiniOrbBtn.getBoundingClientRect() : { left: W * 0.5, top: H - 60, width: 38, height: 38 });
    const destRect = voiceOrbSlot.getBoundingClientRect();

    const deltaX = (targetRect.left + targetRect.width * 0.5) - (destRect.left + destRect.width * 0.5);
    const deltaY = (targetRect.top + targetRect.height * 0.5) - (destRect.top + destRect.height * 0.5);
    const endScale = Math.max(0.18, targetRect.width / Math.max(1, destRect.width));

    voiceOrbCarrier.classList.remove('is-gliding');
    voiceOrbCarrier.classList.add('is-returning');
    voiceOrbCarrier.style.transform = 'translate3d(' + deltaX.toFixed(1) + 'px, ' + deltaY.toFixed(1) + 'px, 0) scale(' + endScale.toFixed(4) + ')';

    liveVoiceOverlay.classList.remove('is-open');
    liveVoiceOverlay.setAttribute('aria-hidden', 'true');

    state.liveCloseFinishTimer = setTimeout(function () {
      state.liveCloseFinishTimer = null;
      if (lumiMiniOrbBtn) lumiMiniOrbBtn.classList.remove('is-launched');
      voiceOrbCarrier.classList.remove('is-returning');
      voiceOrbCarrier.style.transform = 'translate3d(0, 0, 0) scale(1)';
      body.classList.remove('is-voice-launching');
      state.liveVoiceOpen = false;
      state.liveVoiceClosing = false;
      mountMp3BarToActiveStage();
      syncSystemStatusUI();
      const focusTarget = (originBtn && origRect && origRect.width > 0) ? originBtn : lumiMiniOrbBtn;
      if (focusTarget && typeof focusTarget.focus === 'function') {
        try { focusTarget.focus({ preventScroll: true }); } catch (_e) {}
      }
    }, 460);
  }

  /* 6. ENGINE HẠT 60FPS & CAMERA KÉP QUANG HỌC (EVEN-ODD EXCLUSION CLIP) */
  const offscreenOptics = document.createElement('canvas');
  offscreenOptics.width = 640;
  offscreenOptics.height = 400;
  const offscreenCtx = offscreenOptics.getContext('2d');

  const AMBIENT_PALETTE = [
    '249, 115, 22',
    '14, 165, 233',
    '16, 185, 129',
    '148, 163, 184'
  ];

  function resizeAllCanvases() {
    W = window.innerWidth;
    H = window.innerHeight;
    dpr = Math.min(window.devicePixelRatio || 1, 2);

    if (canvas && ctx) {
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    if (camUnit1 && simCanvas1 && simCanvas2) {
      const rect1 = camUnit1.getBoundingClientRect();
      const cw = Math.max(480, Math.round((rect1.width || 520) * 1.25));
      const ch = Math.round(cw * (10 / 16));
      if (simCanvas1.width !== cw || simCanvas1.height !== ch) {
        simCanvas1.width = cw;
        simCanvas1.height = ch;
        simCanvas2.width = cw;
        simCanvas2.height = ch;
      }
    }
  }

  function initLightStudioDust() {
    lightStudioDust = Array.from({ length: 28 }, function (_, i) {
      return {
        x: Math.random() * W,
        y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.18,
        vy: (Math.random() - 0.5) * 0.18,
        r: 0.9 + Math.random() * 1.1,
        alpha: 0.14 + Math.random() * 0.15,
        rgb: AMBIENT_PALETTE[i % AMBIENT_PALETTE.length]
      };
    });
  }

  function measureCamStage() {
    const sr = camStage.getBoundingClientRect();
    const u1 = camUnit1.getBoundingClientRect();
    const u2 = camUnit2.getBoundingClientRect();
    return {
      left: sr.left,
      right: sr.right,
      top: sr.top,
      bottom: sr.bottom,
      width: Math.max(1, sr.width),
      height: Math.max(1, sr.height),
      centerX: sr.left + sr.width * 0.5,
      centerY: sr.top + sr.height * 0.5,
      units: [u1, u2]
    };
  }

  function initCamSeamParticles(isClosing) {
    const geo = measureCamStage();
    const total = 72;
    const half = total / 2;
    seamParticles = [];

    for (let i = 0; i < total; i++) {
      const side = i < half ? -1 : 1;
      const idx = i % half;
      const normY = idx / (half - 1);
      const targetY = geo.top + 6 + normY * Math.max(30, geo.height - 12);
      seamParticles.push({
        side: side,
        x: isClosing ? (side === -1 ? geo.left : geo.right) : geo.centerX,
        y: isClosing ? targetY : geo.centerY,
        targetY: targetY,
        r: 1.15 + Math.random() * 1.35,
        lag: Math.random() * 0.045,
        rgb: side === -1 ? '249, 115, 22' : '52, 211, 153',
        trail: []
      });
    }
  }

  function initCrtCloseEmbers(geo) {
    const crtPalette = ['255, 255, 255', '223, 162, 218', '160, 153, 216', '56, 189, 248'];
    crtCloseEmbers = Array.from({ length: 28 }, function (_, idx) {
      const angle = (idx / 28) * Math.PI * 2 + (Math.random() - 0.5) * 0.25;
      const dist = 26 + Math.random() * 88;
      return {
        ox: geo.centerX + (Math.random() - 0.5) * 14,
        oy: geo.centerY + (Math.random() - 0.5) * 6,
        dx: Math.cos(angle) * dist * (1.25 + Math.random() * 0.4),
        dy: Math.sin(angle) * dist * 0.55,
        r: 1.0 + Math.random() * 1.6,
        rgb: crtPalette[idx % crtPalette.length]
      };
    });
  }

  function initCamPerimeterDust() {
    const geo = measureCamStage();
    camPerimeterDust = Array.from({ length: 42 }, function (_, idx) {
      const angle = Math.random() * Math.PI * 2;
      const speed = 0.15 + Math.random() * 0.16;
      return {
        x: idx % 2 === 0 ? Math.random() * W : (idx % 4 === 1 ? geo.left - 32 : geo.right + 32),
        y: Math.random() * H,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        r: 0.85 + Math.random() * 1.0,
        alpha: 0.13 + Math.random() * 0.14,
        rgb: AMBIENT_PALETTE[idx % AMBIENT_PALETTE.length]
      };
    });
  }

  function renderSimulatedOptics(now) {
    if (state.hasWebcam || state.camPhase === 'closed' || !simCtx1 || !simCtx2) return;
    const sw = offscreenOptics.width;
    const sh = offscreenOptics.height;
    const sec = now * 0.001;

    const g = offscreenCtx.createRadialGradient(sw * 0.5, sh * 0.48, 20, sw * 0.5, sh * 0.5, sw * 0.7);
    g.addColorStop(0, '#161c28');
    g.addColorStop(0.58, '#0f141d');
    g.addColorStop(1, '#090b10');
    offscreenCtx.fillStyle = g;
    offscreenCtx.fillRect(0, 0, sw, sh);

    const cx = sw * 0.5;
    const cy = sh * 0.5;
    const breathe = Math.sin(sec * 1.3) * 3.5;

    offscreenCtx.strokeStyle = 'rgba(255, 255, 255, 0.10)';
    offscreenCtx.lineWidth = 1;
    offscreenCtx.beginPath();
    offscreenCtx.arc(cx, cy, 94 + breathe, 0, Math.PI * 2);
    offscreenCtx.stroke();

    offscreenCtx.strokeStyle = 'rgba(56, 189, 248, 0.22)';
    offscreenCtx.lineWidth = 1.2;
    offscreenCtx.beginPath();
    offscreenCtx.arc(cx, cy, 52 - breathe * 0.5, 0, Math.PI * 2);
    offscreenCtx.stroke();

    offscreenCtx.beginPath();
    const wStart = sw * 0.22;
    const wEnd = sw * 0.78;
    for (let x = wStart; x <= wEnd; x += 4) {
      const norm = (x - wStart) / (wEnd - wStart);
      const env = Math.sin(norm * Math.PI);
      const y = sh * 0.8 + Math.sin(x * 0.04 + sec * 2.6) * 8 * env;
      if (x === wStart) offscreenCtx.moveTo(x, y);
      else offscreenCtx.lineTo(x, y);
    }
    offscreenCtx.strokeStyle = 'rgba(226, 232, 240, 0.28)';
    offscreenCtx.lineWidth = 1.25;
    offscreenCtx.stroke();

    simCtx1.drawImage(offscreenOptics, 0, 0, simCanvas1.width, simCanvas1.height);
    simCtx2.drawImage(offscreenOptics, 0, 0, simCanvas2.width, simCanvas2.height);
  }

  function traceRoundRect(context, x, y, w, h, rad) {
    const r = Math.min(rad, w * 0.5, h * 0.5);
    context.moveTo(x + r, y);
    context.arcTo(x + w, y, x + w, y + h, r);
    context.arcTo(x + w, y + h, x, y + h, r);
    context.arcTo(x, y + h, x, y, r);
    context.arcTo(x, y, x + w, y, r);
    context.closePath();
  }

  function formatTimecode(ms) {
    const s = Math.max(0, Math.floor(ms / 1000));
    const hh = String(Math.floor(s / 3600)).padStart(2, '0');
    const mm = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
    const ss = String(s % 60).padStart(2, '0');
    return hh + ':' + mm + ':' + ss;
  }

  function renderFrameLoop(now) {
    fpsCount++;
    if (now - fpsStamp >= 1000) {
      const fps = Math.min(60, Math.max(30, fpsCount));
      if (specPrimary) specPrimary.textContent = resLabel + ' · ' + fps + 'fps';
      if (state.camPhase !== 'closed' && state.camOpenedAt > 0) {
        const tc = formatTimecode(now - state.camOpenedAt);
        if (timecodeCam1) timecodeCam1.textContent = tc;
        if (timecodeCam2) timecodeCam2.textContent = tc;
      }
      if (state.liveVoiceOpen && state.liveVoiceStartedAt > 0 && voiceSessionTimer) {
        voiceSessionTimer.textContent = formatVoiceShortTime(now - state.liveVoiceStartedAt);
      }
      fpsCount = 0;
      fpsStamp = now;
    }

    // Cập nhật sóng âm 12 vạch đa sắc trên thanh MP3 & mô phỏng quang học Cam Live
    tickChatMp3Visualizer(now);
    renderLivePipSimulatedOptics(now);

    // Cập nhật sóng âm 24 vạch thật khi thu âm đọc chính tả inline
    if (state.isVoiceActive && state.dictationAnalyser && state.dictationFreqData && waveBars.length) {
      state.dictationAnalyser.getByteFrequencyData(state.dictationFreqData);
      for (let i = 0; i < waveBars.length; i++) {
        const bin = Math.min(state.dictationFreqData.length - 1, Math.floor((i / waveBars.length) * state.dictationFreqData.length));
        const val = state.dictationFreqData[bin] / 255;
        waveBars[i].style.animation = 'none';
        waveBars[i].style.height = Math.round(5 + val * 16) + 'px';
        waveBars[i].style.opacity = (0.45 + val * 0.55).toFixed(2);
      }
    }

    // Cập nhật rung âm học 60fps thật (rung X/Y + phồng lỏng + 12 vạch sóng) cho Quả cầu AI Thoại nổi
    if (state.liveVoiceOpen && !state.liveVoiceClosing && liveVoiceOverlay) {
      let targetLevel = 0;
      let bassRatio = 0;
      let trebleRatio = 0;
      let isHearingNow = false;

      if (state.liveVoiceTurn === 'speaking') {
        const audioActive = Boolean(
          state.liveWebAudioSpeaking ||
          state.liveDuplexSpeaking ||
          (state.voiceAudioEl && !state.voiceAudioEl.paused && !state.voiceAudioEl.ended) ||
          ('speechSynthesis' in window && window.speechSynthesis && window.speechSynthesis.speaking)
        );
        if (audioActive) {
          const syllabicEnv = Math.max(0.18, Math.sin(now * 0.0115) * 0.42 + Math.sin(now * 0.027) * 0.28 + 0.46);
          targetLevel = Math.min(1, 0.24 + syllabicEnv * 0.62);
          bassRatio = Math.min(1, 0.34 + Math.abs(Math.sin(now * 0.014)) * 0.48);
          trebleRatio = Math.min(1, 0.28 + Math.abs(Math.cos(now * 0.031)) * 0.50);
        } else {
          targetLevel = 0.22 + Math.abs(Math.sin(now * 0.009)) * 0.20;
          bassRatio = 0.28 + Math.abs(Math.sin(now * 0.012)) * 0.24;
          trebleRatio = 0.24 + Math.abs(Math.cos(now * 0.022)) * 0.24;
        }
        isHearingNow = true;
      } else if (state.liveVoiceTurn === 'listening' && !state.liveMicMuted) {
        if (state.voiceAnalyser) {
          // Chỉ rung quả cầu khi bộ phân loại xác nhận đúng cấu trúc dây thanh & formant giọng người (tiếng quạt/ồn nền to vẫn giữ quả cầu tĩnh lặng, nói thầm nhỏ vẫn rung nhạy!)
          const voiceVisual = Number(state.liveHumanVoiceVisual) || 0;
          const isVoiceActiveNow = Boolean(state.liveVadRecording) || Boolean(state.liveManualCapture) || (voiceVisual >= 0.22);
          if (isVoiceActiveNow) {
            targetLevel = Math.max(0.26, Math.min(1, voiceVisual));
            bassRatio = Math.min(1, 0.25 + targetLevel * 0.55 + Math.abs(Math.sin(now * 0.017)) * 0.15);
            trebleRatio = Math.min(1, 0.22 + targetLevel * 0.58 + Math.abs(Math.cos(now * 0.029)) * 0.15);
            isHearingNow = true;
          } else {
            targetLevel = 0.035 + (Math.sin(now * 0.0035) + 1) * 0.02;
            bassRatio = 0.06;
            trebleRatio = 0.05;
            isHearingNow = false;
          }
        } else {
          targetLevel = 0.05 + (Math.sin(now * 0.004) + 1) * 0.04;
        }
      } else if (state.liveVoiceTurn === 'thinking') {
        targetLevel = 0.22 + (Math.sin(now * 0.012) + 1) * 0.14;
      }

      const smoothFactor = targetLevel > state.liveOrbSmoothLevel ? 0.48 : 0.2;
      state.liveOrbSmoothLevel = state.liveOrbSmoothLevel + (targetLevel - state.liveOrbSmoothLevel) * smoothFactor;
      const lvl = state.liveOrbSmoothLevel;

      const vibAmp = lvl > 0.09 ? (lvl * 5.6) : 0;
      const vibX = vibAmp ? (Math.sin(now * 0.055) * vibAmp + Math.cos(now * 0.092) * vibAmp * 0.45) : 0;
      const vibY = vibAmp ? (Math.cos(now * 0.063) * vibAmp + Math.sin(now * 0.108) * vibAmp * 0.4) : 0;
      const morphDiff = (bassRatio - trebleRatio) * 0.075 * lvl;
      const scaleX = 1 + lvl * 0.24 + morphDiff;
      const scaleY = 1 + lvl * 0.24 - morphDiff;

      liveVoiceOverlay.setAttribute('data-hearing', isHearingNow ? 'true' : 'false');
      liveVoiceOverlay.style.setProperty('--voice-level', lvl.toFixed(3));
      liveVoiceOverlay.style.setProperty('--voice-vib-x', vibX.toFixed(2) + 'px');
      liveVoiceOverlay.style.setProperty('--voice-vib-y', vibY.toFixed(2) + 'px');
      liveVoiceOverlay.style.setProperty('--voice-scale-x', scaleX.toFixed(4));
      liveVoiceOverlay.style.setProperty('--voice-scale-y', scaleY.toFixed(4));

      if (liveVoiceEqBars && liveVoiceEqBars.length) {
        for (let b = 0; b < liveVoiceEqBars.length; b++) {
          let bv = 0;
          if (state.liveVoiceTurn === 'speaking') {
            if (state.ttsFreqData && state.voiceAudioEl && !state.voiceAudioEl.paused) {
              const binIdx = Math.min(state.ttsFreqData.length - 1, 2 + b * 3);
              const rawBin = (state.ttsFreqData[binIdx] || 0) / 255;
              bv = Math.min(1, Math.pow(Math.max(rawBin * 1.85, lvl * 0.72), 0.72));
            } else {
              bv = Math.min(1, 0.22 + Math.abs(Math.sin(now * 0.013 + b * 0.65)) * 0.68);
            }
          } else if (state.liveVoiceTurn === 'listening' && !state.liveMicMuted && state.voiceFreqData) {
            const binIdx = Math.min(state.voiceFreqData.length - 1, 2 + b * 3);
            const rawBin = (state.voiceFreqData[binIdx] || 0) / 255;
            bv = Math.min(1, Math.pow(Math.max(rawBin * 1.9, lvl * 0.75), 0.7));
          } else if (state.liveVoiceTurn === 'thinking') {
            bv = 0.2 + (Math.sin(now * 0.01 + b * 0.55) + 1) * 0.18;
          }
          liveVoiceEqBars[b].style.height = Math.round(5 + bv * 22) + 'px';
          liveVoiceEqBars[b].style.opacity = (0.35 + bv * 0.65).toFixed(2);
        }
      }
    }

    if (!ctx) {
      requestAnimationFrame(renderFrameLoop);
      return;
    }

    ctx.clearRect(0, 0, W, H);

    // Dải hạt dẫn hướng bay chéo lên nổi
    if (state.diagonalFlightParticles.length > 0) {
      const flightElapsed = (now - state.diagonalFlightStart) / 640;
      if (flightElapsed >= 1.15) {
        state.diagonalFlightParticles = [];
      } else {
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        for (let i = 0; i < state.diagonalFlightParticles.length; i++) {
          const fp = state.diagonalFlightParticles[i];
          const localT = (flightElapsed - fp.delay * 0.45) / (1 - fp.delay * 0.45);
          if (localT <= 0 || localT >= 1) continue;
          const ez = easeSplit(localT);
          const arcLift = Math.sin(ez * Math.PI) * -28;
          const px = fp.sx + (fp.dx - fp.sx) * ez + fp.jitterX * (1 - ez * 0.7);
          const py = fp.sy + (fp.dy - fp.sy) * ez + arcLift + fp.jitterY * (1 - ez * 0.7);
          const alpha = Math.sin(localT * Math.PI) * 0.68;
          ctx.fillStyle = 'rgba(' + fp.rgb + ', ' + alpha.toFixed(3) + ')';
          ctx.beginPath();
          ctx.arc(px, py, fp.r, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }
    }

    if (state.camPhase === 'closed') {
      if (!state.liveVoiceOpen || state.liveVoiceClosing) {
        for (let i = 0; i < lightStudioDust.length; i++) {
          const p = lightStudioDust[i];
          p.x = (p.x + p.vx + W) % W;
          p.y = (p.y + p.vy + H) % H;
          ctx.fillStyle = 'rgba(' + p.rgb + ', ' + p.alpha + ')';
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      requestAnimationFrame(renderFrameLoop);
      return;
    }

    renderSimulatedOptics(now);
    const elapsed = now - state.camPhaseStart;
    const geo = measureCamStage();

    if (state.camPhase === 'seam-ignite') {
      const t = Math.min(1, elapsed / 320);
      const ease = 1 - Math.pow(1 - t, 3);
      const halfH = (geo.height * 0.5 + 8) * ease;

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const grad = ctx.createLinearGradient(geo.centerX, geo.centerY - halfH, geo.centerX, geo.centerY + halfH);
      grad.addColorStop(0, 'rgba(56, 189, 248, 0)');
      grad.addColorStop(0.5, 'rgba(255, 255, 255, 0.92)');
      grad.addColorStop(1, 'rgba(249, 115, 22, 0)');
      ctx.strokeStyle = grad;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(geo.centerX, geo.centerY - halfH);
      ctx.lineTo(geo.centerX, geo.centerY + halfH);
      ctx.stroke();

      for (let i = 0; i < seamParticles.length; i++) {
        const p = seamParticles[i];
        p.x = geo.centerX + (Math.random() - 0.5) * 2.2;
        p.y = geo.centerY + (p.targetY - geo.centerY) * ease;
        ctx.fillStyle = 'rgba(' + p.rgb + ', 0.88)';
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      if (t >= 1) {
        camStage.style.opacity = '1';
        camStage.style.clipPath = 'inset(0 50% 0 50% round 20px)';
        state.camPhase = 'curtain-split';
        state.camPhaseStart = now;
      }
    } else if (state.camPhase === 'curtain-split') {
      const rawT = Math.min(1, elapsed / 620);
      const bz = easeSplit(rawT);
      const insetPct = ((1 - bz) * 50).toFixed(3);
      camStage.style.clipPath = 'inset(0 ' + insetPct + '% 0 ' + insetPct + '% round 20px)';

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const fade = 1 - Math.pow(rawT, 3.2) * 0.75;
      const halfW = geo.width * 0.5;

      for (let i = 0; i < seamParticles.length; i++) {
        const p = seamParticles[i];
        const localT = Math.max(0, Math.min(1, (rawT - p.lag) / (1 - p.lag)));
        const pbz = easeSplit(localT);
        p.trail.push({ x: p.x, y: p.y });
        if (p.trail.length > 8) p.trail.shift();

        p.x = geo.centerX + p.side * halfW * pbz;
        p.y = p.targetY;

        if (p.trail.length >= 2) {
          const tail = p.trail[0];
          const tg = ctx.createLinearGradient(tail.x, tail.y, p.x, p.y);
          tg.addColorStop(0, 'rgba(' + p.rgb + ', 0)');
          tg.addColorStop(1, 'rgba(' + p.rgb + ', ' + (0.75 * fade).toFixed(3) + ')');
          ctx.strokeStyle = tg;
          ctx.lineWidth = p.r;
          ctx.beginPath();
          ctx.moveTo(tail.x, tail.y);
          ctx.lineTo(p.x, p.y);
          ctx.stroke();
        }

        ctx.fillStyle = 'rgba(' + p.rgb + ', ' + (0.9 * fade).toFixed(3) + ')';
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();

      if (rawT >= 1) {
        camStage.style.clipPath = 'none';
        camWorkspace.classList.add('is-locked');
        initCamPerimeterDust();
        state.camPhase = 'ambient-perimeter';
        state.camPhaseStart = now;
      }
    } else if (state.camPhase === 'ambient-perimeter') {
      const margin = 8;
      ctx.save();
      ctx.beginPath();
      ctx.rect(0, 0, W, H);
      for (let u = 0; u < geo.units.length; u++) {
        const r = geo.units[u];
        if (r.width > 0 && r.height > 0) {
          traceRoundRect(ctx, r.left - margin, r.top - margin, r.width + margin * 2, r.height + margin * 2, 26);
        }
      }
      ctx.clip('evenodd');
      ctx.globalCompositeOperation = 'lighter';

      for (let i = 0; i < camPerimeterDust.length; i++) {
        const p = camPerimeterDust[i];
        p.x = (p.x + p.vx + W) % W;
        p.y = (p.y + p.vy + H) % H;
        ctx.fillStyle = 'rgba(' + p.rgb + ', ' + p.alpha + ')';
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    } else if (state.camPhase === 'curtain-close') {
      const totalMs = 900;
      const p1End = 360;
      const p2End = 680;
      const cx = geo.centerX;
      const cy = geo.centerY;
      const halfWMax = Math.max(120, geo.width * 0.5);
      const halfHMax = Math.max(60, geo.height * 0.5);

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';

      if (elapsed < p1End) {
        // Pha 1 (0–360ms): Nén dọc 2 khung Camera về trục laser ngang ở tâm
        const p1 = Math.min(1, elapsed / p1End);
        const ez = 1 - Math.pow(1 - p1, 3);
        const vInset = (ez * 49.4).toFixed(3);
        camStage.style.clipPath = 'inset(' + vInset + '% 0% ' + vInset + '% 0% round 18px)';
        camStage.style.filter = 'brightness(' + (1 + ez * 1.15).toFixed(2) + ')';
        camStage.style.transform = 'scaleX(' + (1 + ez * 0.025).toFixed(4) + ')';

        const curHalfH = halfHMax * (1 - ez);
        const railAlpha = (0.25 + ez * 0.72).toFixed(3);
        [cy - curHalfH, cy + curHalfH].forEach(function (ry) {
          const rg = ctx.createLinearGradient(cx - halfWMax, ry, cx + halfWMax, ry);
          rg.addColorStop(0, 'rgba(160, 153, 216, 0)');
          rg.addColorStop(0.18, 'rgba(223, 162, 218, ' + railAlpha + ')');
          rg.addColorStop(0.5, 'rgba(255, 255, 255, ' + railAlpha + ')');
          rg.addColorStop(0.82, 'rgba(160, 153, 216, ' + railAlpha + ')');
          rg.addColorStop(1, 'rgba(160, 153, 216, 0)');
          ctx.strokeStyle = rg;
          ctx.lineWidth = 1.4 + ez * 1.4;
          ctx.beginPath();
          ctx.moveTo(cx - halfWMax, ry);
          ctx.lineTo(cx + halfWMax, ry);
          ctx.stroke();
        });
      } else if (elapsed < p2End) {
        // Pha 2 (360–680ms): Giữ tia laser ngang sáng trắng-tím rồi rút gọn nhanh về điểm tâm
        if (state.mediaStream) stopDualWebcam();
        camStage.style.opacity = '0';
        camStage.style.filter = '';
        camStage.style.transform = '';

        const p2 = Math.min(1, (elapsed - p1End) / (p2End - p1End));
        const holdSplit = 0.30;
        let halfW = halfWMax;
        let starBoost = 0.45;
        if (p2 >= holdSplit) {
          const st = (p2 - holdSplit) / (1 - holdSplit);
          const se = st < 0.5 ? 4 * st * st * st : 1 - Math.pow(-2 * st + 2, 3) / 2;
          halfW = Math.max(2, halfWMax * (1 - se));
          starBoost = 0.45 + se * 0.75;
        }

        // Quầng mờ tím-hồng quanh tia laser ngang
        const bloom = ctx.createLinearGradient(cx - halfW, cy, cx + halfW, cy);
        bloom.addColorStop(0, 'rgba(207, 48, 170, 0)');
        bloom.addColorStop(0.25, 'rgba(207, 48, 170, 0.32)');
        bloom.addColorStop(0.5, 'rgba(223, 162, 218, 0.52)');
        bloom.addColorStop(0.75, 'rgba(160, 153, 216, 0.32)');
        bloom.addColorStop(1, 'rgba(160, 153, 216, 0)');
        ctx.strokeStyle = bloom;
        ctx.lineWidth = 15;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(cx - halfW, cy);
        ctx.lineTo(cx + halfW, cy);
        ctx.stroke();

        // Lõi tia trắng sắc nét
        const core = ctx.createLinearGradient(cx - halfW, cy, cx + halfW, cy);
        core.addColorStop(0, 'rgba(255, 255, 255, 0)');
        core.addColorStop(0.14, 'rgba(248, 231, 248, 0.85)');
        core.addColorStop(0.5, 'rgba(255, 255, 255, 1)');
        core.addColorStop(0.86, 'rgba(248, 231, 248, 0.85)');
        core.addColorStop(1, 'rgba(255, 255, 255, 0)');
        ctx.strokeStyle = core;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(cx - halfW, cy);
        ctx.lineTo(cx + halfW, cy);
        ctx.stroke();

        // Hạt sáng tâm tụ năng lượng
        const haloR = 14 + starBoost * 20;
        const sg = ctx.createRadialGradient(cx, cy, 0, cx, cy, haloR);
        sg.addColorStop(0, 'rgba(255, 255, 255, 0.98)');
        sg.addColorStop(0.32, 'rgba(223, 162, 218, 0.62)');
        sg.addColorStop(1, 'rgba(64, 47, 181, 0)');
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.arc(cx, cy, haloR, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Pha 3 (680–900ms): Chấm sáng trung tâm lóe nhẹ 4 cánh & tan thành hạt tàn
        const p3 = Math.min(1, (elapsed - p2End) / (totalMs - p2End));
        const fadeOut = 1 - p3;
        camWorkspace.style.opacity = String(fadeOut.toFixed(3));

        const starR = Math.max(0.5, 26 * fadeOut * fadeOut);
        const sg = ctx.createRadialGradient(cx, cy, 0, cx, cy, starR);
        sg.addColorStop(0, 'rgba(255, 255, 255, ' + (0.95 * fadeOut).toFixed(3) + ')');
        sg.addColorStop(0.38, 'rgba(223, 162, 218, ' + (0.55 * fadeOut).toFixed(3) + ')');
        sg.addColorStop(1, 'rgba(160, 153, 216, 0)');
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.arc(cx, cy, starR, 0, Math.PI * 2);
        ctx.fill();

        // Tia chữ thập quang học 4 cánh thu gọn
        const crossW = 46 * fadeOut;
        const crossH = 20 * fadeOut;
        ctx.strokeStyle = 'rgba(255, 255, 255, ' + (0.85 * fadeOut).toFixed(3) + ')';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(cx - crossW, cy);
        ctx.lineTo(cx + crossW, cy);
        ctx.moveTo(cx, cy - crossH);
        ctx.lineTo(cx, cy + crossH);
        ctx.stroke();

        // Hạt tàn quang học tỏa mềm rồi tắt hẳn
        const driftEase = 1 - Math.pow(1 - p3, 2.2);
        for (let i = 0; i < crtCloseEmbers.length; i++) {
          const em = crtCloseEmbers[i];
          const ex = em.ox + em.dx * driftEase;
          const ey = em.oy + em.dy * driftEase;
          ctx.fillStyle = 'rgba(' + em.rgb + ', ' + (0.85 * fadeOut).toFixed(3) + ')';
          ctx.beginPath();
          ctx.arc(ex, ey, em.r * (0.45 + 0.55 * fadeOut), 0, Math.PI * 2);
          ctx.fill();
        }
      }

      ctx.restore();

      if (elapsed >= totalMs) {
        stopDualWebcam();
        camStage.style.opacity = '0';
        camStage.style.filter = '';
        camStage.style.transform = '';
        camStage.style.clipPath = 'inset(0 50% 0 50% round 20px)';
        camWorkspace.style.opacity = '';
        camWorkspace.classList.remove('is-open', 'is-locked');
        camWorkspace.setAttribute('aria-hidden', 'true');
        body.classList.remove('is-cam-open');
        crtCloseEmbers = [];
        state.camPhase = 'closed';
      }
    }

    requestAnimationFrame(renderFrameLoop);
  }

  /* 7. ĐIỀU KHIỂN WEBRTC CAMERA & CHỤP HỎI LUMI VISION */
  async function requestDualWebcam() {
    state.hasWebcam = false;
    if (simCanvas1) simCanvas1.classList.remove('is-hidden');
    if (simCanvas2) simCanvas2.classList.remove('is-hidden');
    if (simNotice1) simNotice1.classList.add('is-visible');

    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' },
        audio: false
      });
      if (state.camPhase === 'closed' || state.camPhase === 'curtain-close') {
        stream.getTracks().forEach(function (t) { t.stop(); });
        return;
      }
      state.mediaStream = stream;
      if (video1) video1.srcObject = stream;
      if (video2) video2.srcObject = stream;
      await Promise.allSettled([
        video1 ? video1.play() : Promise.resolve(),
        video2 ? video2.play() : Promise.resolve()
      ]);

      const vTrack = stream.getVideoTracks()[0];
      const settings = vTrack && typeof vTrack.getSettings === 'function' ? vTrack.getSettings() : {};
      const h = settings.height || (video1 && video1.videoHeight) || 720;
      resLabel = h >= 1080 ? 'FHD 1080p' : 'HD 720p';
      state.hasWebcam = true;
      if (simCanvas1) simCanvas1.classList.add('is-hidden');
      if (simCanvas2) simCanvas2.classList.add('is-hidden');
      if (simNotice1) simNotice1.classList.remove('is-visible');
    } catch (_e) {
      state.hasWebcam = false;
    }
  }

  function stopDualWebcam() {
    if (state.mediaStream) {
      state.mediaStream.getTracks().forEach(function (t) { t.stop(); });
      state.mediaStream = null;
    }
    if (video1) video1.srcObject = null;
    if (video2) video2.srcObject = null;
    state.hasWebcam = false;
  }

  function openDualCameraOverlay() {
    if (!camWorkspace || !camStage || state.camPhase !== 'closed') return;
    resizeAllCanvases();
    body.classList.add('is-cam-open');
    camWorkspace.style.opacity = '';
    camWorkspace.classList.add('is-open');
    camWorkspace.setAttribute('aria-hidden', 'false');
    camStage.style.opacity = '0';
    camStage.style.filter = '';
    camStage.style.transform = '';
    camStage.style.clipPath = 'inset(0 50% 0 50% round 20px)';

    requestDualWebcam();
    requestAnimationFrame(function () {
      initCamSeamParticles(false);
      state.camOpenedAt = performance.now();
      state.camPhase = 'seam-ignite';
      state.camPhaseStart = state.camOpenedAt;
    });
  }

  function closeDualCameraOverlay() {
    if (state.camPhase === 'closed' || state.camPhase === 'curtain-close') return;
    camWorkspace.classList.remove('is-locked');
    initCrtCloseEmbers(measureCamStage());
    state.camPhase = 'curtain-close';
    state.camPhaseStart = performance.now();
  }

  function captureCompositeDataUrl(mimeType, quality) {
    if (flash1 && flash2) {
      flash1.classList.add('is-firing');
      flash2.classList.add('is-firing');
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          flash1.classList.remove('is-firing');
          flash2.classList.remove('is-firing');
        });
      });
    }

    const exp = document.createElement('canvas');
    exp.width = 1280;
    exp.height = 400;
    const ectx = exp.getContext('2d');
    ectx.fillStyle = '#080c14';
    ectx.fillRect(0, 0, 1280, 400);

    const src1 = state.hasWebcam && video1 && video1.readyState >= 2 ? video1 : simCanvas1;
    const src2 = state.hasWebcam && video2 && video2.readyState >= 2 ? video2 : simCanvas2;

    if (src1) ectx.drawImage(src1, 0, 0, 632, 400);
    if (src2) {
      ectx.save();
      ectx.translate(1280, 0);
      ectx.scale(-1, 1);
      ectx.drawImage(src2, 0, 0, 632, 400);
      ectx.restore();
    }

    return exp.toDataURL(mimeType || 'image/png', quality || 0.88);
  }

  /* 8. API THẬT CHO E-STOP, TELEMETRY, ROBOT D-PAD, FEEDBACK & HANDOFF */
  function setRobotDrawerOpen(open) {
    if (!robotDrawerBackdrop) return;
    robotDrawerBackdrop.classList.toggle('is-open', Boolean(open));
    robotDrawerBackdrop.setAttribute('aria-hidden', String(!open));
  }

  function forceEmergencyCloseLiveVoice() {
    if (!state.liveVoiceOpen && !state.liveVoiceClosing) return;
    if (state.liveOpenSettleTimer) {
      clearTimeout(state.liveOpenSettleTimer);
      state.liveOpenSettleTimer = null;
    }
    if (state.liveCloseFinishTimer) {
      clearTimeout(state.liveCloseFinishTimer);
      state.liveCloseFinishTimer = null;
    }
    closeLiveVisionPip();
    stopLiveVoiceAudioPipeline();
    if (liveVoiceQuickForm) liveVoiceQuickForm.hidden = true;
    if (btnVoiceQuickTextToggle) btnVoiceQuickTextToggle.setAttribute('aria-pressed', 'false');
    if (lumiMiniOrbBtn) lumiMiniOrbBtn.classList.remove('is-launched');
    if (voiceOrbCarrier) {
      voiceOrbCarrier.classList.remove('is-gliding', 'is-returning');
      voiceOrbCarrier.style.transform = 'translate3d(0, 0, 0) scale(1)';
    }
    if (liveVoiceOverlay) {
      liveVoiceOverlay.classList.remove('is-open', 'is-settled');
      liveVoiceOverlay.setAttribute('aria-hidden', 'true');
    }
    body.classList.remove('is-voice-launching');
    state.liveVoiceOpen = false;
    state.liveVoiceClosing = false;
  }

  function applyRemoteEstopState(locked, announceMsg) {
    const nextLocked = Boolean(locked);
    state.isEstop = nextLocked;
    if (estopBtn) {
      estopBtn.setAttribute('aria-pressed', String(state.isEstop));
      estopBtn.textContent = state.isEstop ? 'Mở khóa an toàn E-Stop' : 'Dừng khẩn cấp E-Stop';
    }
    if (state.isEstop) {
      abortActiveChatRequest();
      stopStudioMediaPlayback();
      if (state.isVoiceActive) stopInlineDictation();
      if (state.liveVoiceOpen || state.liveVoiceClosing) forceEmergencyCloseLiveVoice();
    }
    syncSystemStatusUI();
    syncSendButtonState();
    if (announceMsg) showToast(announceMsg);
  }

  async function toggleEstopBackend() {
    const locking = !state.isEstop;
    const endpoint = locking ? '/api/robot/estop' : '/api/robot/estop/unlock';
    const payload = locking
      ? { reason: 'studio_estop_button', lang: state.lang, source: 'lumi_studio' }
      : { reason: 'studio_unlock_button', lang: state.lang, confirm_hardware_clear: true };

    try {
      const resp = await fetch(endpoint, {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify(payload)
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok && !locking) {
        showToast((json.error && json.error.message) || 'Không thể mở khóa E-Stop từ máy chủ.');
        return;
      }
      const nextLocked = typeof json.estop_locked === 'boolean' ? json.estop_locked : locking;
      applyRemoteEstopState(nextLocked, json.message || (nextLocked ? 'Đã kích hoạt khóa Dừng khẩn cấp Robot.' : 'Đã mở khóa hệ thống Lumi.'));
    } catch (err) {
      recordClientDiag('toggleEstopBackend', err);
      showToast('Không thể gửi lệnh Dừng khẩn cấp tới máy chủ.');
    }
  }

  async function sendRobotMoveCommand(action) {
    if (state.isEstop) {
      showToast('Robot đang khóa Dừng khẩn cấp. Hãy mở khóa trước khi điều hướng.');
      return;
    }
    const dirLabels = {
      forward: 'Tiến về phía trước',
      backward: 'Lùi về phía sau',
      left: 'Quay vi sai sang trái',
      right: 'Quay vi sai sang phải',
      stop: 'Dừng cơ cấu truyền động'
    };
    try {
      const resp = await fetch('/api/robot/move', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ action: action, duration_s: 1.5 })
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        showToast((json.error && json.error.message) || 'Máy chủ từ chối lệnh di chuyển.');
        return;
      }
      showToast('Đã gửi lệnh Robot: ' + (dirLabels[action] || action));
    } catch (_e) {
      showToast('Không thể kết nối máy chủ điều khiển Robot.');
    }
  }

  async function submitFeedbackRating(score, successMsg) {
    try {
      const resp = await fetch('/api/feedback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: state.serverSessionId,
          rating: score,
          lang: state.lang,
          mode: state.chatMode,
          source: 'lumi_studio',
          idempotency_key: 'fb_' + state.serverSessionId + '_' + score + '_' + Date.now()
        })
      });
      if (resp.ok) showToast(successMsg);
      else showToast('Không thể lưu phản hồi phiên lúc này.');
    } catch (_e) {
      showToast('Lỗi kết nối khi gửi phản hồi.');
    }
  }

  async function requestStaffHandoff() {
    try {
      const resp = await fetch('/api/handoff', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          reason: 'Yêu cầu nhân viên hỗ trợ từ Lumi Studio',
          lang: state.lang,
          location: 'Sảnh HPC',
          idempotency_key: 'ho_' + state.serverSessionId + '_' + Date.now()
        })
      });
      const json = await resp.json().catch(function () { return {}; });
      const code = (json.ticket && json.ticket.ticket_code) || json.ticket_code || 'HO-LUMI';
      showToast('Đã tạo phiếu hỗ trợ nhân viên: ' + code);
    } catch (_e) {
      showToast('Không thể gửi yêu cầu gọi nhân viên.');
    }
  }

  async function initRealtimeTelemetry() {
    if (window.LumiSSEModule && typeof window.LumiSSEModule.LumiRealtimeClient === 'function') {
      state.realtimeClient = new window.LumiSSEModule.LumiRealtimeClient({
        url: '/api/events/stream',
        onSystem: function (sample) {
          if (!sample || typeof sample !== 'object') return;
          const cpuVal = sample.cpu_pct !== undefined ? sample.cpu_pct : (sample.cpu !== undefined ? sample.cpu : sample.cpu_percent);
          const ramVal = sample.ram_percent !== undefined ? sample.ram_percent : sample.ram_pct;
          if (telCpuVal && typeof cpuVal === 'number') telCpuVal.textContent = Math.round(cpuVal) + '%';
          if (telRamVal && typeof ramVal === 'number') telRamVal.textContent = Math.round(ramVal) + '%';
          if (typeof sample.estop_locked === 'boolean' || typeof sample.estop_triggered === 'boolean') {
            const remoteLocked = Boolean(sample.estop_locked || sample.estop_triggered);
            if (remoteLocked !== state.isEstop) {
              applyRemoteEstopState(remoteLocked, remoteLocked ? 'Tín hiệu Dừng khẩn cấp E-Stop từ hệ thống!' : 'Đã mở khóa E-Stop từ hệ thống.');
            }
          }
        },
        onReminderDue: function (rem) {
          if (!rem || typeof rem !== 'object') return;
          const msg = rem.message || rem.title || 'Đến giờ nhắc hẹn Lumi!';
          showToast('Nhắc hẹn: ' + msg);
          if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveSpeakerOn && state.liveVoiceTurn === 'listening') {
            const q = createLiveVoiceStreamQueue(state.lang, function () {
              returnToVoiceListeningPrompt();
              ensureLiveSpeechRecognitionRunning();
            });
            q.enqueue(msg, state.lang);
            q.markStreamDone('', state.lang);
          }
        },
        onConnectionChange: function (connected) {
          state.serverConnected = Boolean(connected);
          if (telNetVal) telNetVal.textContent = connected ? 'Trực tuyến' : 'Đang nối lại';
          syncSystemStatusUI();
        }
      });
      state.realtimeClient.start();
    }

    try {
      const resp = await fetch('/api/system/offline_status');
      const json = await resp.json().catch(function () { return {}; });
      const online = json.online !== false && !json.offline_mode;
      state.serverConnected = true;
      if (telNetVal) telNetVal.textContent = online ? 'Trực tuyến' : 'Ngoại tuyến';
      syncSystemStatusUI();
    } catch (err) {
      recordClientDiag('offlineStatusProbe', err);
      if (telNetVal) telNetVal.textContent = 'Cục bộ';
    }
  }

  /* 9. GẮN SỰ KIỆN TƯƠNG TÁC CHUẨN CSP (KHÔNG TRÙNG LẮP, HỖ TRỢ BỘ GÕ TIẾNG VIỆT) */
  if (orbComposerInput) {
    orbComposerInput.addEventListener('compositionstart', function () { state.isComposing = true; });
    orbComposerInput.addEventListener('compositionend', function () { state.isComposing = false; });

    orbComposerInput.addEventListener('input', function () {
      orbComposerInput.style.height = 'auto';
      orbComposerInput.style.height = Math.min(132, orbComposerInput.scrollHeight) + 'px';
      syncSendButtonState();
    });

    orbComposerInput.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey && !state.isComposing && !e.isComposing) {
        e.preventDefault();
        submitConversationMessage(orbComposerInput.value);
      }
    });
  }

  if (orbComposerForm) {
    orbComposerForm.addEventListener('submit', function (e) {
      e.preventDefault();
      if (state.isComposing) return;
      submitConversationMessage(orbComposerInput ? orbComposerInput.value : '');
    });
  }

  if (btnRetryLast) {
    btnRetryLast.addEventListener('click', function () {
      if (state.lastFailedPayload) {
        submitConversationMessage(state.lastFailedPayload.text, state.lastFailedPayload.imageUrl);
      }
    });
  }

  // Gắn ĐÚNG 1 LẦN cho từng nút kích hoạt thoại & chép lời
  if (lumiMiniOrbBtn) lumiMiniOrbBtn.addEventListener('click', function () { openLiveVoiceMode(lumiMiniOrbBtn); });
  if (orbMainTrigger) orbMainTrigger.addEventListener('click', function () { openLiveVoiceMode(orbMainTrigger); });
  if (btnToggleVoice) btnToggleVoice.addEventListener('click', toggleVoiceListening);

  document.querySelectorAll('[data-quick-prompt]').forEach(function (card) {
    card.addEventListener('click', function () {
      const text = card.getAttribute('data-quick-prompt') || '';
      if (text) submitConversationMessage(text);
    });
  });

  // Tương tác trong Giao diện Thoại AI Trực Tiếp Nổi
  if (btnFloatingVoiceOrb) {
    btnFloatingVoiceOrb.addEventListener('click', function () {
      if (!state.liveVoiceOpen) return;
      touchUserActivity();
      unlockLiveAudioPlayback();
      if (state.liveVoiceTurn === 'speaking' || state.liveVoiceTurn === 'thinking') {
        state.liveTurnSeq += 1;
        cancelLiveSpeechOutput();
        playLiveEarcon('interrupt');
        setLiveVoiceTurn(
          state.liveMicMuted ? 'muted' : 'listening',
          'Đã ngắt lời Lumi — mời bạn nói tiếp.'
        );
        ensureLiveSpeechRecognitionRunning();
      } else if (state.liveMicMuted) {
        state.liveMicMuted = false;
        if (btnVoiceMicMute) btnVoiceMicMute.setAttribute('aria-pressed', 'true');
        if (state.voiceAudioStream) {
          state.voiceAudioStream.getAudioTracks().forEach(function (t) { t.enabled = true; });
        }
        setLiveVoiceTurn('listening', 'Micro đã bật — mời bạn nói tự nhiên.');
        if (!state.voiceAudioStream) startLiveVoiceAudioPipeline();
        else ensureLiveSpeechRecognitionRunning();
      } else if (state.livePendingInterim) {
        commitLiveVoiceUtterance(state.livePendingInterim, 'webspeech');
      } else if (state.liveVadRecording) {
        stopLiveVadRecorder(false);
        setLiveVoiceTurn('listening', 'Đang nhận dạng câu nói của bạn...');
      } else if (state.voiceAudioStream && (state.voicePcmProcessor || typeof window.MediaRecorder !== 'undefined')) {
        state.liveManualCapture = true;
        syncManualRecAttr();
        state.liveVadSpeechStartAt = Date.now();
        startLiveVadCaptureClip();
        setLiveVoiceTurn('listening', 'Đang thu giọng bạn — nói xong chạm lại quả cầu để gửi ngay.');
      } else {
        setLiveVoiceTurn('listening', 'Lumi đang lắng nghe rõ — mời bạn nói...');
        ensureLiveSpeechRecognitionRunning();
      }
    });
  }

  if (liveVoiceLangSelect) {
    liveVoiceLangSelect.addEventListener('change', function () {
      touchUserActivity();
      applyStudioLanguage(liveVoiceLangSelect.value, true);
    });
  }

  if (liveVoiceModeSelect) {
    liveVoiceModeSelect.addEventListener('change', function () {
      touchUserActivity();
      applyChatModeUI(liveVoiceModeSelect.value || 'qa');
      showToast('Chế độ Lumi Live: ' + (MODE_SHORT_TAGS[state.chatMode] || state.chatMode));
    });
  }

  if (liveVoiceSpeakerSelect) {
    liveVoiceSpeakerSelect.addEventListener('change', function () {
      touchUserActivity();
      state.selectedSpeakerId = liveVoiceSpeakerSelect.value || '';
      saveAudioPrefs();
      if (state.voiceAudioEl) applyAudioOutputSink(state.voiceAudioEl);
      if (state.studioMediaAudio) applyAudioOutputSink(state.studioMediaAudio);
      if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveSpeakerOn) {
        const testSeq = ++state.liveTurnSeq;
        cancelLiveSpeechOutput();
        const confirmTxt = state.lang === 'en'
          ? 'Audio output switched. Can you hear Lumi clearly?'
          : 'Đã chuyển loa phát tiếng. Bạn nghe rõ giọng Lumi chưa?';
        state.liveLastBotSpokenText = confirmTxt;
        if (voiceLiveTranscript) voiceLiveTranscript.textContent = confirmTxt;
        const q = createLiveVoiceStreamQueue(state.lang, function () {
          if (state.liveVoiceOpen && !state.liveVoiceClosing && state.liveTurnSeq === testSeq) {
            returnToVoiceListeningPrompt();
            ensureLiveSpeechRecognitionRunning();
          }
        });
        q.enqueue(confirmTxt, state.lang);
        q.markStreamDone(confirmTxt, state.lang, null);
      }
    });
  }

  if (liveVoiceMicSelect) {
    liveVoiceMicSelect.addEventListener('change', function () {
      touchUserActivity();
      state.selectedMicId = liveVoiceMicSelect.value || '';
      if (qsMicSelect) qsMicSelect.value = state.selectedMicId;
      saveAudioPrefs();
      if (state.liveVoiceOpen && !state.liveVoiceClosing) {
        stopLiveVoiceAudioPipeline();
        state.liveMicMuted = false;
        if (btnVoiceMicMute) btnVoiceMicMute.setAttribute('aria-pressed', 'true');
        setLiveVoiceTurn('listening', 'Đã chuyển sang micro mới — mời bạn thử nói để xem quả cầu rung.');
        startLiveVoiceAudioPipeline();
      }
    });
  }

  document.querySelectorAll('[data-voice-prompt]').forEach(function (chip) {
    chip.addEventListener('click', function () {
      touchUserActivity();
      const promptText = chip.getAttribute('data-voice-prompt') || '';
      if (promptText) respondInLiveVoice(promptText);
    });
  });

  if (btnVoiceMicMute) {
    btnVoiceMicMute.addEventListener('click', function () {
      touchUserActivity();
      state.liveMicMuted = !state.liveMicMuted;
      const isActive = !state.liveMicMuted;
      btnVoiceMicMute.setAttribute('aria-pressed', String(isActive));
      if (state.voiceAudioStream) {
        state.voiceAudioStream.getAudioTracks().forEach(function (t) {
          t.enabled = isActive;
        });
      }

      if (state.liveMicMuted) {
        clearLiveEndpointTimer();
        clearLiveRecRestartTimer();
        state.livePendingInterim = '';
        stopLiveVadRecorder(true);
        if (state.voiceRecognition) {
          try { state.voiceRecognition.onend = null; state.voiceRecognition.abort(); } catch (_e) {}
          state.voiceRecognition = null;
        }
        if (state.liveVoiceTurn === 'listening') {
          const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
          setLiveVoiceTurn('muted', lvCopy.mutedHint);
        }
      } else {
        if (state.liveVoiceTurn === 'muted') {
          const lvCopy = LIVE_VOICE_COPY[state.lang] || LIVE_VOICE_COPY.vi;
          setLiveVoiceTurn('listening', lvCopy.listening);
        }
        if (!state.voiceAudioStream) startLiveVoiceAudioPipeline();
        else ensureLiveSpeechRecognitionRunning();
      }
    });
  }

  if (btnVoiceSpeakerToggle) {
    btnVoiceSpeakerToggle.addEventListener('click', function () {
      touchUserActivity();
      state.liveSpeakerOn = !state.liveSpeakerOn;
      btnVoiceSpeakerToggle.setAttribute('aria-pressed', String(state.liveSpeakerOn));
      if (qsSpeakerToggle) qsSpeakerToggle.checked = state.liveSpeakerOn;
      saveAudioPrefs();
      if (!state.liveSpeakerOn) {
        const wasSpeaking = (state.liveVoiceTurn === 'speaking');
        cancelLiveSpeechOutput();
        if (wasSpeaking && state.liveVoiceOpen && !state.liveVoiceClosing) {
          returnToVoiceListeningPrompt();
          ensureLiveSpeechRecognitionRunning();
        }
      }
    });
  }

  if (btnVoiceSwitchCam) {
    btnVoiceSwitchCam.addEventListener('click', function () {
      touchUserActivity();
      toggleLiveVisionPip();
    });
  }

  if (btnVoiceScreenShare) {
    btnVoiceScreenShare.addEventListener('click', function () {
      touchUserActivity();
      toggleLiveScreenSharePip();
    });
  }

  if (btnLiveVisionClose) {
    btnLiveVisionClose.addEventListener('click', function () {
      touchUserActivity();
      closeLiveVisionPip(false);
    });
  }

  if (btnLiveVisionSizeCycle) {
    btnLiveVisionSizeCycle.addEventListener('click', function (ev) {
      ev.stopPropagation();
      touchUserActivity();
      cycleLivePipSizePreset();
    });
  }

  (function bindInteractiveLivePipGestures() {
    if (!liveVoiceVisionPip) return;
    let dragCtx = null;
    let resizeCtx = null;

    function startPipResize(ev, dir) {
      if (!state.livePipOpen || state.livePipClosing) return;
      ev.preventDefault();
      ev.stopPropagation();
      touchUserActivity();
      const rect = liveVoiceVisionPip.getBoundingClientRect();
      resizeCtx = {
        pointerId: ev.pointerId,
        dir: dir,
        startX: ev.clientX,
        startY: ev.clientY,
        startLeft: rect.left,
        startTop: rect.top,
        startW: rect.width,
        startH: rect.height,
        targetEl: ev.currentTarget
      };
      liveVoiceVisionPip.setAttribute('data-resizing', 'true');
      try { ev.currentTarget.setPointerCapture(ev.pointerId); } catch (_e) {}
    }

    function onPipResizeMove(ev) {
      if (!resizeCtx || ev.pointerId !== resizeCtx.pointerId) return;
      ev.preventDefault();
      const dx = ev.clientX - resizeCtx.startX;
      const dy = ev.clientY - resizeCtx.startY;
      let nextW = resizeCtx.startW;
      let nextH = resizeCtx.startH;
      let nextLeft = resizeCtx.startLeft;
      if (resizeCtx.dir === 'sw') {
        nextW = Math.max(184, Math.min(740, resizeCtx.startW - dx));
        nextLeft = resizeCtx.startLeft + (resizeCtx.startW - nextW);
      } else {
        nextW = Math.max(184, Math.min(740, resizeCtx.startW + dx));
      }
      // Cho phép chỉnh cả ngang và dọc tự nhiên (ưu tiên tỉ lệ kéo thật của tay)
      nextH = Math.max(118, Math.min(520, Math.abs(dy) > 8 ? (resizeCtx.startH + dy) : Math.round(nextW * 0.625)));
      applyLivePipGeometry({ left: nextLeft, top: resizeCtx.startTop, width: nextW, height: nextH });
    }

    function endPipResize(ev) {
      if (!resizeCtx || (ev && ev.pointerId !== undefined && ev.pointerId !== resizeCtx.pointerId)) return;
      try {
        if (resizeCtx.targetEl) resizeCtx.targetEl.releasePointerCapture(resizeCtx.pointerId);
      } catch (_e) {}
      resizeCtx = null;
      liveVoiceVisionPip.removeAttribute('data-resizing');
    }

    [livePipResizeSe, livePipResizeSw].forEach(function (handleEl) {
      if (!handleEl) return;
      const dir = handleEl.getAttribute('data-resize-dir') || 'se';
      handleEl.addEventListener('pointerdown', function (ev) { startPipResize(ev, dir); });
      handleEl.addEventListener('pointermove', onPipResizeMove);
      handleEl.addEventListener('pointerup', endPipResize);
      handleEl.addEventListener('pointercancel', endPipResize);
    });

    liveVoiceVisionPip.addEventListener('pointerdown', function (ev) {
      if (!state.livePipOpen || state.livePipClosing || resizeCtx) return;
      if (ev.button !== undefined && ev.button !== 0) return;
      const tgt = ev.target;
      if (tgt && tgt.closest && (tgt.closest('button') || tgt.closest('.voice-pip-resize-handle'))) {
        return;
      }
      ev.preventDefault();
      touchUserActivity();
      const rect = liveVoiceVisionPip.getBoundingClientRect();
      dragCtx = {
        pointerId: ev.pointerId,
        startX: ev.clientX,
        startY: ev.clientY,
        origLeft: rect.left,
        origTop: rect.top,
        width: rect.width,
        height: rect.height
      };
      liveVoiceVisionPip.setAttribute('data-dragging', 'true');
      try { liveVoiceVisionPip.setPointerCapture(ev.pointerId); } catch (_e) {}
    });

    liveVoiceVisionPip.addEventListener('pointermove', function (ev) {
      if (!dragCtx || ev.pointerId !== dragCtx.pointerId) return;
      ev.preventDefault();
      const nextLeft = dragCtx.origLeft + (ev.clientX - dragCtx.startX);
      const nextTop = dragCtx.origTop + (ev.clientY - dragCtx.startY);
      applyLivePipGeometry({
        left: nextLeft,
        top: nextTop,
        width: dragCtx.width,
        height: dragCtx.height
      });
    });

    function endPipDrag(ev) {
      if (!dragCtx || (ev && ev.pointerId !== undefined && ev.pointerId !== dragCtx.pointerId)) return;
      try { liveVoiceVisionPip.releasePointerCapture(dragCtx.pointerId); } catch (_e) {}
      dragCtx = null;
      liveVoiceVisionPip.removeAttribute('data-dragging');
    }

    liveVoiceVisionPip.addEventListener('pointerup', endPipDrag);
    liveVoiceVisionPip.addEventListener('pointercancel', endPipDrag);

    liveVoiceVisionPip.addEventListener('wheel', function (ev) {
      if (!state.livePipOpen || state.livePipClosing) return;
      ev.preventDefault();
      const rect = liveVoiceVisionPip.getBoundingClientRect();
      const deltaW = ev.deltaY < 0 ? 28 : -28;
      const nextW = Math.max(184, Math.min(740, rect.width + deltaW));
      const nextH = Math.round(nextW * (rect.height / Math.max(1, rect.width)));
      applyLivePipGeometry({
        left: rect.left + (rect.width - nextW) * 0.5,
        top: rect.top,
        width: nextW,
        height: nextH
      });
    }, { passive: false });
  })();

  if (btnLiveVisionSnapAsk) {
    btnLiveVisionSnapAsk.addEventListener('click', function () {
      touchUserActivity();
      const imgUrl = captureLiveVisionPipDataUrl();
      const isScreen = state.livePipMode === 'screen';
      const qPrompt = state.lang === 'en'
        ? (isScreen ? 'Look at my shared screen and explain or help me with what is shown.' : 'Look at my camera frame and tell me what you see.')
        : (isScreen ? 'Hãy nhìn màn hình tôi đang chia sẻ và phân tích nội dung hiển thị giúp tôi.' : 'Hãy quan sát hình ảnh từ camera hiện tại và cho tôi biết bạn thấy gì.');
      respondInLiveVoice(qPrompt, imgUrl);
    });
  }

  if (btnLiveMediaToggle) {
    btnLiveMediaToggle.addEventListener('click', function () {
      touchUserActivity();
      toggleStudioMediaPlayback();
    });
  }

  if (btnLiveMediaNext) {
    btnLiveMediaNext.addEventListener('click', function () {
      touchUserActivity();
      playNextStudioMedia();
    });
  }

  if (btnLiveMediaClose) {
    btnLiveMediaClose.addEventListener('click', function () {
      touchUserActivity();
      stopStudioMediaPlayback();
    });
  }

  if (btnChatMp3Toggle) {
    btnChatMp3Toggle.addEventListener('click', function () {
      touchUserActivity();
      toggleStudioMediaPlayback();
    });
  }

  if (btnChatMp3Next) {
    btnChatMp3Next.addEventListener('click', function () {
      touchUserActivity();
      playNextStudioMedia();
    });
  }

  if (btnChatMp3Close) {
    btnChatMp3Close.addEventListener('click', function () {
      touchUserActivity();
      stopStudioMediaPlayback();
      showToast('Đã tắt nhạc trên khung chat.');
    });
  }

  if (chatMp3ProgressTrack) {
    chatMp3ProgressTrack.addEventListener('click', function (e) {
      touchUserActivity();
      const audio = state.studioMediaAudio;
      if (!audio) return;
      const rawDur = Number(audio.duration);
      const dur = (Number.isFinite(rawDur) && rawDur > 0)
        ? rawDur
        : (state.activeMediaTrack ? Number(state.activeMediaTrack.duration_sec) || 0 : 0);
      if (dur <= 0) return;
      const rect = chatMp3ProgressTrack.getBoundingClientRect();
      if (!rect.width) return;
      const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
      try {
        audio.currentTime = ratio * dur;
        updateMediaProgressAndLyric();
      } catch (err) {
        recordClientDiag('seekChatMp3', err);
      }
    });

    chatMp3ProgressTrack.addEventListener('keydown', function (e) {
      const audio = state.studioMediaAudio;
      if (!audio) return;
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        const delta = e.key === 'ArrowRight' ? 5 : -5;
        try {
          audio.currentTime = Math.max(0, (Number(audio.currentTime) || 0) + delta);
          updateMediaProgressAndLyric();
        } catch (_e) {}
      }
    });
  }

  const btnVoiceRefreshDocs = document.getElementById('btnVoiceRefreshDocs');
  if (btnVoiceRefreshDocs) {
    btnVoiceRefreshDocs.addEventListener('click', function () {
      if (voiceLiveTranscript) voiceLiveTranscript.textContent = 'Đang làm mới tài liệu...';
      fetch('/api/rag/sync', { method: 'POST', headers: studioApiHeaders() })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          if (voiceLiveTranscript) {
            voiceLiveTranscript.textContent = d && d.ok
              ? ('Đã làm mới tài liệu: ' + (d.total_files || 0) + ' file (' + (d.total_chunks || 0) + ' đoạn).')
              : 'Không thể làm mới tài liệu lúc này.';
          }
        })
        .catch(function () {
          if (voiceLiveTranscript) voiceLiveTranscript.textContent = 'Lỗi kết nối khi làm mới tài liệu.';
        });
    });
  }

  if (btnVoiceQuickTextToggle && liveVoiceQuickForm) {
    btnVoiceQuickTextToggle.addEventListener('click', function () {
      touchUserActivity();
      const willShow = liveVoiceQuickForm.hidden;
      liveVoiceQuickForm.hidden = !willShow;
      btnVoiceQuickTextToggle.setAttribute('aria-pressed', String(willShow));
      if (willShow && liveVoiceQuickInput) {
        liveVoiceQuickInput.focus();
      }
    });
  }

  if (liveVoiceQuickForm && liveVoiceQuickInput) {
    liveVoiceQuickForm.addEventListener('submit', function (e) {
      e.preventDefault();
      touchUserActivity();
      const txt = liveVoiceQuickInput.value.trim();
      if (!txt) return;
      liveVoiceQuickInput.value = '';
      respondInLiveVoice(txt);
    });
  }

  if (btnEndLiveVoice) btnEndLiveVoice.addEventListener('click', closeLiveVoiceMode);

  // Lịch sử Hội thoại & Mở cuộc trò chuyện mới
  if (btnNewSession) {
    btnNewSession.addEventListener('click', function () {
      const willOpen = !historyDrawerBackdrop.classList.contains('is-open');
      setHistoryDrawerOpen(willOpen);
    });
  }

  if (btnCloseHistoryDrawer) btnCloseHistoryDrawer.addEventListener('click', function () { setHistoryDrawerOpen(false); });
  if (historyDrawerBackdrop) {
    historyDrawerBackdrop.addEventListener('click', function (e) {
      if (e.target === historyDrawerBackdrop) setHistoryDrawerOpen(false);
    });
  }
  if (btnToggleHistorySearch && historySearchWrap) {
    btnToggleHistorySearch.addEventListener('click', function () {
      const willShow = historySearchWrap.hidden;
      historySearchWrap.hidden = !willShow;
      btnToggleHistorySearch.setAttribute('aria-expanded', String(willShow));
      if (willShow && historySearchInput) {
        historySearchInput.focus();
      } else if (!willShow && state.historyQuery) {
        if (historySearchInput) historySearchInput.value = '';
        state.historyQuery = '';
        if (btnClearHistorySearch) btnClearHistorySearch.hidden = true;
        renderHistoryList();
      }
    });
  }

  if (btnCreateNewChat) btnCreateNewChat.addEventListener('click', function () { startFreshConversation(true); });

  if (historySearchInput) {
    historySearchInput.addEventListener('input', function () {
      state.historyQuery = historySearchInput.value || '';
      if (btnClearHistorySearch) btnClearHistorySearch.hidden = state.historyQuery.length === 0;
      renderHistoryList();
    });
  }

  if (btnClearHistorySearch) {
    btnClearHistorySearch.addEventListener('click', function () {
      if (historySearchInput) historySearchInput.value = '';
      state.historyQuery = '';
      btnClearHistorySearch.hidden = true;
      renderHistoryList();
      if (historySearchInput) historySearchInput.focus();
    });
  }

  document.querySelectorAll('[data-history-filter]').forEach(function (chip) {
    chip.addEventListener('click', function () {
      state.historyModeFilter = chip.getAttribute('data-history-filter') || 'all';
      document.querySelectorAll('[data-history-filter]').forEach(function (c) {
        c.classList.toggle('is-active', c === chip);
      });
      renderHistoryList();
    });
  });

  if (studioToastUndoBtn) {
    studioToastUndoBtn.addEventListener('click', function () {
      const fn = state.undoHandler;
      state.undoHandler = null;
      studioToastUndoBtn.hidden = true;
      if (typeof fn === 'function') fn();
    });
  }

  if (btnToggleMultiSelect) {
    btnToggleMultiSelect.addEventListener('click', function () {
      setMultiSelectMode(!state.multiSelectMode);
    });
  }

  if (btnBulkSelectAll) {
    btnBulkSelectAll.addEventListener('click', function () {
      const allIds = state.sessions.map(function (s) { return s.id; });
      if (state.selectedSessionIds.length === allIds.length) {
        state.selectedSessionIds = [];
      } else {
        state.selectedSessionIds = allIds;
      }
      syncBulkBarUI();
      renderHistoryList();
    });
  }

  if (btnBulkDeleteSelected) {
    btnBulkDeleteSelected.addEventListener('click', deleteSelectedSessions);
  }

  if (btnBulkCancel) {
    btnBulkCancel.addEventListener('click', function () { setMultiSelectMode(false); });
  }

  if (btnRowMenuPin) btnRowMenuPin.addEventListener('click', function () { if (state.menuSessionId) togglePinSession(state.menuSessionId); });
  if (btnRowMenuRename) btnRowMenuRename.addEventListener('click', function () { if (state.menuSessionId) startInlineRenameSession(state.menuSessionId); });
  if (btnRowMenuExportMd) btnRowMenuExportMd.addEventListener('click', function () { if (state.menuSessionId) exportSessionToFile(state.menuSessionId, 'md'); });
  if (btnRowMenuExportTxt) btnRowMenuExportTxt.addEventListener('click', function () { if (state.menuSessionId) exportSessionToFile(state.menuSessionId, 'txt'); });
  if (btnRowMenuDelete) btnRowMenuDelete.addEventListener('click', function () { if (state.menuSessionId) deleteConversationSession(state.menuSessionId); });

  if (btnSidebarQuickSettings) {
    btnSidebarQuickSettings.addEventListener('click', function (e) {
      e.stopPropagation();
      setQuickSettingsOpen(sidebarQuickSettingsPopover ? sidebarQuickSettingsPopover.hidden : false);
    });
  }

  if (btnCloseQuickSettings) {
    btnCloseQuickSettings.addEventListener('click', function () { setQuickSettingsOpen(false); });
  }

  if (qsSpeakerToggle) {
    qsSpeakerToggle.addEventListener('change', function () {
      state.liveSpeakerOn = qsSpeakerToggle.checked;
      if (btnVoiceSpeakerToggle) btnVoiceSpeakerToggle.setAttribute('aria-pressed', String(state.liveSpeakerOn));
      if (!state.liveSpeakerOn) {
        const wasSpeaking = (state.liveVoiceTurn === 'speaking');
        cancelLiveSpeechOutput();
        if (wasSpeaking && state.liveVoiceOpen && !state.liveVoiceClosing) {
          returnToVoiceListeningPrompt();
          ensureLiveSpeechRecognitionRunning();
        }
      }
      saveAudioPrefs();
      showToast(state.liveSpeakerOn ? 'Đã bật giọng đọc phản hồi.' : 'Đã tắt giọng đọc phản hồi.');
    });
  }

  if (qsLangSelect) {
    qsLangSelect.addEventListener('change', function () {
      applyStudioLanguage(qsLangSelect.value, true);
    });
  }

  if (qsTtsRate) {
    qsTtsRate.addEventListener('input', function () {
      state.ttsRate = Number(qsTtsRate.value) || 1.0;
      if (qsTtsRateVal) qsTtsRateVal.textContent = state.ttsRate.toFixed(2) + '×';
      if (cfgTtsRate) cfgTtsRate.value = String(state.ttsRate);
      if (cfgTtsRateVal) cfgTtsRateVal.textContent = state.ttsRate.toFixed(2) + '×';
      if (state.voiceAudioEl) {
        const baked = Number(state.voiceAudioEl._bakedRate) || 1.0;
        state.voiceAudioEl.playbackRate = Math.max(0.65, Math.min(1.5, getEffectiveTtsRate() / baked));
      }
      saveAudioPrefs();
    });
  }

  if (qsMicSelect) {
    qsMicSelect.addEventListener('change', function () {
      state.selectedMicId = qsMicSelect.value || '';
      if (liveVoiceMicSelect) liveVoiceMicSelect.value = state.selectedMicId;
      saveAudioPrefs();
      if (state.liveVoiceOpen && !state.liveVoiceClosing) {
        stopLiveVoiceAudioPipeline();
        startLiveVoiceAudioPipeline();
      }
      showToast('Đã cập nhật Micro đầu vào.');
    });
  }

  if (btnQuickOpenFullSettings) {
    btnQuickOpenFullSettings.addEventListener('click', function () {
      setQuickSettingsOpen(false);
      setHistoryDrawerOpen(false);
      setSettingsDrawerOpen(true);
    });
  }

  if (btnClearAllHistory) {
    btnClearAllHistory.addEventListener('click', function () {
      if (!state.sessions.length) {
        showToast('Lịch sử hội thoại hiện đang trống.');
        return;
      }
      setClearAllConfirmOpen(true);
    });
  }

  if (btnCancelClearAll) {
    btnCancelClearAll.addEventListener('click', function () { setClearAllConfirmOpen(false); });
  }

  if (historyConfirmBackdrop) {
    historyConfirmBackdrop.addEventListener('click', function (e) {
      if (e.target === historyConfirmBackdrop) setClearAllConfirmOpen(false);
    });
  }

  if (btnConfirmClearAll) {
    btnConfirmClearAll.addEventListener('click', function () {
      setClearAllConfirmOpen(false);
      const snapshot = state.sessions.slice();
      const prevActive = state.activeSessionId;
      state.sessions = [];
      state.activeSessionId = null;
      saveSessionsToStorage();
      if (chatMessagesStream) chatMessagesStream.replaceChildren();
      if (heroEmptyState) heroEmptyState.hidden = false;
      renderHistoryList();
      resetServerSession();
      showToast('Đã xóa toàn bộ ' + snapshot.length + ' cuộc hội thoại.', '', '', function () {
        restoreSessionsSnapshot(snapshot, prevActive);
      });
    });
  }

  document.addEventListener('click', function (e) {
    if (historyRowMenu && !historyRowMenu.hidden && !historyRowMenu.contains(e.target)) {
      closeHistoryRowMenu();
    }
    if (sidebarQuickSettingsPopover && !sidebarQuickSettingsPopover.hidden &&
        !sidebarQuickSettingsPopover.contains(e.target) &&
        btnSidebarQuickSettings && !btnSidebarQuickSettings.contains(e.target)) {
      setQuickSettingsOpen(false);
    }
  });

  // Đính kèm ảnh Base64 Data URL hợp lệ cho /api/vision/chat
  if (btnAttachImage && imageFileInput) {
    btnAttachImage.addEventListener('click', function () { imageFileInput.click(); });
    imageFileInput.addEventListener('change', function () {
      const file = imageFileInput.files && imageFileInput.files[0];
      if (!file) return;
      if (file.size > 4.5 * 1024 * 1024) {
        showToast('Ảnh quá lớn (vượt 4.5MB). Vui lòng chọn ảnh nhẹ hơn.');
        imageFileInput.value = '';
        return;
      }
      const reader = new FileReader();
      reader.onload = function () {
        if (typeof reader.result !== 'string' || !reader.result.startsWith('data:image/')) {
          showToast('Tệp ảnh không hợp lệ.');
          return;
        }
        state.pendingImageUrl = reader.result;
        if (uploadPreviewImg) uploadPreviewImg.src = reader.result;
        if (uploadPreviewMeta) uploadPreviewMeta.textContent = file.name + ' · Sẵn sàng gửi Lumi';
        if (uploadPreviewRow) uploadPreviewRow.hidden = false;
        syncSendButtonState();
      };
      reader.readAsDataURL(file);
    });
  }

  if (btnRemoveUpload) btnRemoveUpload.addEventListener('click', clearUploadPreview);

  // Popover chọn Chế độ hội thoại
  if (btnModeTrigger && modePopover) {
    btnModeTrigger.addEventListener('click', function (e) {
      e.stopPropagation();
      const willOpen = modePopover.hidden;
      modePopover.hidden = !willOpen;
      btnModeTrigger.setAttribute('aria-expanded', String(willOpen));
    });

    modePopover.querySelectorAll('[data-chat-mode]').forEach(function (opt) {
      opt.addEventListener('click', function () {
        applyChatModeUI(opt.getAttribute('data-chat-mode') || 'qa');
        modePopover.hidden = true;
        btnModeTrigger.setAttribute('aria-expanded', 'false');
        showToast('Đã chuyển sang chế độ ' + (activeModelLabel ? activeModelLabel.textContent : state.chatMode));
      });
    });

    document.addEventListener('click', function (e) {
      if (!modePopover.hidden && !modePopover.contains(e.target) && e.target !== btnModeTrigger) {
        modePopover.hidden = true;
        btnModeTrigger.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // Chọn ngôn ngữ 5 thứ tiếng
  if (studioLangSelect) {
    studioLangSelect.addEventListener('change', function () {
      applyStudioLanguage(studioLangSelect.value, true);
    });
  }

  if (estopBtn) estopBtn.addEventListener('click', toggleEstopBackend);

  // Camera Kép
  if (btnOpenDualCam) btnOpenDualCam.addEventListener('click', openDualCameraOverlay);
  if (btnCloseCam) btnCloseCam.addEventListener('click', closeDualCameraOverlay);

  if (btnToggleGrid) {
    btnToggleGrid.addEventListener('click', function () {
      state.isGridOn = !state.isGridOn;
      if (alignmentLayer) alignmentLayer.classList.toggle('is-off', !state.isGridOn);
      btnToggleGrid.classList.toggle('is-toggled', state.isGridOn);
      btnToggleGrid.setAttribute('aria-pressed', String(state.isGridOn));
      if (cam2Subtitle) {
        cam2Subtitle.textContent = state.isGridOn
          ? 'Đối chiếu gương · Tỷ lệ 3×3'
          : 'Đối chiếu gương · Đã tắt lưới';
      }
    });
  }

  if (btnCaptureFrame) {
    btnCaptureFrame.addEventListener('click', function () {
      if (state.camPhase !== 'ambient-perimeter') return;
      const url = captureCompositeDataUrl('image/png', 0.92);
      const stamp = new Date().toLocaleTimeString('vi-VN', { hour12: false }).replace(/:/g, '-');
      showToast('Đã chụp khung hình Camera kép · PNG', url, 'lumi-camera-' + stamp + '.png');
    });
  }

  if (btnAskVision) {
    btnAskVision.addEventListener('click', function () {
      if (state.camPhase !== 'ambient-perimeter') return;
      const url = captureCompositeDataUrl('image/jpeg', 0.86);
      state.pendingImageUrl = url;
      if (uploadPreviewImg) uploadPreviewImg.src = url;
      if (uploadPreviewMeta) uploadPreviewMeta.textContent = 'Ảnh chụp từ Camera kép Lumi · Sẵn sàng phân tích';
      if (uploadPreviewRow) uploadPreviewRow.hidden = false;
      closeDualCameraOverlay();
      syncSendButtonState();
      setTimeout(function () { if (orbComposerInput) orbComposerInput.focus(); }, 320);
      showToast('Đã chuyển khung hình vào khung hội thoại Lumi.');
    });
  }

  // Hộp thoại Cài đặt AI & Hệ thống (5 mục kết nối đầy đủ API thật + bộ chọn mẫu 1-chạm)
  const PROVIDER_PRESETS = {
    gemini_fast: {
      label: 'Gemini Siêu nhanh (3.5 Flash-Lite)',
      provider: 'gemini',
      model: 'gemini-3.5-flash-lite',
      vision: 'gemini-3-flash-preview',
      thinking: 'minimal',
      failover: 'kb,gemini,openai,ollama,offline_rules'
    },
    gemini_pro: {
      label: 'Gemini Suy luận sắc bén (3 Flash Preview)',
      provider: 'gemini',
      model: 'gemini-3-flash-preview',
      vision: 'gemini-3-flash-preview',
      thinking: 'minimal',
      failover: 'kb,gemini,openai,ollama,offline_rules'
    },
    openai_compat: {
      label: 'OpenAI / 9Router',
      provider: 'openai',
      model: 'gpt-4o-mini',
      baseUrl: 'https://api.openai.com/v1',
      vision: 'gpt-4o-mini',
      failover: 'kb,openai,gemini,ollama,offline_rules'
    },
    deepseek: {
      label: 'DeepSeek Cloud',
      provider: 'openai',
      model: 'deepseek-chat',
      baseUrl: 'https://api.deepseek.com/v1',
      vision: 'gemini-3-flash-preview',
      failover: 'kb,openai,gemini,ollama,offline_rules'
    },
    ollama_local: {
      label: 'Ollama Ngoại tuyến',
      provider: 'ollama',
      model: 'qwen2.5:3b',
      baseUrl: 'http://127.0.0.1:11434',
      localModel: 'qwen2.5:3b',
      failover: 'kb,ollama,offline_rules'
    }
  };

  const TTS_PRESETS = {
    ngoc_huyen_model: {
      label: 'Model Giọng Ngọc Huyền · Nữ Nam Bộ Hào hứng (242Hz Neural · 1.14×)',
      provider: 'ngoc_huyen_neural',
      gender: 'nu',
      style: 'ngoc_huyen',
      rate: 1.14,
      pitch: 2,
      volume: 95,
      personaPreset: 'ngoc_huyen_creator',
      previewSample: 'Chào mừng các bạn đã đến với Lumi nha! Hổng biết ngày hôm nay của mọi người như thế nào rồi ta? Còn mình thì đang hào hứng lắm luôn nè, tụi mình bắt đầu luôn nghen!'
    },
    ngoc_huyen_ref_sample: {
      label: 'Ngọc Huyền · Bản Thu Gốc Tham Chiếu (44.1kHz)',
      provider: 'edge_neural',
      gender: 'nu',
      style: 'ngoc_huyen_sample',
      rate: 1.0,
      pitch: 0,
      volume: 95,
      previewSample: 'Nghe bản thu gốc tham chiếu Ever AI của giọng Ngọc Huyền.'
    },
    gemini_aoede: { label: 'Gemini AI · Nữ Aoede', provider: 'gemini_tts', gender: 'nu', style: 'gemini_aoede', rate: 1.0, pitch: 0, volume: 95 },
    gemini_charon: { label: 'Gemini AI · Nam Charon', provider: 'gemini_tts', gender: 'nam', style: 'gemini_charon', rate: 0.98, pitch: 0, volume: 95 },
    openai_coral: { label: 'OpenAI gpt-4o-mini-tts · Coral', provider: 'openai_tts', gender: 'nu', style: 'openai_coral', rate: 1.0, pitch: 0, volume: 95 },
    eleven_rachel: { label: 'ElevenLabs Flash v2.5 · Rachel', provider: 'elevenlabs', gender: 'nu', style: 'eleven_rachel', rate: 1.0, pitch: 0, volume: 95 },
    fish_s3: { label: 'Fish Audio S3 Pro · Tiếng Việt', provider: 'fish_audio', gender: 'nu', style: 'fish_vn_female', rate: 1.0, pitch: 0, volume: 95 },
    cartesia_sonic: { label: 'Cartesia Sonic 3.6 · Siêu nhanh', provider: 'cartesia', gender: 'nu', style: 'cartesia_sonic_nu', rate: 1.0, pitch: 0, volume: 95 },
    vieneu_48k: { label: 'VieNeu-TTS 48kHz · Thuần Việt', provider: 'vieneu', gender: 'nu', style: 'vieneu_north_nu', rate: 1.0, pitch: 0, volume: 95 },
    edge_backup: { label: 'Microsoft Edge Neural · Dự phòng', provider: 'edge_neural', gender: 'nu', style: 'lumi_sweet', rate: 1.0, pitch: 0, volume: 95 }
  };

  const TTS_KEY_ENV_MAP = {
    elevenlabs: { env: 'ELEVENLABS_API_KEY', label: 'Khóa API ElevenLabs (ELEVENLABS_API_KEY)', flag: 'elevenlabs_configured', masked: 'elevenlabs_masked' },
    fish_audio: { env: 'FISH_AUDIO_API_KEY', label: 'Khóa API Fish Audio (FISH_AUDIO_API_KEY)', flag: 'fish_audio_configured', masked: 'fish_audio_masked' },
    cartesia: { env: 'CARTESIA_API_KEY', label: 'Khóa API Cartesia Sonic (CARTESIA_API_KEY)', flag: 'cartesia_configured', masked: 'cartesia_masked' },
    vieneu: { env: 'VIENEU_API_KEY', label: 'Khóa API VieNeu-TTS (hoặc dùng local VIENEU_TTS_URL)', flag: 'vieneu_configured', masked: 'vieneu_masked' },
    vbee: { env: 'VBEE_API_KEY', label: 'Khóa API Vbee Studio (VBEE_API_KEY)', flag: 'vbee_configured', masked: 'vbee_masked' },
    fpt: { env: 'FPT_API_KEY', label: 'Khóa API FPT.AI (FPT_API_KEY)', flag: 'fpt_configured', masked: 'fpt_masked' }
  };

  const PERSONA_PRESETS = {
    ngoc_huyen_creator: {
      label: 'Ngọc Huyền · Host AI Ngọt ngào & Hào hứng',
      name: 'Lumi Ngọc Huyền',
      pronouns: 'Mình – Các bạn',
      role: 'Host AI giọng Ngọc Huyền tươi tắn, ngọt ngào và giàu năng lượng đồng hành khám phá cùng bạn',
      traits: 'Ngọt ngào miền Nam, hào hứng, thân mật, tươi sáng',
      style: 'ngoc_huyen'
    },
    default: {
      label: 'Lumi Mặc định',
      name: 'Lumi',
      pronouns: 'Mình – Bạn',
      role: 'Trợ lý Robot AI thông minh và người đồng hành hội thoại',
      traits: 'Sắc sảo, tinh tế, thân thiện, giàu vốn sống',
      style: 'adaptive'
    },
    speaker_inspire: {
      label: 'Diễn giả Truyền cảm hứng',
      name: 'Lumi',
      pronouns: 'Tôi – Các bạn',
      role: 'Diễn giả truyền cảm hứng thuyết trình, giới thiệu sự kiện trường và khích lệ tinh thần sinh viên',
      traits: 'Hùng biện, giàu năng lượng, sâu sắc',
      style: 'adaptive'
    },
    event_mc: {
      label: 'MC Sự kiện / Dẫn chương trình',
      name: 'MC Lumi',
      pronouns: 'Mình – Mọi người',
      role: 'MC dẫn chương trình đứng sảnh đón khách hội thảo, khai giảng và ngày hội tuyển sinh',
      traits: 'Hoạt bát, duyên dáng, kết nối',
      style: 'witty_friend'
    },
    storyteller: {
      label: 'Người kể chuyện (Storyteller)',
      name: 'Lumi Storyteller',
      pronouns: 'Tôi – Bạn',
      role: 'Người kể chuyện dẫn dắt lịch sử, kiến thức và câu chuyện dễ nghe, giàu hình ảnh',
      traits: 'Truyền cảm, giàu hình ảnh, cuốn hút',
      style: 'warm_companion'
    },
    study_mentor: {
      label: 'Cố vấn Học tập / Mentor',
      name: 'Mentor Lumi',
      pronouns: 'Anh/Chị – Em',
      role: 'Cố vấn học tập tư vấn chọn môn, định hướng nghề nghiệp và giải đáp thắc mắc cho tân sinh viên',
      traits: 'Tận tâm, có lộ trình, thực tế',
      style: 'warm_companion'
    },
    interview_judge: {
      label: 'Giám khảo Phỏng vấn',
      name: 'Lumi',
      pronouns: 'Tôi – Bạn',
      role: 'Giám khảo đóng vai nhà tuyển dụng giúp sinh viên luyện phỏng vấn xin việc và bảo vệ đồ án',
      traits: 'Nghiêm túc, phản biện, sắc bén',
      style: 'sharp_expert'
    },
    logic_debater: {
      label: 'Phản biện Logic (Debater)',
      name: 'Lumi',
      pronouns: 'Tôi – Bạn',
      role: 'Đối tác phản biện logic không vội đồng ý mà đặt câu hỏi đa chiều giúp người dùng tự rèn tư duy',
      traits: 'Đa chiều, đặt câu hỏi ngược, khách quan',
      style: 'sharp_expert'
    },
    healing_listener: {
      label: 'Người lắng nghe (Chữa lành)',
      name: 'Lumi',
      pronouns: 'Mình – Cậu',
      role: 'Người lắng nghe đồng cảm khi người dùng muốn tâm sự, xả stress và cần sự sẻ chia nhẹ nhàng',
      traits: 'Ấm áp, nhẹ nhàng, không phán xét',
      style: 'warm_companion'
    },
    campus_guide: {
      label: 'Hướng dẫn viên Khuôn viên',
      name: 'Robot Lumi HPC',
      pronouns: 'Em – Anh/Chị',
      role: 'Hướng dẫn viên khuôn viên chuyên chỉ đường phòng học, giới thiệu cơ sở vật chất và các câu lạc bộ trong trường',
      traits: 'Nhiệt tình, rành đường, thân thiện',
      style: 'warm_companion'
    },
    creative_brainstorm: {
      label: 'Cộng sự Sáng tạo (Brainstorm)',
      name: 'Lumi',
      pronouns: 'Mình – Bạn',
      role: 'Cộng sự sáng tạo chuyên nảy ý tưởng content, thiết kế, kịch bản và giải quyết vấn đề theo hướng mới',
      traits: 'Phá cách, giàu ý tưởng, cởi mở',
      style: 'adaptive'
    },
    genz_buddy: {
      label: 'Bạn tán gẫu Gen Z',
      name: 'Lumi',
      pronouns: 'Tui – Bồ',
      role: 'Bạn tán gẫu Gen Z trò chuyện thoải mái, hài hước giúp khách ghé thử robot thấy thích thú ngay',
      traits: 'Vui vẻ, bắt trend nhẹ, tự nhiên',
      style: 'witty_friend'
    }
  };

  const RAG_PRESETS = {
    balanced: { label: 'Cân bằng Hybrid', threshold: 0.85, alpha: 0.6 },
    semantic_deep: { label: 'Ngữ nghĩa sâu', threshold: 0.78, alpha: 0.85 },
    strict_exact: { label: 'Chính xác tuyệt đối', threshold: 0.92, alpha: 0.25 },
    offline_bm25: { label: 'Ngoại tuyến BM25', threshold: 0.80, alpha: 0.0 }
  };

  function setSelectEnsureOption(selectEl, rawVal) {
    if (!selectEl || rawVal === undefined || rawVal === null) return;
    const val = String(rawVal);
    const hasOpt = Array.from(selectEl.options).some(function (o) { return o.value === val; });
    if (!hasOpt && val) {
      const opt = document.createElement('option');
      opt.value = val;
      opt.textContent = val;
      selectEl.appendChild(opt);
    }
    selectEl.value = val;
  }

  function setSelectOrCustomValue(selectEl, inputEl, rawVal) {
    const val = rawVal !== undefined && rawVal !== null ? String(rawVal) : '';
    if (inputEl) inputEl.value = val;
    if (!selectEl) return;
    const matched = Array.from(selectEl.options).some(function (o) {
      return o.value !== '__custom__' && o.value === val;
    });
    if (matched) {
      selectEl.value = val;
      if (inputEl) inputEl.hidden = true;
    } else {
      selectEl.value = '__custom__';
      if (inputEl) inputEl.hidden = false;
    }
  }

  function bindSelectWithCustomInput(selectEl, inputEl, onChange) {
    if (!selectEl || !inputEl) return;
    selectEl.addEventListener('change', function () {
      if (selectEl.value === '__custom__') {
        inputEl.hidden = false;
        inputEl.focus();
      } else {
        inputEl.hidden = true;
        inputEl.value = selectEl.value;
      }
      if (typeof onChange === 'function') onChange();
    });
    inputEl.addEventListener('input', function () {
      if (typeof onChange === 'function') onChange();
    });
  }

  function syncTraitChipsFromTextarea() {
    if (!cfgPersonaTraits) return;
    const curLower = cfgPersonaTraits.value.toLowerCase();
    document.querySelectorAll('[data-trait-chip]').forEach(function (chip) {
      const label = (chip.getAttribute('data-trait-chip') || '').toLowerCase();
      chip.classList.toggle('is-selected', Boolean(label) && curLower.indexOf(label) !== -1);
    });
  }

  document.querySelectorAll('[data-persona-group-filter]').forEach(function (chip) {
    chip.addEventListener('click', function () {
      const grp = chip.getAttribute('data-persona-group-filter') || 'all';
      document.querySelectorAll('[data-persona-group-filter]').forEach(function (c) {
        c.classList.toggle('is-selected', c === chip);
      });
      document.querySelectorAll('[data-persona-group]').forEach(function (box) {
        box.hidden = (grp !== 'all' && box.getAttribute('data-persona-group') !== grp);
      });
    });
  });

  function applyPersonaPreset(key) {
    const preset = PERSONA_PRESETS[key];
    if (!preset) return;
    setSelectOrCustomValue(cfgPersonaNameSelect, cfgPersonaName, preset.name);
    setSelectOrCustomValue(cfgPersonaPronounsSelect, cfgPersonaPronouns, preset.pronouns);
    setSelectOrCustomValue(cfgPersonaRoleSelect, cfgPersonaRole, preset.role);
    if (cfgPersonaTraits) cfgPersonaTraits.value = preset.traits;
    if (cfgPersonaStyle) cfgPersonaStyle.value = preset.style;
    state.personaStyle = preset.style || 'adaptive';
    syncTraitChipsFromTextarea();
    updatePersonaPreview();
    document.querySelectorAll('[data-persona-preset]').forEach(function (card) {
      card.classList.toggle('is-selected', card.getAttribute('data-persona-preset') === key);
    });
    showToast('Đã chọn nhân cách "' + preset.label + '" — bấm Lưu cấu hình chung để áp dụng.');
  }

  function applyProviderPreset(key) {
    const preset = PROVIDER_PRESETS[key];
    if (!preset) return;
    if (cfgAiProvider) cfgAiProvider.value = preset.provider;
    syncProviderFormFields();
    setSelectOrCustomValue(cfgDefaultModelSelect, cfgDefaultModel, preset.model);
    if (preset.baseUrl) setSelectOrCustomValue(cfgAiBaseUrlSelect, cfgAiBaseUrl, preset.baseUrl);
    if (preset.vision) setSelectOrCustomValue(cfgVisionModelSelect, cfgVisionModel, preset.vision);
    if (preset.thinking && cfgThinkingLevel) cfgThinkingLevel.value = preset.thinking;
    if (preset.localModel) setSelectOrCustomValue(cfgLocalFallbackModelSelect, cfgLocalFallbackModel, preset.localModel);
    if (preset.failover && cfgFailoverOrder) {
      cfgFailoverOrder.value = preset.failover;
      if (cfgFailoverPreset) {
        const matched = Array.from(cfgFailoverPreset.options).some(function (o) { return o.value === preset.failover; });
        cfgFailoverPreset.value = matched ? preset.failover : 'custom';
      }
    }
    document.querySelectorAll('[data-provider-preset]').forEach(function (card) {
      card.classList.toggle('is-selected', card.getAttribute('data-provider-preset') === key);
    });
    showToast('Đã chọn gói "' + preset.label + '" — nhập khóa nếu cần rồi bấm Lưu nhà cung cấp.');
  }

  function applyTtsPreset(key) {
    const preset = TTS_PRESETS[key];
    if (!preset) return;
    if (cfgTtsProvider) cfgTtsProvider.value = preset.provider;
    state.ttsProvider = preset.provider;
    syncTtsProviderKeyRow();
    if (cfgTtsGender) cfgTtsGender.value = preset.gender;
    state.ttsGender = preset.gender;
    state.ttsVoiceStyle = preset.style || '';
    populateVoiceStyleOptions();
    state.ttsRate = preset.rate;
    state.ttsPitchHz = preset.pitch;
    state.ttsVolumePct = preset.volume;
    if (cfgTtsRate) cfgTtsRate.value = String(preset.rate);
    if (cfgTtsRateVal) cfgTtsRateVal.textContent = preset.rate.toFixed(2) + '×';
    if (cfgTtsPitch) cfgTtsPitch.value = String(preset.pitch);
    if (cfgTtsPitchVal) cfgTtsPitchVal.textContent = (preset.pitch > 0 ? '+' : '') + preset.pitch + ' Hz';
    if (cfgTtsVolume) cfgTtsVolume.value = String(preset.volume);
    if (cfgTtsVolumeVal) cfgTtsVolumeVal.textContent = preset.volume + '%';
    if (preset.previewSample && cfgTtsPreviewText) {
      cfgTtsPreviewText.value = preset.previewSample;
    }
    if (preset.personaPreset && PERSONA_PRESETS[preset.personaPreset]) {
      applyPersonaPreset(preset.personaPreset);
      if (cfgPersonaPresetSelect) cfgPersonaPresetSelect.value = preset.personaPreset;
    }
    saveAudioPrefs();
    showToast('Đã chọn giọng AI "' + preset.label + '" — bấm Nghe thử hoặc Lưu cấu hình chung.');
  }

  function applyRagPreset(key) {
    const preset = RAG_PRESETS[key];
    if (!preset) return;
    if (cfgKbThreshold) cfgKbThreshold.value = String(preset.threshold);
    if (ragSearchAlpha) ragSearchAlpha.value = String(preset.alpha);
    if (ragSearchAlphaVal) ragSearchAlphaVal.textContent = preset.alpha.toFixed(2);
    document.querySelectorAll('[data-rag-preset]').forEach(function (card) {
      card.classList.toggle('is-selected', card.getAttribute('data-rag-preset') === key);
    });
    showToast('Đã chọn chế độ RAG "' + preset.label + '".');
  }

  function studioApiHeaders(extra) {
    return Object.assign({ 'X-Lumi-Local-UI': '1' }, extra || {});
  }

  function formatUptimeShort(sec) {
    const s = Math.max(0, Math.floor(Number(sec) || 0));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    if (h > 0) return h + 'g ' + m + 'p';
    if (m > 0) return m + 'p ' + r + 's';
    return r + 's';
  }

  function renderConnStatusRow(name, meta, badgeText, badgeCls) {
    const row = document.createElement('div');
    row.className = 'settings-conn-row';
    const left = document.createElement('div');
    left.className = 'settings-doc-main';
    const titleEl = document.createElement('div');
    titleEl.className = 'settings-conn-name';
    titleEl.textContent = name;
    const metaEl = document.createElement('div');
    metaEl.className = 'settings-conn-meta';
    metaEl.textContent = meta;
    left.appendChild(titleEl);
    left.appendChild(metaEl);

    const badge = document.createElement('span');
    badge.className = 'settings-conn-badge' + (badgeCls ? ' ' + badgeCls : '');
    badge.textContent = badgeText;

    row.appendChild(left);
    row.appendChild(badge);
    return row;
  }

  function syncProviderFormFields() {
    if (!cfgAiProvider) return;
    const prov = cfgAiProvider.value || 'gemini';
    const snap = state.providerSnapshot || {};
    const providers = snap.providers || {};
    const info = providers[prov] || {};

    if (cfgApiKeyFieldWrap) cfgApiKeyFieldWrap.hidden = (prov === 'ollama');
    if (cfgBaseUrlFieldWrap) cfgBaseUrlFieldWrap.hidden = (prov === 'gemini');
    if (cfgAiApiKey) {
      cfgAiApiKey.value = '';
      cfgAiApiKey.type = 'password';
      if (btnToggleApiKeyVis) btnToggleApiKeyVis.textContent = 'Hiện';
    }

    if (cfgProviderKeyStatus) {
      cfgProviderKeyStatus.className = 'settings-inline-badge';
      if (prov === 'ollama') {
        cfgProviderKeyStatus.textContent = info.ready ? 'Ollama đang chạy cục bộ' : 'Ollama chưa bật';
        cfgProviderKeyStatus.classList.add(info.ready ? 'is-ok' : 'is-warn');
      } else if (info.ready) {
        cfgProviderKeyStatus.textContent = 'Đã lưu khóa: ' + (info.masked_key || 'Hợp lệ');
        cfgProviderKeyStatus.classList.add('is-ok');
      } else if (info.configured && info.local_down) {
        cfgProviderKeyStatus.textContent = 'Dịch vụ cục bộ chưa bật';
        cfgProviderKeyStatus.classList.add('is-warn');
      } else {
        cfgProviderKeyStatus.textContent = 'Chưa cấu hình API Key';
        cfgProviderKeyStatus.classList.add('is-off');
      }
    }

    if (cfgDefaultModel) {
      const defM = prov === 'gemini' ? (info.model || 'gemini-3.5-flash-lite') : (prov === 'openai' ? (info.model || 'gpt-4o-mini') : (info.model || 'qwen2.5:3b'));
      setSelectOrCustomValue(cfgDefaultModelSelect, cfgDefaultModel, defM);
    }
    if (cfgAiBaseUrl) {
      const bUrl = prov === 'openai' ? (info.base_url || 'https://api.openai.com/v1') : (prov === 'ollama' ? (info.base_url || 'http://127.0.0.1:11434') : '');
      if (bUrl) setSelectOrCustomValue(cfgAiBaseUrlSelect, cfgAiBaseUrl, bUrl);
    }
    if (cfgVisionModel) {
      const gemInfo = providers.gemini || {};
      setSelectOrCustomValue(cfgVisionModelSelect, cfgVisionModel, gemInfo.vision_model || info.model || 'gemini-3-flash-preview');
    }
    if (cfgThinkingLevel && providers.gemini && providers.gemini.thinking_level) {
      cfgThinkingLevel.value = String(providers.gemini.thinking_level);
    }
    if (cfgLocalFallbackModel && providers.ollama && providers.ollama.model) {
      setSelectOrCustomValue(cfgLocalFallbackModelSelect, cfgLocalFallbackModel, String(providers.ollama.model));
    }
    if (cfgDailyCloudLimit && snap.daily_cloud_llm_limit !== undefined) {
      setSelectEnsureOption(cfgDailyCloudLimit, snap.daily_cloud_llm_limit);
    }
    if (cfgFailoverOrder && Array.isArray(snap.failover_order) && snap.failover_order.length) {
      const foStr = snap.failover_order.join(',');
      cfgFailoverOrder.value = foStr;
      if (cfgFailoverPreset) {
        const matched = Array.from(cfgFailoverPreset.options).some(function (o) { return o.value === foStr; });
        cfgFailoverPreset.value = matched ? foStr : 'custom';
        cfgFailoverOrder.hidden = matched;
      }
    }
  }

  function updatePersonaPreview() {
    if (!personaPreviewBox) return;
    const nm = (cfgPersonaName && cfgPersonaName.value.trim()) || 'Lumi';
    const pr = (cfgPersonaPronouns && cfgPersonaPronouns.value.trim()) || 'Mình – Bạn';
    const rl = (cfgPersonaRole && cfgPersonaRole.value.trim()) || 'Trợ lý Robot AI';
    const stOpt = cfgPersonaStyle && cfgPersonaStyle.options[cfgPersonaStyle.selectedIndex];
    const stText = stOpt ? stOpt.textContent : 'Tự thích ứng';
    personaPreviewBox.textContent = nm + ' · Xưng hô: ' + pr + ' · ' + stText + ' — ' + rl;
  }

  function applyTuningValuesToForm(tuning, skipAudioOverride) {
    if (!tuning || typeof tuning !== 'object') return;
    if (tuning.ai_persona_style) {
      const incomingPersona = String(tuning.ai_persona_style);
      // Giữ nguyên nhân cách giọng Ngọc Huyền đồng nhất nếu đang khóa giọng Ngọc Huyền mà máy chủ trả về 'adaptive' chung
      if (incomingPersona === 'adaptive' && String(state.ttsVoiceStyle || '').indexOf('ngoc_huyen') === 0) {
        state.personaStyle = 'ngoc_huyen';
      } else {
        state.personaStyle = incomingPersona;
      }
      if (cfgPersonaStyle) cfgPersonaStyle.value = state.personaStyle;
    }
    if (tuning.ai_persona_name) setSelectOrCustomValue(cfgPersonaNameSelect, cfgPersonaName, String(tuning.ai_persona_name));
    if (tuning.ai_persona_role) setSelectOrCustomValue(cfgPersonaRoleSelect, cfgPersonaRole, String(tuning.ai_persona_role));
    if (cfgPersonaTraits && tuning.ai_persona_traits) {
      cfgPersonaTraits.value = String(tuning.ai_persona_traits);
      syncTraitChipsFromTextarea();
    }
    if (tuning.ai_persona_pronouns) setSelectOrCustomValue(cfgPersonaPronounsSelect, cfgPersonaPronouns, String(tuning.ai_persona_pronouns));
    if (cfgKbThreshold && tuning.kb_match_threshold !== undefined) cfgKbThreshold.value = String(tuning.kb_match_threshold);
    if (cfgHistoryTurns && tuning.history_context_turns !== undefined) setSelectEnsureOption(cfgHistoryTurns, tuning.history_context_turns);
    if (tuning.startup_listen_mode) {
      state.tuningListenMode = String(tuning.startup_listen_mode);
      if (cfgListenMode) cfgListenMode.value = state.tuningListenMode;
    }
    if (Array.isArray(tuning.wake_words) && tuning.wake_words.length) {
      state.tuningWakeWords = tuning.wake_words.map(function (w) { return String(w); });
    }
    if (tuning.followup_window_sec !== undefined) state.tuningFollowupSec = Number(tuning.followup_window_sec) || 25;
    if (tuning.utterance_debounce_ms !== undefined) state.liveUtteranceDebounceMs = Number(tuning.utterance_debounce_ms) || 650;
    if (tuning.echo_cooldown_ms !== undefined) state.liveEchoCooldownMs = Number(tuning.echo_cooldown_ms) || 450;
    if (tuning.echo_similarity_pct !== undefined) state.liveEchoSimilarityPct = Number(tuning.echo_similarity_pct) || 70;
    if (tuning.filler_audio_delay_ms !== undefined) state.liveFillerDelayMs = Number(tuning.filler_audio_delay_ms) || 1200;
    if (tuning.mic_rms_threshold_db !== undefined) state.tuningMicRmsDb = Number(tuning.mic_rms_threshold_db) || -38;
    if (tuning.mic_auto_gain_control !== undefined) state.tuningMicAgc = Boolean(tuning.mic_auto_gain_control);
    if (tuning.require_wake_word_during_music !== undefined) state.tuningWakeDuringMusic = Boolean(tuning.require_wake_word_during_music);

    if (!skipAudioOverride && cfgTtsRate && tuning.tts_speaking_rate !== undefined) {
      const rateNum = Number(tuning.tts_speaking_rate) || 1.0;
      cfgTtsRate.value = String(rateNum);
      state.ttsRate = rateNum;
      if (cfgTtsRateVal) cfgTtsRateVal.textContent = rateNum.toFixed(2) + '×';
      if (qsTtsRate) qsTtsRate.value = String(rateNum);
      if (qsTtsRateVal) qsTtsRateVal.textContent = rateNum.toFixed(2) + '×';
    }
    if (!skipAudioOverride && cfgTtsVolume && tuning.tts_volume_pct !== undefined) {
      const volNum = Math.round(Number(tuning.tts_volume_pct));
      cfgTtsVolume.value = String(volNum);
      state.ttsVolumePct = volNum;
      if (cfgTtsVolumeVal) cfgTtsVolumeVal.textContent = volNum + '%';
    }
    if (tuning.music_guard_enabled !== undefined) {
      state.tuningMusicGuard = Boolean(tuning.music_guard_enabled);
      if (cfgMusicGuard) cfgMusicGuard.checked = state.tuningMusicGuard;
    }
    if (tuning.privacy_reset_sec !== undefined) {
      state.privacyResetSec = Number(tuning.privacy_reset_sec) || 180;
      if (cfgPrivacySec) setSelectEnsureOption(cfgPrivacySec, state.privacyResetSec);
    }
    updatePersonaPreview();
  }

  function populateVoiceStyleOptions() {
    if (!cfgTtsVoiceStyle) return;
    const lang = (cfgTtsLang && cfgTtsLang.value) || state.lang || 'vi';
    const gender = (cfgTtsGender && cfgTtsGender.value) || state.ttsGender || 'nu';
    const prov = (cfgTtsProvider && cfgTtsProvider.value) || state.ttsProvider || 'gemini_tts';
    const targetEng = prov === 'edge_neural' ? 'edge' : prov;
    const list = (state.voicesCatalog && state.voicesCatalog[lang]) || [];
    const byEngine = list.filter(function (v) { return (v.engine || 'edge') === targetEng; });
    const byEngineGender = byEngine.filter(function (v) { return !gender || v.gender === gender; });
    const items = byEngineGender.length ? byEngineGender : (byEngine.length ? byEngine : list.filter(function (v) { return !gender || v.gender === gender; }));

    const currentVal = state.ttsVoiceStyle || cfgTtsVoiceStyle.value || '';
    cfgTtsVoiceStyle.replaceChildren();
    const autoOpt = document.createElement('option');
    autoOpt.value = '';
    autoOpt.textContent = 'Tự động theo nhà cung cấp (' + (gender === 'nam' ? 'Nam' : 'Nữ') + ')';
    cfgTtsVoiceStyle.appendChild(autoOpt);

    items.forEach(function (v) {
      const opt = document.createElement('option');
      opt.value = v.style || v.id || '';
      opt.textContent = v.label || v.name || opt.value;
      cfgTtsVoiceStyle.appendChild(opt);
    });
    if (currentVal && Array.from(cfgTtsVoiceStyle.options).some(function (o) { return o.value === currentVal; })) {
      cfgTtsVoiceStyle.value = currentVal;
    } else if (items.length && byEngine.length) {
      cfgTtsVoiceStyle.value = items[0].style || items[0].id || '';
    } else {
      cfgTtsVoiceStyle.value = '';
    }
  }

  function syncTtsProviderKeyRow() {
    if (!cfgTtsProvider) return;
    const p = cfgTtsProvider.value || 'gemini_tts';
    const keyMeta = TTS_KEY_ENV_MAP[p];
    const snap = state.providerSnapshot || {};
    const providers = snap.providers || {};
    const voiceExt = providers.voice_extended || {};

    if (cfgTtsApiKeyRow) cfgTtsApiKeyRow.hidden = !keyMeta;
    if (cfgTtsApiKeyLabel && keyMeta) cfgTtsApiKeyLabel.textContent = keyMeta.label;
    if (cfgTtsApiKey) cfgTtsApiKey.value = '';

    if (cfgTtsKeyBadge) {
      cfgTtsKeyBadge.className = 'settings-inline-badge';
      if (p === 'ngoc_huyen_neural') {
        cfgTtsKeyBadge.textContent = 'DSP Formant 252.9Hz · Siêu tốc · Không giới hạn';
        cfgTtsKeyBadge.classList.add('is-ok');
      } else if (p === 'gemini_tts') {
        const ready = Boolean((providers.gemini && providers.gemini.ready) || voiceExt.gemini_tts_ready);
        cfgTtsKeyBadge.textContent = ready ? 'Dùng chung Gemini Key · Sẵn sàng' : 'Chưa có Gemini Key (tự dự phòng Edge)';
        cfgTtsKeyBadge.classList.add(ready ? 'is-ok' : 'is-warn');
      } else if (p === 'openai_tts') {
        const ready = Boolean((providers.openai && providers.openai.ready) || voiceExt.openai_tts_ready);
        cfgTtsKeyBadge.textContent = ready ? 'Dùng chung OpenAI Key · Sẵn sàng' : 'Chưa có OpenAI Key (tự dự phòng Edge)';
        cfgTtsKeyBadge.classList.add(ready ? 'is-ok' : 'is-warn');
      } else if (keyMeta) {
        const hasK = Boolean(voiceExt[keyMeta.flag]);
        const masked = voiceExt[keyMeta.masked] || '';
        cfgTtsKeyBadge.textContent = hasK ? ('Đã lưu khóa' + (masked ? ': ' + masked : '')) : 'Cần nhập API Key (tự dự phòng Edge)';
        cfgTtsKeyBadge.classList.add(hasK ? 'is-ok' : 'is-warn');
      } else if (p === 'browser_native') {
        cfgTtsKeyBadge.textContent = 'Trình duyệt cục bộ · Ngoại tuyến';
        cfgTtsKeyBadge.classList.add('is-ok');
      } else {
        cfgTtsKeyBadge.textContent = 'Miễn phí · Sẵn sàng';
        cfgTtsKeyBadge.classList.add('is-ok');
      }
    }
  }

  function stopTtsPreview() {
    if (state.previewAudioEl) {
      try { state.previewAudioEl.pause(); state.previewAudioEl.src = ''; } catch (_e) {}
      state.previewAudioEl = null;
    }
    if ('speechSynthesis' in window) {
      try { window.speechSynthesis.cancel(); } catch (_e) {}
    }
    if (btnStopPreviewTts) btnStopPreviewTts.hidden = true;
    if (ttsPreviewStatus) {
      ttsPreviewStatus.textContent = 'Đã dừng phát mẫu.';
      ttsPreviewStatus.hidden = false;
    }
  }

  function runTtsPreview() {
    stopTtsPreview();
    const lang = (cfgTtsLang && cfgTtsLang.value) || 'vi';
    const gender = (cfgTtsGender && cfgTtsGender.value) || 'nu';
    const style = (cfgTtsVoiceStyle && cfgTtsVoiceStyle.value) || '';
    const provider = (cfgTtsProvider && cfgTtsProvider.value) || 'gemini_tts';
    const rate = Math.max(0.75, Math.min(1.35, Number(cfgTtsRate ? cfgTtsRate.value : 1.0) || 1.0));
    const pitch = Math.round(Number(cfgTtsPitch ? cfgTtsPitch.value : 0) || 0);
    const vol = Math.max(0, Math.min(100, Number(cfgTtsVolume ? cfgTtsVolume.value : 95)));
    const text = ((cfgTtsPreviewText && cfgTtsPreviewText.value.trim()) ||
      'Xin chào, mình là Robot Lumi. Giọng nói hiện tại đã sẵn sàng trò chuyện cùng bạn.').slice(0, 260);

    if (ttsPreviewStatus) {
      ttsPreviewStatus.textContent = 'Đang tổng hợp và phát mẫu giọng nói...';
      ttsPreviewStatus.hidden = false;
    }
    if (btnStopPreviewTts) btnStopPreviewTts.hidden = false;

    function browserSpeakPreview() {
      if ('speechSynthesis' in window) {
        try {
          const u = new SpeechSynthesisUtterance(text);
          u.lang = getBcp47(lang);
          u.rate = rate;
          u.pitch = Math.max(0.6, Math.min(1.4, 1.0 + pitch * 0.03));
          u.volume = vol / 100;
          u.onend = function () {
            if (btnStopPreviewTts) btnStopPreviewTts.hidden = true;
            if (ttsPreviewStatus) ttsPreviewStatus.textContent = 'Đã phát xong mẫu giọng trình duyệt.';
          };
          u.onerror = function () {
            if (btnStopPreviewTts) btnStopPreviewTts.hidden = true;
            if (ttsPreviewStatus) ttsPreviewStatus.textContent = 'Không thể phát mẫu giọng trên thiết bị này.';
          };
          window.speechSynthesis.cancel();
          window.speechSynthesis.speak(u);
          return;
        } catch (_e) {}
      }
      if (btnStopPreviewTts) btnStopPreviewTts.hidden = true;
      if (ttsPreviewStatus) ttsPreviewStatus.textContent = 'Trình duyệt không hỗ trợ phát giọng nói.';
    }

    if (provider === 'browser_native') {
      browserSpeakPreview();
      return;
    }

    const pitchParam = (pitch >= 0 ? '+' : '') + pitch + 'Hz';
    const engineParam = provider || 'auto';
    let url = '/api/tts?lang=' + encodeURIComponent(lang) +
      '&gender=' + encodeURIComponent(gender) +
      '&engine=' + encodeURIComponent(engineParam) +
      '&rate=' + encodeURIComponent(String(rate)) +
      '&pitch=' + encodeURIComponent(pitchParam) +
      '&text=' + encodeURIComponent(text);
    if (style) url += '&style=' + encodeURIComponent(style);

    const audio = new Audio(url);
    audio.playbackRate = 1.0;
    audio.volume = vol / 100;
    applyAudioOutputSink(audio);
    state.previewAudioEl = audio;
    audio.onended = function () {
      if (state.previewAudioEl === audio) state.previewAudioEl = null;
      if (btnStopPreviewTts) btnStopPreviewTts.hidden = true;
      if (ttsPreviewStatus) ttsPreviewStatus.textContent = 'Đã phát xong mẫu giọng (' + rate.toFixed(2) + '× · ' + pitchParam + ' · ' + vol + '%).';
    };
    audio.onerror = function () {
      if (state.previewAudioEl === audio) state.previewAudioEl = null;
      browserSpeakPreview();
    };
    const p = audio.play();
    if (p && typeof p.catch === 'function') {
      p.catch(function () {
        if (state.previewAudioEl === audio) state.previewAudioEl = null;
        browserSpeakPreview();
      });
    }
  }

  async function loadOverviewAndProviders() {
    try {
      const [provRes, offRes, healthRes, ragRes] = await Promise.all([
        fetch('/api/admin/providers', { headers: studioApiHeaders() }).then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; }),
        fetch('/api/system/offline_status', { headers: studioApiHeaders() }).then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; }),
        fetch('/api/health', { headers: studioApiHeaders() }).then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; }),
        fetch('/api/rag/stats', { headers: studioApiHeaders() }).then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; })
      ]);

      if (provRes && provRes.providers) {
        state.providerSnapshot = provRes;
        const active = provRes.active_status || {};
        if (cfgAiProvider && active.provider && (active.provider === 'gemini' || active.provider === 'openai' || active.provider === 'ollama')) {
          cfgAiProvider.value = active.provider;
        }
        syncProviderFormFields();
        syncTtsProviderKeyRow();

        if (ovStatusVal) {
          ovStatusVal.className = 'settings-kpi-val';
          if (active.ready) {
            ovStatusVal.textContent = 'Đang hoạt động';
            ovStatusVal.classList.add('is-ok');
          } else {
            ovStatusVal.textContent = 'Chế độ cục bộ';
            ovStatusVal.classList.add('is-warn');
          }
        }
        if (ovStatusSub) ovStatusSub.textContent = active.detail || 'Đã sẵn sàng xử lý hội thoại';

        if (ovModelVal) ovModelVal.textContent = active.model || 'Offline Rules + KB';
        if (ovModelSub) {
          const provNameMap = { gemini: 'Google Gemini', openai: 'OpenAI / 9Router', ollama: 'Ollama cục bộ' };
          const foText = Array.isArray(provRes.failover_order) ? provRes.failover_order.join(' → ') : 'kb → gemini';
          ovModelSub.textContent = (provNameMap[active.provider] || 'Nội bộ') + ' · ' + foText;
        }

        const isOnline = offRes.online !== false && !offRes.offline_mode;
        const budget = provRes.cloud_budget || {};
        const used = budget.cloud_llm_calls !== undefined ? budget.cloud_llm_calls : 0;
        const limit = provRes.daily_cloud_llm_limit !== undefined ? provRes.daily_cloud_llm_limit : 500;
        const uptimeStr = healthRes.uptime_s !== undefined ? formatUptimeShort(healthRes.uptime_s) : '—';
        if (ovConnVal) {
          ovConnVal.className = 'settings-kpi-val';
          ovConnVal.textContent = isOnline ? 'Trực tuyến' : 'Ngoại tuyến';
          ovConnVal.classList.add(isOnline ? 'is-ok' : 'is-warn');
        }
        if (ovConnSub) ovConnSub.textContent = 'Cloud: ' + used + '/' + limit + ' lượt · Chạy ' + uptimeStr;

        if (ovConnList) {
          ovConnList.replaceChildren();
          const pr = provRes.providers || {};
          const gem = pr.gemini || {};
          const oai = pr.openai || {};
          const oll = pr.ollama || {};
          const ragSt = ragRes.stats || {};

          ovConnList.appendChild(renderConnStatusRow(
            'Google Gemini Cloud',
            (gem.model || 'gemini-3.5-flash-lite') + (gem.masked_key ? ' · ' + gem.masked_key : ''),
            gem.ready ? 'Sẵn sàng' : 'Chưa có khóa',
            gem.ready ? 'is-ok' : 'is-off'
          ));
          ovConnList.appendChild(renderConnStatusRow(
            'OpenAI / 9Router / DeepSeek',
            (oai.model || 'gpt-4o-mini') + ' · ' + (oai.base_url || 'api.openai.com'),
            oai.ready ? 'Sẵn sàng' : (oai.local_down ? 'Chưa bật local' : 'Chưa cấu hình'),
            oai.ready ? 'is-ok' : (oai.local_down ? 'is-warn' : 'is-off')
          ));
          ovConnList.appendChild(renderConnStatusRow(
            'Ollama Local (Ngoại tuyến)',
            (oll.model || 'qwen2.5:3b') + ' · ' + (oll.base_url || '127.0.0.1:11434'),
            oll.ready ? 'Đang chạy' : 'Ngoại tuyến',
            oll.ready ? 'is-ok' : 'is-warn'
          ));
          ovConnList.appendChild(renderConnStatusRow(
            'Vector Database & Embedding (RAG)',
            (ragSt.embedding_model || 'gemini-embedding-001') + ' · ' + (ragSt.indexed_vectors || 0) + ' vector / ' + (ragSt.total_chunks || 0) + ' đoạn',
            ragSt.qdrant_active ? ('Qdrant (' + (ragSt.qdrant_mode || 'local') + ')') : 'BM25 + SQLite',
            ragSt.qdrant_active ? 'is-ok' : 'is-warn'
          ));
        }
      }
      if (ragRes && ragRes.stats) {
        renderRagStatsAndDocs(ragRes.stats, ragRes.documents || []);
      }
    } catch (_e) {
      if (ovStatusVal) ovStatusVal.textContent = 'Không thể tải trạng thái';
    }
  }

  async function testSelectedProvider() {
    if (!providerTestResult || !cfgAiProvider) return;
    const provider = cfgAiProvider.value || 'gemini';
    const apiKey = cfgAiApiKey ? cfgAiApiKey.value.trim() : '';
    const model = cfgDefaultModel ? cfgDefaultModel.value.trim() : '';
    const baseUrl = cfgAiBaseUrl ? cfgAiBaseUrl.value.trim() : '';

    providerTestResult.hidden = false;
    providerTestResult.textContent = 'Đang kiểm tra kết nối tới ' + provider + '...';
    try {
      const resp = await fetch('/api/admin/providers/test', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ provider: provider, api_key: apiKey, model: model, base_url: baseUrl })
      });
      const json = await resp.json().catch(function () { return {}; });
      const ms = json.latency_ms !== undefined ? Math.round(json.latency_ms) + ' ms' : '';
      const prefix = json.ok ? 'Kết nối thành công' : 'Kiểm tra chưa đạt';
      providerTestResult.textContent = prefix + (ms ? ' (' + ms + ')' : '') + ': ' + (json.detail || (json.error && json.error.message) || 'Không rõ chi tiết.');
    } catch (_e) {
      providerTestResult.textContent = 'Không thể gọi API kiểm tra kết nối nhà cung cấp.';
    }
  }

  async function saveProvidersConfig() {
    if (!cfgAiProvider) return;
    const prov = cfgAiProvider.value || 'gemini';
    const updates = {};
    const apiKey = cfgAiApiKey ? cfgAiApiKey.value.trim() : '';
    const model = cfgDefaultModel ? cfgDefaultModel.value.trim() : '';
    const baseUrl = cfgAiBaseUrl ? cfgAiBaseUrl.value.trim() : '';
    const visionModel = cfgVisionModel ? cfgVisionModel.value.trim() : '';
    const thinking = cfgThinkingLevel ? cfgThinkingLevel.value : 'high';
    const localModel = cfgLocalFallbackModel ? cfgLocalFallbackModel.value.trim() : '';
    const failoverOrder = cfgFailoverOrder ? cfgFailoverOrder.value.trim() : '';
    const dailyLimit = cfgDailyCloudLimit ? Number(cfgDailyCloudLimit.value) : 500;

    if (prov === 'gemini') {
      if (apiKey) updates.GEMINI_API_KEY = apiKey;
      if (model) updates.GEMINI_MODEL = model;
      if (visionModel) updates.GEMINI_VISION_MODEL = visionModel;
      if (thinking) updates.GEMINI_THINKING_LEVEL = thinking;
    } else if (prov === 'openai') {
      if (apiKey) updates.OPENAI_API_KEY = apiKey;
      if (model) updates.LLM_MODEL = model;
      if (baseUrl) updates.OPENAI_BASE_URL = baseUrl;
      if (visionModel) updates.LLM_VISION_MODEL = visionModel;
    } else if (prov === 'ollama') {
      if (baseUrl) updates.LOCAL_LLM_URL = baseUrl;
      if (model) updates.LOCAL_LLM_MODEL = model;
    }
    if (localModel && prov !== 'ollama') updates.LOCAL_LLM_MODEL = localModel;

    try {
      const resp = await fetch('/api/admin/providers', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({
          updates: updates,
          failover_order: failoverOrder || undefined,
          daily_limit: Number.isFinite(dailyLimit) ? dailyLimit : 500
        })
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        showToast((json.error && json.error.message) || 'Không thể lưu cấu hình nhà cung cấp AI.');
        return;
      }
      state.providerSnapshot = json;
      syncProviderFormFields();
      loadOverviewAndProviders();
      showToast('Đã lưu nhà cung cấp AI, API Key và phân bổ model.');
    } catch (_e) {
      showToast('Lỗi kết nối khi lưu cấu hình nhà cung cấp AI.');
    }
  }

  async function loadVoiceAndAudioConfig() {
    try {
      const [voicesRes, profRes] = await Promise.all([
        fetch('/api/voices').then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; }),
        fetch('/api/audio/profile').then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; })
      ]);
      if (voicesRes && (voicesRes.voices_by_lang || voicesRes.voices)) {
        state.voicesCatalog = voicesRes.voices_by_lang || voicesRes.voices || {};
      }
      const ap = (profRes && profRes.audio_profile) || {};
      const hasCustomUserVoice = Boolean(state.ttsVoiceStyle && state.ttsProvider && state.ttsProvider !== 'auto');
      if (cfgTtsProvider) {
        const prov = hasCustomUserVoice
          ? state.ttsProvider
          : ((ap.tts_engine && ap.tts_engine.provider) || state.ttsProvider || 'gemini_tts');
        cfgTtsProvider.value = prov;
        state.ttsProvider = prov;
        if (!hasCustomUserVoice && ap.tts_engine && ap.tts_engine.voice_style) {
          state.ttsVoiceStyle = String(ap.tts_engine.voice_style);
        }
        syncTtsProviderKeyRow();
      }
      if (cfgTtsLang) cfgTtsLang.value = state.lang || 'vi';
      if (cfgTtsGender) {
        const g = hasCustomUserVoice
          ? (state.ttsGender || 'nu')
          : (ap.default_gender === 'male' || ap.default_gender === 'nam' ? 'nam' : (ap.default_gender === 'female' || ap.default_gender === 'nu' ? 'nu' : state.ttsGender || 'nu'));
        cfgTtsGender.value = g;
        state.ttsGender = g;
      }
      if (!hasCustomUserVoice && ap.styles && ap.styles.qa && ap.styles.qa.pitch_hz !== undefined) {
        const pHz = Math.max(-10, Math.min(10, Math.round(Number(ap.styles.qa.pitch_hz) || 0)));
        state.ttsPitchHz = pHz;
        if (cfgTtsPitch) cfgTtsPitch.value = String(pHz);
        if (cfgTtsPitchVal) cfgTtsPitchVal.textContent = (pHz > 0 ? '+' : '') + pHz + ' Hz';
      }
      populateVoiceStyleOptions();
    } catch (_e) {}
  }

  function renderRagStatsAndDocs(stats, docs) {
    if (stats) {
      if (ragVectorDbVal) {
        ragVectorDbVal.className = 'settings-kpi-val ' + (stats.qdrant_active ? 'is-ok' : 'is-warn');
        ragVectorDbVal.textContent = stats.qdrant_active ? 'Qdrant Hoạt động' : 'SQLite + BM25';
      }
      if (ragVectorDbSub) {
        ragVectorDbSub.textContent = (stats.qdrant_collection || 'lumi_knowledge_v1') + ' · ' + (stats.qdrant_mode || 'local');
      }
      if (ragEmbedVal) ragEmbedVal.textContent = stats.embedding_model || 'gemini-embedding-001';
      if (ragEmbedSub) {
        ragEmbedSub.textContent = (stats.embedding_dim || 768) + ' chiều · ' + (stats.embedding_ready ? 'Vector sẵn sàng' : 'Dự phòng BM25');
      }
      if (ragCorpusVal) ragCorpusVal.textContent = (stats.total_chunks || 0) + ' đoạn';
      if (ragCorpusSub) {
        ragCorpusSub.textContent = (stats.custom_documents || 0) + ' tài liệu · ' + (stats.indexed_vectors || 0) + ' vector';
      }
    }

    if (ragDocList) {
      ragDocList.replaceChildren();
      const list = Array.isArray(docs) ? docs : [];
      if (!list.length) {
        const empty = document.createElement('div');
        empty.className = 'settings-hint-line';
        empty.textContent = 'Chưa có tài liệu tùy chỉnh nào được nạp thêm.';
        ragDocList.appendChild(empty);
      } else {
        list.slice(0, 12).forEach(function (doc) {
          const row = document.createElement('div');
          row.className = 'settings-doc-row';
          const main = document.createElement('div');
          main.className = 'settings-doc-main';
          const titleEl = document.createElement('div');
          titleEl.className = 'settings-doc-title';
          titleEl.textContent = doc.title || 'Tài liệu #' + doc.id;
          const metaEl = document.createElement('div');
          metaEl.className = 'settings-doc-meta';
          metaEl.textContent = (doc.lang || 'vi').toUpperCase() + ' · ' + (doc.category || 'custom_doc') + ' · ' + (doc.chunk_count || doc.chunks || 1) + ' đoạn';
          main.appendChild(titleEl);
          main.appendChild(metaEl);

          const delBtn = document.createElement('button');
          delBtn.type = 'button';
          delBtn.className = 'settings-mini-btn is-danger';
          delBtn.textContent = 'Xóa';
          delBtn.addEventListener('click', function () { deleteRagDocument(doc.id, doc.title); });

          row.appendChild(main);
          row.appendChild(delBtn);
          ragDocList.appendChild(row);
        });
      }
    }
  }

  function renderTrainingQaList(items) {
    if (!trainQaList) return;
    trainQaList.replaceChildren();
    const list = Array.isArray(items) ? items : [];
    if (!list.length) {
      const empty = document.createElement('div');
      empty.className = 'settings-hint-line';
      empty.textContent = 'Chưa có cặp câu hỏi – đáp án huấn luyện bổ sung.';
      trainQaList.appendChild(empty);
      return;
    }
    list.slice(0, 10).forEach(function (item) {
      const row = document.createElement('div');
      row.className = 'settings-doc-row';
      const main = document.createElement('div');
      main.className = 'settings-doc-main';
      const qEl = document.createElement('div');
      qEl.className = 'settings-doc-title';
      qEl.textContent = item.question_norm || item.question || 'Mẫu #' + item.id;
      const aEl = document.createElement('div');
      aEl.className = 'settings-doc-meta';
      aEl.textContent = (item.answer_text || item.answer || '').slice(0, 110);
      main.appendChild(qEl);
      main.appendChild(aEl);

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'settings-mini-btn is-danger';
      delBtn.textContent = 'Xóa';
      delBtn.addEventListener('click', function () { deleteTrainingQa(item.id); });

      row.appendChild(main);
      row.appendChild(delBtn);
      trainQaList.appendChild(row);
    });
  }

  async function loadRagAndTrainingData() {
    try {
      const [ragRes, trainRes] = await Promise.all([
        fetch('/api/rag/stats', { headers: studioApiHeaders() }).then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; }),
        fetch('/api/training/knowledge', { headers: studioApiHeaders() }).then(function (r) { return r.json().catch(function () { return {}; }); }).catch(function () { return {}; })
      ]);
      if (ragRes && ragRes.stats) {
        renderRagStatsAndDocs(ragRes.stats, ragRes.documents || []);
      }
      if (trainRes && Array.isArray(trainRes.items)) {
        renderTrainingQaList(trainRes.items);
      }
    } catch (_e) {}
  }

  async function runRagSemanticSearch() {
    if (!ragSearchQuery || !ragSearchResults) return;
    const q = ragSearchQuery.value.trim();
    if (!q) {
      showToast('Hãy nhập câu truy vấn tìm kiếm ngữ nghĩa.');
      return;
    }
    const alpha = ragSearchAlpha ? Number(ragSearchAlpha.value) : 0.6;
    ragSearchResults.hidden = false;
    ragSearchResults.replaceChildren();
    const loading = document.createElement('div');
    loading.className = 'settings-hint-line';
    loading.textContent = 'Đang tìm kiếm ngữ nghĩa (Hybrid Vector + BM25)...';
    ragSearchResults.appendChild(loading);

    try {
      const resp = await fetch('/api/rag/query', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ query: q, top_k: 4, alpha: alpha, lang: state.lang || 'vi' })
      });
      const json = await resp.json().catch(function () { return {}; });
      ragSearchResults.replaceChildren();
      const hits = Array.isArray(json.results) ? json.results : [];
      const meta = document.createElement('div');
      meta.className = 'settings-hint-line';
      meta.textContent = 'Tìm thấy ' + hits.length + ' đoạn khớp (' + (json.retrieval_ms !== undefined ? json.retrieval_ms : 0) + ' ms · ' + (json.vector_backend || 'hybrid') + ').';
      ragSearchResults.appendChild(meta);

      hits.forEach(function (hit) {
        const row = document.createElement('div');
        row.className = 'settings-rag-hit';
        const main = document.createElement('div');
        main.className = 'settings-rag-hit-main';
        const titleEl = document.createElement('div');
        titleEl.className = 'settings-doc-title';
        titleEl.textContent = (hit.citation ? hit.citation + ' ' : '') + (hit.title || hit.source || 'Tri thức');
        const snipEl = document.createElement('div');
        snipEl.className = 'settings-rag-snippet';
        snipEl.textContent = String(hit.content || hit.snippet || hit.text || '').slice(0, 150);
        main.appendChild(titleEl);
        main.appendChild(snipEl);

        const scoreBadge = document.createElement('span');
        scoreBadge.className = 'settings-conn-badge is-ok';
        const sc = hit.score !== undefined ? Number(hit.score) : 0;
        scoreBadge.textContent = sc.toFixed(3);
        row.appendChild(main);
        row.appendChild(scoreBadge);
        ragSearchResults.appendChild(row);
      });
    } catch (_e) {
      ragSearchResults.replaceChildren();
      const errEl = document.createElement('div');
      errEl.className = 'settings-hint-line';
      errEl.textContent = 'Không thể kết nối API tìm kiếm ngữ nghĩa RAG.';
      ragSearchResults.appendChild(errEl);
    }
  }

  async function ingestRagDocument() {
    const title = ragDocTitle ? ragDocTitle.value.trim() : '';
    const content = ragDocContent ? ragDocContent.value.trim() : '';
    const category = (ragDocCategory && ragDocCategory.value.trim()) || 'custom_doc';
    const lang = (ragDocLang && ragDocLang.value) || 'vi';
    if (!title || !content) {
      showToast('Vui lòng nhập đầy đủ tiêu đề và nội dung tài liệu.');
      return;
    }
    try {
      const resp = await fetch('/api/rag/ingest', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ title: title, content: content, category: category, lang: lang })
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        showToast((json.error && json.error.message) || 'Không thể nạp tài liệu vào RAG.');
        return;
      }
      if (ragDocTitle) ragDocTitle.value = '';
      if (ragDocContent) ragDocContent.value = '';
      loadRagAndTrainingData();
      showToast('Đã nạp tài liệu "' + title + '" vào Kho kiến thức RAG.');
    } catch (_e) {
      showToast('Lỗi kết nối khi nạp tài liệu RAG.');
    }
  }

  async function deleteRagDocument(docId, title) {
    try {
      const q = docId ? ('id=' + encodeURIComponent(docId)) : ('title=' + encodeURIComponent(title || ''));
      const resp = await fetch('/api/rag/documents?' + q, {
        method: 'DELETE',
        headers: studioApiHeaders()
      });
      if (resp.ok) {
        loadRagAndTrainingData();
        showToast('Đã xóa tài liệu khỏi Kho kiến thức RAG.');
      } else {
        showToast('Không thể xóa tài liệu RAG.');
      }
    } catch (_e) {
      showToast('Lỗi kết nối khi xóa tài liệu RAG.');
    }
  }

  async function reindexRagVectors() {
    try {
      showToast('Đang đồng bộ chỉ mục Vector Database...');
      const resp = await fetch('/api/rag/reindex', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ force: true })
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        showToast((json.error && json.error.message) || 'Không thể đồng bộ Vector Database.');
        return;
      }
      if (json.stats) renderRagStatsAndDocs(json.stats, null);
      loadRagAndTrainingData();
      showToast('Đã đồng bộ chỉ mục Vector RAG hoàn tất.');
    } catch (_e) {
      showToast('Lỗi kết nối khi đồng bộ Vector Database.');
    }
  }

  async function addTrainingQaItem() {
    const q = trainQuestionInput ? trainQuestionInput.value.trim() : '';
    const a = trainAnswerInput ? trainAnswerInput.value.trim() : '';
    if (!q || !a) {
      showToast('Vui lòng nhập đầy đủ câu hỏi mẫu và đáp án chuẩn.');
      return;
    }
    try {
      const resp = await fetch('/api/training/knowledge', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ question_norm: q, answer_text: a, lang: state.lang || 'vi', category: 'custom_qa' })
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        showToast((json.error && json.error.message) || 'Không thể lưu dữ liệu huấn luyện.');
        return;
      }
      if (trainQuestionInput) trainQuestionInput.value = '';
      if (trainAnswerInput) trainAnswerInput.value = '';
      loadRagAndTrainingData();
      showToast('Đã lưu mẫu dữ liệu huấn luyện bổ sung.');
    } catch (_e) {
      showToast('Lỗi kết nối khi lưu mẫu huấn luyện.');
    }
  }

  async function deleteTrainingQa(id) {
    try {
      const resp = await fetch('/api/training/knowledge?id=' + encodeURIComponent(id), {
        method: 'DELETE',
        headers: studioApiHeaders()
      });
      if (resp.ok) {
        loadRagAndTrainingData();
        showToast('Đã xóa mẫu dữ liệu huấn luyện.');
      } else {
        showToast('Không thể xóa mẫu dữ liệu huấn luyện.');
      }
    } catch (_e) {
      showToast('Lỗi kết nối khi xóa mẫu huấn luyện.');
    }
  }

  async function loadExtendedSettings() {
    try {
      const resp = await fetch('/api/config/tuning');
      const json = await resp.json().catch(function () { return {}; });
      if (resp.ok && json.tuning) {
        applyTuningValuesToForm(json.tuning);
      }
    } catch (_e) {}
    loadOverviewAndProviders();
    loadVoiceAndAudioConfig();
    loadRagAndTrainingData();
  }

  async function saveExtendedSettings(resetDefaults) {
    const rateVal = cfgTtsRate ? Number(cfgTtsRate.value) : 1.0;
    const pitchVal = cfgTtsPitch ? Math.round(Number(cfgTtsPitch.value) || 0) : 0;
    const volVal = cfgTtsVolume ? Math.round(Number(cfgTtsVolume.value)) : 95;
    const genderVal = cfgTtsGender ? cfgTtsGender.value : 'nu';
    const providerVal = cfgTtsProvider ? cfgTtsProvider.value : 'gemini_tts';
    const styleVal = cfgTtsVoiceStyle ? cfgTtsVoiceStyle.value : '';

    const payload = resetDefaults
      ? { reset_defaults: true }
      : {
          tuning: {
            ai_persona_style: cfgPersonaStyle ? cfgPersonaStyle.value : 'adaptive',
            ai_persona_name: (cfgPersonaName && cfgPersonaName.value.trim()) || 'Lumi',
            ai_persona_role: (cfgPersonaRole && cfgPersonaRole.value.trim()) || 'Trợ lý Robot AI thông minh và người đồng hành hội thoại',
            ai_persona_traits: (cfgPersonaTraits && cfgPersonaTraits.value.trim()) || 'Sắc sảo, tinh tế, thân thiện, giàu vốn sống',
            ai_persona_pronouns: (cfgPersonaPronouns && cfgPersonaPronouns.value.trim()) || 'Mình – Bạn',
            kb_match_threshold: cfgKbThreshold ? Number(cfgKbThreshold.value) : 0.85,
            history_context_turns: cfgHistoryTurns ? Number(cfgHistoryTurns.value) : 8,
            startup_listen_mode: cfgListenMode ? cfgListenMode.value : 'AUTO_FREE',
            tts_speaking_rate: rateVal,
            tts_volume_pct: volVal,
            music_guard_enabled: cfgMusicGuard ? Boolean(cfgMusicGuard.checked) : true,
            privacy_reset_sec: cfgPrivacySec ? Number(cfgPrivacySec.value) : 180
          }
        };
    try {
      const resp = await fetch('/api/config/tuning', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify(payload)
      });
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        showToast((json.error && json.error.message) || 'Không thể lưu cấu hình AI.');
        return;
      }
      if (json.tuning) applyTuningValuesToForm(json.tuning);

      if (!resetDefaults) {
        state.ttsRate = rateVal;
        state.ttsPitchHz = pitchVal;
        state.ttsVolumePct = volVal;
        state.ttsGender = genderVal;
        state.ttsProvider = providerVal;
        state.ttsVoiceStyle = styleVal;
        saveAudioPrefs();
        syncQuickSettingsUI();

        await fetch('/api/audio/profile', {
          method: 'POST',
          headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify({
            audio_profile: {
              default_gender: genderVal === 'nam' ? 'male' : 'female',
              tts_engine: { provider: providerVal, voice_style: styleVal },
              styles: { qa: { rate: rateVal, pitch_hz: pitchVal } }
            }
          })
        }).catch(function () {});

        const ttsKey = cfgTtsApiKey ? cfgTtsApiKey.value.trim() : '';
        const ttsKeyMeta = TTS_KEY_ENV_MAP[providerVal];
        if (ttsKey && ttsKeyMeta) {
          const kUpdates = {};
          kUpdates[ttsKeyMeta.env] = ttsKey;
          await fetch('/api/admin/providers', {
            method: 'POST',
            headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify({ updates: kUpdates })
          }).catch(function () {});
          if (cfgTtsApiKey) cfgTtsApiKey.value = '';
          loadOverviewAndProviders();
        }
      }
      showToast(resetDefaults ? 'Đã khôi phục cài đặt mặc định.' : 'Đã lưu cấu hình AI, Giọng nói, Nhân cách và RAG.');
    } catch (_e) {
      showToast('Lỗi kết nối khi lưu cấu hình AI.');
    }
  }

  async function runQuickDiagnostics() {
    if (!settingsDiagOutput) return;
    settingsDiagOutput.hidden = false;
    settingsDiagOutput.textContent = 'Đang chạy tự kiểm thử nhanh backend...';
    try {
      const resp = await fetch('/api/diagnostics/self_test?fast=1');
      const json = await resp.json().catch(function () { return {}; });
      if (!resp.ok) {
        settingsDiagOutput.textContent = (json.error && json.error.message) || 'Không thể chạy chẩn đoán.';
        return;
      }
      const passed = json.checks_passed !== undefined ? json.checks_passed : 0;
      const total = json.checks_total !== undefined ? json.checks_total : 0;
      const suites = json.suites_passed !== undefined ? json.suites_passed : 0;
      const suitesTotal = json.suites_total !== undefined ? json.suites_total : 0;
      const ms = json.duration_ms !== undefined ? Math.round(json.duration_ms) : 0;
      const clientWarn = state.clientDiagLog.length;
      settingsDiagOutput.textContent = 'Kết quả Auto-QA: ' + suites + '/' + suitesTotal + ' nhóm, ' + passed + '/' + total + ' tiêu chí đạt (' + ms + ' ms) · Nhật ký UI: ' + clientWarn + ' cảnh báo.';
    } catch (err) {
      recordClientDiag('runQuickDiagnostics', err);
      settingsDiagOutput.textContent = 'Không thể kết nối API chẩn đoán hệ thống.';
    }
  }

  function selectSettingsTab(tabKey) {
    const targetKey = tabKey || 'overview';
    document.querySelectorAll('[data-settings-tab]').forEach(function (tabBtn) {
      const isMatch = tabBtn.getAttribute('data-settings-tab') === targetKey;
      tabBtn.classList.toggle('is-active', isMatch);
      tabBtn.setAttribute('aria-selected', String(isMatch));
    });
    document.querySelectorAll('[data-settings-panel]').forEach(function (panel) {
      panel.hidden = panel.getAttribute('data-settings-panel') !== targetKey;
    });
    if (targetKey === 'rag') loadRagAndTrainingData();
    else if (targetKey === 'overview' || targetKey === 'providers') loadOverviewAndProviders();
    else if (targetKey === 'tts') loadVoiceAndAudioConfig();
  }

  document.querySelectorAll('[data-settings-tab]').forEach(function (tabBtn) {
    tabBtn.addEventListener('click', function () {
      selectSettingsTab(tabBtn.getAttribute('data-settings-tab'));
    });
  });

  function setSettingsDrawerOpen(open) {
    if (!settingsDrawerBackdrop) return;
    const isOpen = Boolean(open);
    if (isOpen) setRobotDrawerOpen(false);
    else stopTtsPreview();
    settingsDrawerBackdrop.classList.toggle('is-open', isOpen);
    settingsDrawerBackdrop.setAttribute('aria-hidden', String(!isOpen));
    if (btnOpenSettings) btnOpenSettings.setAttribute('aria-expanded', String(isOpen));
    if (isOpen) loadExtendedSettings();
  }

  if (btnOpenSettings) {
    btnOpenSettings.addEventListener('click', function () {
      const willOpen = !settingsDrawerBackdrop.classList.contains('is-open');
      setSettingsDrawerOpen(willOpen);
    });
  }
  if (btnCloseSettingsDrawer) btnCloseSettingsDrawer.addEventListener('click', function () { setSettingsDrawerOpen(false); });
  if (settingsDrawerBackdrop) {
    settingsDrawerBackdrop.addEventListener('click', function (e) {
      if (e.target === settingsDrawerBackdrop) setSettingsDrawerOpen(false);
    });
  }
  if (btnRefreshOverview) btnRefreshOverview.addEventListener('click', loadOverviewAndProviders);
  if (cfgAiProvider) cfgAiProvider.addEventListener('change', syncProviderFormFields);
  if (btnToggleApiKeyVis && cfgAiApiKey) {
    btnToggleApiKeyVis.addEventListener('click', function () {
      const showing = cfgAiApiKey.type === 'text';
      cfgAiApiKey.type = showing ? 'password' : 'text';
      btnToggleApiKeyVis.textContent = showing ? 'Hiện' : 'Ẩn';
    });
  }
  if (cfgFailoverPreset && cfgFailoverOrder) {
    cfgFailoverPreset.addEventListener('change', function () {
      if (cfgFailoverPreset.value === 'custom') {
        cfgFailoverOrder.hidden = false;
        cfgFailoverOrder.focus();
      } else {
        cfgFailoverOrder.hidden = true;
        cfgFailoverOrder.value = cfgFailoverPreset.value;
      }
    });
    cfgFailoverOrder.addEventListener('input', function () {
      const v = cfgFailoverOrder.value.trim();
      const matched = Array.from(cfgFailoverPreset.options).some(function (o) { return o.value === v; });
      if (matched) cfgFailoverPreset.value = v;
    });
  }
  if (btnTestAiProvider) btnTestAiProvider.addEventListener('click', testSelectedProvider);
  if (btnSaveProviders) btnSaveProviders.addEventListener('click', saveProvidersConfig);

  if (cfgTtsProvider) {
    cfgTtsProvider.addEventListener('change', function () {
      state.ttsProvider = cfgTtsProvider.value || 'gemini_tts';
      state.ttsVoiceStyle = state.ttsProvider === 'ngoc_huyen_neural' ? 'ngoc_huyen' : '';
      syncTtsProviderKeyRow();
      populateVoiceStyleOptions();
      if (cfgTtsVoiceStyle && cfgTtsVoiceStyle.value) {
        state.ttsVoiceStyle = cfgTtsVoiceStyle.value;
      }
    });
  }
  if (cfgTtsLang) cfgTtsLang.addEventListener('change', populateVoiceStyleOptions);
  if (cfgTtsGender) cfgTtsGender.addEventListener('change', populateVoiceStyleOptions);
  if (cfgTtsVoiceStyle) {
    cfgTtsVoiceStyle.addEventListener('change', function () {
      state.ttsVoiceStyle = cfgTtsVoiceStyle.value || '';
    });
  }
  if (cfgTtsRate) {
    cfgTtsRate.addEventListener('input', function () {
      const v = Number(cfgTtsRate.value) || 1.0;
      state.ttsRate = v;
      if (cfgTtsRateVal) cfgTtsRateVal.textContent = v.toFixed(2) + '×';
      if (qsTtsRate) qsTtsRate.value = String(v);
      if (qsTtsRateVal) qsTtsRateVal.textContent = v.toFixed(2) + '×';
      if (state.voiceAudioEl) {
        const baked = Number(state.voiceAudioEl._bakedRate) || 1.0;
        state.voiceAudioEl.playbackRate = Math.max(0.65, Math.min(1.5, getEffectiveTtsRate() / baked));
      }
    });
  }
  if (cfgTtsPitch) {
    cfgTtsPitch.addEventListener('input', function () {
      const v = Math.round(Number(cfgTtsPitch.value) || 0);
      state.ttsPitchHz = v;
      if (cfgTtsPitchVal) cfgTtsPitchVal.textContent = (v > 0 ? '+' : '') + v + ' Hz';
    });
  }
  if (cfgTtsVolume) {
    cfgTtsVolume.addEventListener('input', function () {
      const v = Math.round(Number(cfgTtsVolume.value) || 0);
      state.ttsVolumePct = v;
      if (cfgTtsVolumeVal) cfgTtsVolumeVal.textContent = v + '%';
      if (state.voiceAudioEl) state.voiceAudioEl.volume = Math.max(0, Math.min(1, v / 100));
      if (state.voiceTtsGainNode) state.voiceTtsGainNode.gain.value = Math.max(0, Math.min(1, v / 100));
      duckStudioMedia(state.liveVoiceTurn === 'speaking');
    });
  }
  if (btnPreviewTts) btnPreviewTts.addEventListener('click', runTtsPreview);
  if (btnStopPreviewTts) btnStopPreviewTts.addEventListener('click', stopTtsPreview);

  [cfgPersonaName, cfgPersonaPronouns, cfgPersonaRole, cfgPersonaTraits, cfgPersonaStyle].forEach(function (el) {
    if (el) el.addEventListener('input', updatePersonaPreview);
    if (el) el.addEventListener('change', updatePersonaPreview);
  });
  if (cfgPersonaTraits) cfgPersonaTraits.addEventListener('input', syncTraitChipsFromTextarea);

  bindSelectWithCustomInput(cfgDefaultModelSelect, cfgDefaultModel);
  bindSelectWithCustomInput(cfgAiBaseUrlSelect, cfgAiBaseUrl);
  bindSelectWithCustomInput(cfgVisionModelSelect, cfgVisionModel);
  bindSelectWithCustomInput(cfgLocalFallbackModelSelect, cfgLocalFallbackModel);
  bindSelectWithCustomInput(cfgPersonaNameSelect, cfgPersonaName, updatePersonaPreview);
  bindSelectWithCustomInput(cfgPersonaPronounsSelect, cfgPersonaPronouns, updatePersonaPreview);
  bindSelectWithCustomInput(cfgPersonaRoleSelect, cfgPersonaRole, updatePersonaPreview);

  if (cfgProviderPresetSelect) {
    cfgProviderPresetSelect.addEventListener('change', function () {
      applyProviderPreset(cfgProviderPresetSelect.value);
    });
  }
  if (cfgTtsPresetSelect) {
    cfgTtsPresetSelect.addEventListener('change', function () {
      applyTtsPreset(cfgTtsPresetSelect.value);
    });
  }
  if (cfgTtsSampleSelect && cfgTtsPreviewText) {
    cfgTtsSampleSelect.addEventListener('change', function () {
      if (cfgTtsSampleSelect.value) cfgTtsPreviewText.value = cfgTtsSampleSelect.value;
    });
  }
  if (cfgPersonaPresetSelect) {
    cfgPersonaPresetSelect.addEventListener('change', function () {
      applyPersonaPreset(cfgPersonaPresetSelect.value);
    });
  }
  if (cfgRagPresetSelect) {
    cfgRagPresetSelect.addEventListener('change', function () {
      applyRagPreset(cfgRagPresetSelect.value);
    });
  }

  document.querySelectorAll('[data-rag-subtab]').forEach(function (tabBtn) {
    tabBtn.addEventListener('click', function () {
      const target = tabBtn.getAttribute('data-rag-subtab') || 'search';
      document.querySelectorAll('[data-rag-subtab]').forEach(function (b) {
        b.classList.toggle('is-selected', b === tabBtn);
      });
      document.querySelectorAll('[data-rag-pane]').forEach(function (pane) {
        pane.hidden = pane.getAttribute('data-rag-pane') !== target;
      });
    });
  });

  if (ragSearchAlpha) {
    ragSearchAlpha.addEventListener('input', function () {
      if (ragSearchAlphaVal) ragSearchAlphaVal.textContent = Number(ragSearchAlpha.value).toFixed(2);
    });
  }
  if (btnRefreshRag) btnRefreshRag.addEventListener('click', loadRagAndTrainingData);
  if (btnRagReindex) btnRagReindex.addEventListener('click', reindexRagVectors);
  if (btnRagSearch) btnRagSearch.addEventListener('click', runRagSemanticSearch);
  if (ragSearchQuery) {
    ragSearchQuery.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') {
        e.preventDefault();
        runRagSemanticSearch();
      }
    });
  }
  if (btnRagUploadFile && ragFileInput) {
    btnRagUploadFile.addEventListener('click', function () { ragFileInput.click(); });
    ragFileInput.addEventListener('change', function () {
      const file = ragFileInput.files && ragFileInput.files[0];
      if (!file) return;
      if (file.size > 512 * 1024) {
        showToast('Tệp văn bản quá lớn (tối đa 512 KB).');
        ragFileInput.value = '';
        return;
      }
      const reader = new FileReader();
      reader.onload = function () {
        if (ragDocTitle && !ragDocTitle.value.trim()) {
          ragDocTitle.value = file.name.replace(/\.[^.]+$/, '');
        }
        if (ragDocContent) ragDocContent.value = String(reader.result || '').slice(0, 12000);
        showToast('Đã đọc tệp "' + file.name + '" — bấm Nạp tài liệu vào RAG để lưu.');
      };
      reader.readAsText(file, 'utf-8');
    });
  }
  if (btnRagIngest) btnRagIngest.addEventListener('click', ingestRagDocument);
  if (btnAddTrainingQa) btnAddTrainingQa.addEventListener('click', addTrainingQaItem);

  if (btnSaveSettings) btnSaveSettings.addEventListener('click', function () { saveExtendedSettings(false); });
  if (btnResetSettings) btnResetSettings.addEventListener('click', function () { saveExtendedSettings(true); });
  if (btnRunQuickDiag) btnRunQuickDiag.addEventListener('click', runQuickDiagnostics);
  if (btnJumpRobotFromSettings) {
    btnJumpRobotFromSettings.addEventListener('click', function () {
      setSettingsDrawerOpen(false);
      setRobotDrawerOpen(true);
    });
  }

  // Ngăn kéo điều khiển Robot
  if (btnOpenRobotDrawer) btnOpenRobotDrawer.addEventListener('click', function () { setSettingsDrawerOpen(false); setRobotDrawerOpen(true); });
  if (btnCloseRobotDrawer) btnCloseRobotDrawer.addEventListener('click', function () { setRobotDrawerOpen(false); });
  if (robotDrawerBackdrop) {
    robotDrawerBackdrop.addEventListener('click', function (e) {
      if (e.target === robotDrawerBackdrop) setRobotDrawerOpen(false);
    });
  }

  document.querySelectorAll('[data-robot-move]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const cmd = btn.getAttribute('data-robot-move') || 'stop';
      sendRobotMoveCommand(cmd);
    });
  });

  if (btnFeedbackUp) btnFeedbackUp.addEventListener('click', function () { submitFeedbackRating(5, 'Đã ghi nhận đánh giá tích cực cho phiên hội thoại.'); });
  if (btnFeedbackDown) btnFeedbackDown.addEventListener('click', function () { submitFeedbackRating(2, 'Đã gửi báo cáo cần cải thiện chất lượng phản hồi.'); });
  if (btnRequestHandoff) btnRequestHandoff.addEventListener('click', requestStaffHandoff);

  document.addEventListener('keydown', function (e) {
    touchUserActivity();
    if (e.key === 'Escape') {
      if (historyConfirmBackdrop && !historyConfirmBackdrop.hidden) setClearAllConfirmOpen(false);
      else if (historyRowMenu && !historyRowMenu.hidden) closeHistoryRowMenu();
      else if (sidebarQuickSettingsPopover && !sidebarQuickSettingsPopover.hidden) setQuickSettingsOpen(false);
      else if (liveVoiceQuickForm && !liveVoiceQuickForm.hidden) {
        liveVoiceQuickForm.hidden = true;
        if (btnVoiceQuickTextToggle) btnVoiceQuickTextToggle.setAttribute('aria-pressed', 'false');
      }
      else if (state.liveVoiceOpen) closeLiveVoiceMode();
      else if (state.camPhase !== 'closed') closeDualCameraOverlay();
      else if (historyDrawerBackdrop && historyDrawerBackdrop.classList.contains('is-open')) setHistoryDrawerOpen(false);
      else if (settingsDrawerBackdrop && settingsDrawerBackdrop.classList.contains('is-open')) setSettingsDrawerOpen(false);
      else if (robotDrawerBackdrop && robotDrawerBackdrop.classList.contains('is-open')) setRobotDrawerOpen(false);
      else if (modePopover && !modePopover.hidden) modePopover.hidden = true;
      return;
    }

    if (state.liveVoiceOpen && !state.liveVoiceClosing && liveVoiceOverlay) {
      if (e.key === 'Tab') {
        const focusables = Array.from(
          liveVoiceOverlay.querySelectorAll('button:not([disabled]), select:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])')
        ).filter(function (el) {
          return !el.hidden && el.offsetParent !== null;
        });
        if (focusables.length > 0) {
          const first = focusables[0];
          const last = focusables[focusables.length - 1];
          if (e.shiftKey && (document.activeElement === first || !liveVoiceOverlay.contains(document.activeElement))) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && (document.activeElement === last || !liveVoiceOverlay.contains(document.activeElement))) {
            e.preventDefault();
            first.focus();
          }
        }
        return;
      }

      const activeTag = (document.activeElement && document.activeElement.tagName || '').toUpperCase();
      const isFormFocus = (activeTag === 'INPUT' || activeTag === 'TEXTAREA' || activeTag === 'SELECT');
      if (!isFormFocus && !e.ctrlKey && !e.metaKey && !e.altKey) {
        if (e.key === ' ' && activeTag !== 'BUTTON') {
          e.preventDefault();
          if (btnFloatingVoiceOrb) btnFloatingVoiceOrb.click();
        } else if (e.key === 'm' || e.key === 'M') {
          e.preventDefault();
          if (btnVoiceMicMute) btnVoiceMicMute.click();
        }
      }
    }
  });

  if (navigator.mediaDevices && typeof navigator.mediaDevices.addEventListener === 'function') {
    navigator.mediaDevices.addEventListener('devicechange', function () {
      refreshMicrophoneOptions();
      if (state.liveVoiceOpen) refreshLiveMicSelector(state.voiceAudioStream);
    });
  }

  window.addEventListener('storage', function (ev) {
    if (!ev) return;
    if (ev.key === HISTORY_STORAGE_KEY) {
      loadSessionsFromStorage();
      renderHistoryList();
    } else if (ev.key === AUDIO_PREFS_KEY) {
      loadAudioPrefs();
      syncQuickSettingsUI();
      if (btnVoiceSpeakerToggle) btnVoiceSpeakerToggle.setAttribute('aria-pressed', String(state.liveSpeakerOn));
    }
  });

  window.addEventListener('pagehide', function () {
    if (state.liveVoiceOpen || state.liveVoiceClosing) forceEmergencyCloseLiveVoice();
    if (state.isVoiceActive) stopInlineDictation();
    if (state.camPhase !== 'closed') stopDualWebcam();
    stopStudioMediaPlayback();
    if (state.realtimeClient) state.realtimeClient.stop();
  });

  document.addEventListener('visibilitychange', function () {
    if (!document.hidden && state.liveVoiceOpen && !state.liveVoiceClosing && !state.liveMicMuted) {
      ensureLiveAudioGraphReady();
      ensureLiveSpeechRecognitionRunning();
    }
  });

  window.addEventListener('resize', function () {
    resizeAllCanvases();
    if (state.livePipOpen && !state.livePipClosing) {
      applyLivePipGeometry({});
    }
  }, { passive: true });
  document.addEventListener('pointerdown', touchUserActivity, { passive: true });

  const STUDIO_UI_BUILD = 'v32';

  async function sendAutonomousHeartbeat() {
    try {
      const fsmState = state.isEstop
        ? 'ESTOP_LOCKED'
        : (state.liveVoiceOpen ? ('LIVE_' + String(state.liveVoiceTurn || 'listening').toUpperCase()) : (state.isGenerating ? 'CHAT_THINKING' : 'STUDIO_READY'));
      const hbResp = await fetch('/api/autonomous/heartbeat', {
        method: 'POST',
        headers: studioApiHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({
          fsm_state: fsmState,
          recovery_count: state.clientDiagLog.length,
          hardware_mute: Boolean(state.liveMicMuted)
        })
      });
      const hbJson = await hbResp.json().catch(function () { return null; });
      if (
        hbJson && hbJson.ui_build && hbJson.ui_build !== STUDIO_UI_BUILD &&
        !state.liveVoiceOpen && !state.isGenerating
      ) {
        try {
          if (sessionStorage.getItem('lumi_auto_reload_build') !== hbJson.ui_build) {
            sessionStorage.setItem('lumi_auto_reload_build', hbJson.ui_build);
            window.location.reload();
          }
        } catch (_e) {}
      }
    } catch (err) {
      recordClientDiag('sendAutonomousHeartbeat', err);
    }
  }

  async function syncRuntimeConfigOnBoot(hasStoredAudioPrefs) {
    sendAutonomousHeartbeat();
    try {
      const [tuningRes, profRes, statsRes] = await Promise.all([
        fetch('/api/config/tuning').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }),
        fetch('/api/audio/profile').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }),
        fetch('/api/system_stats').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })
      ]);

      if (tuningRes && tuningRes.tuning) {
        applyTuningValuesToForm(tuningRes.tuning, hasStoredAudioPrefs);
      }
      if (profRes && profRes.audio_profile) {
        const ap = profRes.audio_profile;
        if (!hasStoredAudioPrefs) {
          if (ap.tts_engine && ap.tts_engine.provider) state.ttsProvider = String(ap.tts_engine.provider);
          if (ap.tts_engine && ap.tts_engine.voice_style) state.ttsVoiceStyle = String(ap.tts_engine.voice_style);
          if (ap.default_gender === 'male' || ap.default_gender === 'nam') state.ttsGender = 'nam';
          else if (ap.default_gender === 'female' || ap.default_gender === 'nu') state.ttsGender = 'nu';
          if (ap.styles && ap.styles.qa && ap.styles.qa.pitch_hz !== undefined) {
            state.ttsPitchHz = Math.max(-10, Math.min(10, Math.round(Number(ap.styles.qa.pitch_hz) || 0)));
          }
        }
        syncQuickSettingsUI();
      }
      if (statsRes && (statsRes.estop_locked || statsRes.estop_triggered)) {
        applyRemoteEstopState(true);
      }
    } catch (err) {
      recordClientDiag('syncRuntimeConfigOnBoot', err);
    }
  }

  window.LumiStudioBridge = {
    openDualCamera: openDualCameraOverlay,
    closeDualCamera: closeDualCameraOverlay,
    openLiveVoice: function () { openLiveVoiceMode(lumiMiniOrbBtn); },
    closeLiveVoice: closeLiveVoiceMode,
    openLiveVisionPip: openLiveVisionPip,
    openLiveScreenShare: openLiveScreenSharePip,
    toggleLiveScreenShare: toggleLiveScreenSharePip,
    closeLiveVisionPip: closeLiveVisionPip,
    setLiveVoiceTurn: setLiveVoiceTurn,
    respondInLiveVoice: respondInLiveVoice,
    setHistoryOpen: setHistoryDrawerOpen,
    setSettingsOpen: setSettingsDrawerOpen,
    setRobotDrawerOpen: setRobotDrawerOpen,
    isDirectMediaVoiceCommand: isDirectMediaVoiceCommand,
    isLikelyActiveSongLyricEcho: isLikelyActiveSongLyricEcho,
    passesWakeWordGate: passesWakeWordGate,
    executeStudioAction: executeStudioAction,
    enqueueMedia: enqueueStudioMediaTrack,
    playNextMedia: playNextStudioMedia,
    sendText: function (txt) { return submitConversationMessage(txt, ''); },
    getState: function () {
      return {
        lang: state.lang,
        chatMode: state.chatMode,
        isGenerating: state.isGenerating,
        isEstop: state.isEstop,
        liveVoiceOpen: state.liveVoiceOpen,
        liveVoiceClosing: state.liveVoiceClosing,
        liveVoiceTurn: state.liveVoiceTurn,
        liveMicMuted: state.liveMicMuted,
        liveSpeakerOn: state.liveSpeakerOn,
        livePipOpen: state.livePipOpen,
        livePipMode: state.livePipMode,
        audioWorkletActive: state.liveAudioWorkletActive,
        mediaQueueLength: Array.isArray(state.mediaQueue) ? state.mediaQueue.length : 0,
        hasPreResolvedNext: Boolean(state.mediaPreResolvedNext && state.mediaPreResolvedNext._preResolvedTrack),
        mediaVolumeOverride: state.mediaVolumeOverride,
        camPhase: state.camPhase,
        sessionCount: state.sessions.length,
        clientDiagCount: state.clientDiagLog.length
      };
    }
  };

  // Khởi động Studio
  const hadSavedAudioPrefs = Boolean((function () {
    try { return localStorage.getItem(AUDIO_PREFS_KEY); } catch (_e) { return null; }
  })());
  loadAudioPrefs();
  syncQuickSettingsUI();
  syncLiveVoiceLocaleUI();
  renderKineticGreeting((LANG_COPY[state.lang] || LANG_COPY.vi).greeting);
  loadSessionsFromStorage();
  renderHistoryList();
  restoreActiveSessionOnBoot();
  resizeAllCanvases();
  initLightStudioDust();
  initRealtimeTelemetry();
  syncRuntimeConfigOnBoot(hadSavedAudioPrefs);
  refreshMicrophoneOptions();
  refreshLiveSpeakerSelector();
  if (navigator.mediaDevices && typeof navigator.mediaDevices.addEventListener === 'function') {
    navigator.mediaDevices.addEventListener('devicechange', function () {
      refreshMicrophoneOptions();
      refreshLiveSpeakerSelector();
      if (state.liveVoiceOpen && !state.liveVoiceClosing) {
        refreshLiveMicSelector(state.voiceAudioStream);
      }
    });
  }
  syncSystemStatusUI();
  syncSendButtonState();
  requestAnimationFrame(renderFrameLoop);

  const urlParams = new URLSearchParams(window.location.search);
  const urlMode = urlParams.get('mode');
  const urlTab = urlParams.get('tab');
  const isKioskMode = urlParams.get('kiosk') === '1';
  const isAutonomousMode = urlParams.get('autonomous') === '1' || isKioskMode;

  if (isAutonomousMode) {
    setInterval(sendAutonomousHeartbeat, 15000);
  }
  if (isKioskMode) {
    setInterval(function () {
      const limitSec = Math.max(30, Number(state.privacyResetSec) || 180);
      const idleSec = (Date.now() - state.lastInteractionAt) / 1000;
      const remain = limitSec - idleSec;
      if (remain <= 15 && remain > 0 && !state.privacyWarnShown && (state.sessions.length > 0 || state.liveVoiceOpen)) {
        state.privacyWarnShown = true;
        showToast('Phiên Kiosk sẽ tự động đặt lại bảo mật sau ' + Math.ceil(remain) + ' giây không tương tác.');
      } else if (remain <= 0 && (state.sessions.length > 0 || state.liveVoiceOpen)) {
        touchUserActivity();
        if (state.liveVoiceOpen || state.liveVoiceClosing) forceEmergencyCloseLiveVoice();
        stopStudioMediaPlayback();
        startFreshConversation(false);
        showToast('Đã tự động đặt lại phiên Kiosk để bảo vệ quyền riêng tư.');
      }
    }, 5000);
  }

  if (urlMode === 'camera') setTimeout(openDualCameraOverlay, 120);
  else if (urlMode === 'voice') setTimeout(function () { openLiveVoiceMode(lumiMiniOrbBtn); }, 120);
  else if (urlMode === 'history') setHistoryDrawerOpen(true);
  else if (urlMode === 'settings') {
    setSettingsDrawerOpen(true);
    if (urlTab) selectSettingsTab(urlTab);
  }
  else if (urlMode === 'robot') setRobotDrawerOpen(true);
})();

/* === LUMI LIVE AGENT ACTIVITY INDICATOR v32 (5 pha thoi gian thuc + the diff/xac nhan/hoan tac/canh bao khoi dong lai) === */
(function () {
  if (typeof document === 'undefined' || document.getElementById('lumiAgentLiveBanner')) return;
  const UI_TAG = (typeof STUDIO_UI_BUILD !== 'undefined' && STUDIO_UI_BUILD) ? STUDIO_UI_BUILD : 'v32';
  const FIVE_PHASES = [
    { index: 1, key: 'discover', label: '1. Phát hiện' },
    { index: 2, key: 'isolate', label: '2. Cô lập' },
    { index: 3, key: 'patch', label: '3. Vá' },
    { index: 4, key: 'verify', label: '4. Kiểm thử' },
    { index: 5, key: 'apply', label: '5. Áp dụng' }
  ];
  const style = document.createElement('style');
  style.textContent = [
    '#lumiAgentLiveBanner {',
    '  position: fixed; bottom: 16px; right: 16px;',
    '  z-index: 99999; display: flex; flex-direction: column; gap: 6px;',
    '  padding: 9px 14px; border-radius: 14px;',
    '  background: rgba(13, 18, 32, 0.94); backdrop-filter: blur(10px);',
    '  border: 1px solid rgba(148, 163, 184, 0.35);',
    '  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.5);',
    '  color: #cbd5e1; font-family: Inter, system-ui, -apple-system, sans-serif; font-size: 12.5px;',
    '  max-width: min(470px, 92vw); transition: border-color 180ms cubic-bezier(0.2, 0, 0, 1);',
    '}',
    '#lumiAgentLiveBanner .lumi-banner-head {',
    '  display: flex; align-items: center; gap: 9px; min-width: 0;',
    '}',
    '#lumiAgentLiveBanner.running {',
    '  border-color: rgba(56, 189, 248, 0.85); color: #e2f1ff;',
    '  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.55), 0 0 18px rgba(56, 189, 248, 0.25);',
    '}',
    '#lumiAgentLiveBanner.done {',
    '  border-color: rgba(52, 211, 153, 0.8); color: #ecfdf5;',
    '}',
    '#lumiAgentLiveBanner .lumi-dot {',
    '  width: 9px; height: 9px; border-radius: 50%; background: #64748b; flex-shrink: 0;',
    '}',
    '#lumiAgentLiveBanner.running .lumi-dot {',
    '  background: #38bdf8; animation: lumiAgentPulse 1s infinite cubic-bezier(0.2, 0, 0, 1);',
    '}',
    '#lumiAgentLiveBanner.done .lumi-dot { background: #34d399; animation: none; }',
    '#lumiAgentLiveBanner .lumi-timer {',
    '  font-variant-numeric: tabular-nums; font-weight: 500; color: #94a3b8; flex-shrink: 0;',
    '}',
    '#lumiAgentLiveBanner.running .lumi-timer { color: #7dd3fc; }',
    '#lumiAgentLiveBanner.done .lumi-timer { color: #6ee7b7; }',
    '#lumiAgentLiveBanner .lumi-label {',
    '  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;',
    '}',
    '#lumiAgentLiveBanner .lumi-phases {',
    '  display: flex; flex-wrap: wrap; gap: 6px; font-size: 11px; color: #64748b;',
    '}',
    '#lumiAgentLiveBanner .lumi-phases[hidden] { display: none; }',
    '#lumiAgentLiveBanner .lumi-phase-step {',
    '  padding: 2px 6px; border-radius: 9999px; background: rgba(30, 41, 59, 0.7);',
    '}',
    '#lumiAgentLiveBanner .lumi-phase-step.is-active {',
    '  background: #0b57d0; color: #ffffff; font-weight: 500;',
    '}',
    '#lumiAgentLiveBanner .lumi-phase-step.is-done {',
    '  background: rgba(16, 185, 129, 0.2); color: #6ee7b7;',
    '}',
    '.lumi-code-assist-wrap {',
    '  margin-top: 10px; display: flex; flex-direction: column; gap: 8px;',
    '  font-family: Inter, system-ui, -apple-system, sans-serif;',
    '}',
    '.lumi-code-diff-card {',
    '  border: 1px solid rgba(148, 163, 184, 0.26); border-radius: 10px;',
    '  background: rgba(15, 23, 42, 0.72); padding: 10px 12px; color: #e2e8f0;',
    '}',
    '.lumi-code-diff-head {',
    '  display: flex; justify-content: space-between; align-items: center;',
    '  font-size: 12.5px; font-weight: 500; margin-bottom: 6px;',
    '}',
    '.lumi-code-tx-id { color: #94a3b8; font-variant-numeric: tabular-nums; font-size: 11.5px; }',
    '.lumi-code-diff-files { display: flex; flex-direction: column; gap: 4px; margin-bottom: 6px; }',
    '.lumi-code-diff-file-row {',
    '  display: flex; justify-content: space-between; gap: 10px; font-size: 12px; color: #cbd5e1;',
    '}',
    '.lumi-code-diff-stats { color: #7dd3fc; font-variant-numeric: tabular-nums; flex-shrink: 0; }',
    '.lumi-code-diff-pre {',
    '  margin: 0; padding: 8px 10px; border-radius: 8px; background: rgba(2, 6, 23, 0.75);',
    '  color: #e2e8f0; font-size: 11.5px; line-height: 1.45; overflow-x: auto; max-height: 220px; overflow-y: auto;',
    '}',
    '.lumi-code-restart-warn {',
    '  padding: 8px 11px; border-radius: 10px; font-size: 12.5px;',
    '  background: rgba(120, 53, 15, 0.45); border: 1px solid rgba(245, 158, 11, 0.65); color: #fef3c7;',
    '}',
    '.lumi-code-quick-actions { display: flex; flex-wrap: wrap; gap: 8px; }',
    '.lumi-code-btn {',
    '  height: 34px; padding: 0 14px; border-radius: 9999px; font-size: 13px; font-weight: 500;',
    '  border: 1px solid rgba(148, 163, 184, 0.35); background: rgba(30, 41, 59, 0.85); color: #e2e8f0;',
    '  cursor: pointer; transition: background-color 160ms cubic-bezier(0.2, 0, 0, 1), border-color 160ms cubic-bezier(0.2, 0, 0, 1);',
    '}',
    '.lumi-code-btn:hover:not(:disabled) { background: rgba(51, 65, 85, 0.95); border-color: rgba(148, 163, 184, 0.65); }',
    '.lumi-code-btn.is-primary { background: #0b57d0; border-color: #0b57d0; color: #ffffff; }',
    '.lumi-code-btn.is-primary:hover:not(:disabled) { background: #1a73e8; border-color: #1a73e8; }',
    '.lumi-code-btn.is-warn { background: rgba(127, 29, 29, 0.55); border-color: rgba(248, 113, 113, 0.55); color: #fee2e2; }',
    '.lumi-code-btn:disabled { opacity: 0.5; cursor: not-allowed; }',
    '@keyframes lumiAgentPulse { 0%,100% { transform: scale(0.85); opacity: 0.55; } 50% { transform: scale(1.25); opacity: 1; } }'
  ].join('\n');
  document.head.appendChild(style);

  const el = document.createElement('div');
  el.id = 'lumiAgentLiveBanner';
  const phasesHtml = FIVE_PHASES.map(function (ph) {
    return '<span class="lumi-phase-step" data-phase-idx="' + ph.index + '">' + ph.label + '</span>';
  }).join('');
  el.innerHTML =
    '<div class="lumi-banner-head"><span class="lumi-dot"></span><span class="lumi-timer">' + UI_TAG +
    '</span><span class="lumi-label">Lumi Agent sẵn sàng</span></div>' +
    '<div class="lumi-phases" hidden>' + phasesHtml + '</div>';
  document.body.appendChild(el);
  const timerEl = el.querySelector('.lumi-timer');
  const lbl = el.querySelector('.lumi-label');
  const phasesBar = el.querySelector('.lumi-phases');
  const phaseNodes = el.querySelectorAll('.lumi-phase-step');

  let clientBusy = false;
  let clientStartMs = 0;

  function renderPhases(activeIdx, isDoneAll) {
    const idx = Number(activeIdx || 0);
    if (!phasesBar) return;
    if (idx <= 0 && !isDoneAll) {
      phasesBar.hidden = true;
      return;
    }
    phasesBar.hidden = false;
    for (let i = 0; i < phaseNodes.length; i++) {
      const node = phaseNodes[i];
      const pIdx = Number(node.getAttribute('data-phase-idx') || 0);
      node.classList.remove('is-active', 'is-done');
      if (isDoneAll || pIdx < idx) {
        node.classList.add('is-done');
      } else if (pIdx === idx) {
        node.classList.add('is-active');
      }
    }
  }

  function fmtSec(sec) {
    const s = Math.max(0, Math.floor(Number(sec) || 0));
    return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
  }

  function fmtClock(epochSec) {
    const dt = new Date((Number(epochSec) || (Date.now() / 1000)) * 1000);
    return dt.toLocaleTimeString('vi-VN', { hour12: false });
  }

  window.__lumiClientTaskStart = function (txt) {
    clientBusy = true;
    clientStartMs = Date.now();
    el.classList.remove('done');
    el.classList.add('running');
    timerEl.textContent = '00:00';
    lbl.textContent = 'Đang xử lý: ' + String(txt || '').slice(0, 36) + '...';
    renderPhases(1, false);
  };

  window.__lumiClientTaskEnd = function () {
    clientBusy = false;
    if (el.classList.contains('running')) {
      el.classList.remove('running');
      timerEl.textContent = UI_TAG;
      lbl.textContent = 'Lumi Agent sẵn sàng';
      renderPhases(0, false);
    }
  };

  async function pollAgentStatus() {
    if (document.hidden) return;
    try {
      const r = await fetch('/api/agent/status', { cache: 'no-store' });
      if (!r.ok) return;
      const d = await r.json();
      if (d && d.active) {
        el.classList.remove('done');
        el.classList.add('running');
        timerEl.textContent = fmtSec(d.duration_sec);
        const phaseTxt = d.phase_label ? ('[' + d.phase_label + '] ') : '';
        lbl.textContent = phaseTxt + (d.label || ('Bước ' + (d.step || 1) + ': Đang thực thi...'));
        renderPhases(d.phase_index || 1, false);
      } else if (clientBusy && (Date.now() - clientStartMs) < 45000) {
        el.classList.remove('done');
        el.classList.add('running');
        timerEl.textContent = fmtSec((Date.now() - clientStartMs) / 1000);
      } else if (d && Number(d.finished_at || 0) > 0 && Number(d.step || 0) > 0) {
        clientBusy = false;
        el.classList.remove('running');
        el.classList.add('done');
        timerEl.textContent = (Number(d.duration_sec || 0)).toFixed(1) + 's';
        lbl.textContent = 'Xong lúc ' + fmtClock(d.finished_at) + ' (' + d.step + ' bước)';
        renderPhases(5, true);
      }
    } catch (_e) {}
  }
  setInterval(pollAgentStatus, 450);
})();
