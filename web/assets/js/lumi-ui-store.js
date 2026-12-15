/**
 * web/assets/js/lumi-ui-store.js
 * Unidirectional UI State Store & 5-Language i18n Dictionary (Zero-Icon v9.0).
 * Supports both browser global (window.LumiUIStore) and Node.js CommonJS tests.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LumiUIStoreModule = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const I18N = {
    vi: {
      brand_sub: 'HPC',
      mode_qa: 'Hỏi đáp',
      mode_pronounce: 'Phát âm',
      mode_roleplay: 'Nhập vai',
      mode_translate: 'Dịch thuật',
      btn_directory: 'Danh bạ',
      btn_system: 'Hệ thống',
      btn_estop: 'Dừng khẩn cấp',
      btn_attach: 'Đính kèm',
      btn_new_session: 'Phiên mới',
      btn_send: 'Gửi',
      btn_pause_mic: 'Tạm dừng nghe',
      btn_resume_mic: 'Bắt đầu nghe',
      btn_stop_speak: 'Ngắt lời',
      hero_kicker: 'Trợ lý Robot Tự hành 5 Ngôn ngữ - HPC & Di sản Việt Nam',
      hero_title: 'Xin chào, Lumi có thể giúp gì?',
      hero_subtitle: 'Nói trực tiếp bằng 5 ngôn ngữ hoặc nhập câu hỏi bên dưới.',
      input_placeholder: 'Hôm nay Lumi có thể giúp gì cho bạn?',
      new_reply_pill: 'Có phản hồi mới - Cuộn xuống',
      action_replay: 'Đọc lại',
      action_report: 'Báo chưa chuẩn',
      action_location: 'Xem vị trí phòng',
      chips: [
        { idx: '01', badge: 'Danh bạ', label: 'Phòng Đào tạo A2-102 ở đâu?', hint: 'Tra cứu vị trí tòa nhà, tầng, giờ tiếp sinh viên & chỉ đường', prompt: 'Phòng Đào tạo A2-102 ở đâu?' },
        { idx: '02', badge: 'Dẫn đường 3D', label: 'Đưa tôi tới Khuê Văn Các', hint: 'Điều hướng Robot Lumi 3D trong quần thể Văn Miếu Quốc Tử Giám', prompt: 'Đưa tôi tới Khuê Văn Các' },
        { idx: '03', badge: 'Thị giác AI', label: 'Trước mặt robot đang có gì?', hint: 'Hợp nhất Camera mắt Robot và cảm biến quét LiDAR 5 vùng', prompt: 'Trước mặt robot đang có gì?' },
        { idx: '04', badge: 'Ngoại ngữ', label: 'Luyện phát âm & Phiên dịch', hint: 'Mở bài luyện phát âm chuẩn IPA hoặc dịch song ngữ 5 ngôn ngữ', mode: 'pronounce' }
      ],
      fsm: {
        BOOTING: 'Đang khởi động',
        LISTENING: 'Đang nghe',
        DEBOUNCING: 'Đang tiếp nhận',
        PROCESSING: 'Đang xử lý',
        SPEAKING: 'Đang trả lời',
        COOLDOWN: 'Chống vọng',
        PAUSED_MANUAL: 'Tạm dừng nghe',
        DEGRADED_TEXT_ONLY: 'Chế độ nhập văn bản',
        ESTOP_LOCKED: 'Khóa dừng khẩn cấp'
      }
    },
    en: {
      brand_sub: 'HPC',
      mode_qa: 'Campus QA',
      mode_pronounce: 'Pronounce',
      mode_roleplay: 'Roleplay',
      mode_translate: 'Translate',
      btn_directory: 'Directory',
      btn_system: 'System',
      btn_estop: 'Emergency Stop',
      btn_attach: 'Attach',
      btn_new_session: 'New Session',
      btn_send: 'Send',
      btn_pause_mic: 'Pause Mic',
      btn_resume_mic: 'Start Listening',
      btn_stop_speak: 'Interrupt',
      hero_kicker: 'Autonomous 5-Language Campus Assistant - Hanoi Polytechnic College',
      hero_title: 'How can Lumi help today?',
      hero_subtitle: 'Speak directly in 5 languages or type below.',
      input_placeholder: 'How can Lumi help you today?',
      new_reply_pill: 'New reply available - Scroll down',
      action_replay: 'Replay audio',
      action_report: 'Flag answer',
      action_location: 'View room info',
      chips: [
        { idx: '01', badge: 'Directory', label: 'Where is Academic Affairs A2-102?', hint: 'Building, floor, service hours & indoor directions', prompt: 'Where is Academic Affairs room A2-102?' },
        { idx: '02', badge: '3D Guide', label: 'Guide me to Khue Van Cac', hint: 'Navigate Robot Lumi 3D inside Temple of Literature', prompt: 'Guide me to Khue Van Cac pavilion' },
        { idx: '03', badge: 'AI Vision', label: 'What is in front of the robot?', hint: 'Fuse eye camera frame with 5-zone LiDAR distance scan', prompt: 'What is in front of the robot?' },
        { idx: '04', badge: 'Languages', label: 'Pronunciation & 5-Lang Translate', hint: 'Start interactive IPA drill or live interpreter mode', mode: 'pronounce' }
      ],
      fsm: {
        BOOTING: 'Booting',
        LISTENING: 'Listening',
        DEBOUNCING: 'Receiving',
        PROCESSING: 'Processing',
        SPEAKING: 'Speaking',
        COOLDOWN: 'Echo Guard',
        PAUSED_MANUAL: 'Mic Paused',
        DEGRADED_TEXT_ONLY: 'Text-Only Mode',
        ESTOP_LOCKED: 'E-Stop Locked'
      }
    },
    zh: {
      brand_sub: 'HPC',
      mode_qa: '校园问答',
      mode_pronounce: '发音练习',
      mode_roleplay: '情景对话',
      mode_translate: '双语翻译',
      btn_directory: '校园目录',
      btn_system: '系统管理',
      btn_estop: '紧急停止',
      btn_attach: '附加图像',
      btn_new_session: '新会话',
      btn_send: '发送',
      btn_pause_mic: '暂停收音',
      btn_resume_mic: '开始收音',
      btn_stop_speak: '打断播报',
      hero_kicker: '河内理工专科学校五语种自主交互助手',
      hero_title: '您好，Lumi 可以帮您什么？',
      hero_subtitle: '请直接用五种语言提问或输入内容。',
      input_placeholder: '今天 Lumi 可以为您做些什么？',
      new_reply_pill: '有新回复 - 点击查看',
      action_replay: '重播语音',
      action_report: '反馈有误',
      action_location: '查看位置',
      chips: [
        { idx: '01', badge: '校园目录', label: '教务处 A2-102 在哪里？', hint: '查询楼栋、楼层、办公时间与路线导航', prompt: '教务处 A2-102 在哪里？' },
        { idx: '02', badge: '3D导览', label: '带我去奎文阁', hint: '控制 Robot Lumi 3D 漫游文庙国子监', prompt: '带我去奎文阁' },
        { idx: '03', badge: '视觉感知', label: '机器人前面有什么？', hint: '融合视觉摄像头与五区激光雷达测距', prompt: '机器人前面有什么？' },
        { idx: '04', badge: '五语学习', label: '发音评测与五语翻译', hint: '开启逐词发音指导或实时双语口译', mode: 'pronounce' }
      ],
      fsm: {
        BOOTING: '启动中',
        LISTENING: '正在聆听',
        DEBOUNCING: '接收中',
        PROCESSING: '思考中',
        SPEAKING: '正在播报',
        COOLDOWN: '防回声',
        PAUSED_MANUAL: '已暂停',
        DEGRADED_TEXT_ONLY: '仅文本模式',
        ESTOP_LOCKED: '紧急停止锁定'
      }
    },
    ko: {
      brand_sub: 'HPC',
      mode_qa: '캠퍼스 안내',
      mode_pronounce: '발음 평가',
      mode_roleplay: '역할극',
      mode_translate: '통역',
      btn_directory: '시설 안내',
      btn_system: '시스템',
      btn_estop: '비상 정지',
      btn_attach: '이미지',
      btn_new_session: '새 세션',
      btn_send: '전송',
      btn_pause_mic: '듣기 일시정지',
      btn_resume_mic: '듣기 시작',
      btn_stop_speak: '말하기 중단',
      hero_kicker: '하노이 폴리테크닉 대학 5개 국어 자율 로봇 안내원',
      hero_title: '안녕하세요, Lumi가 무엇을 도와드릴까요?',
      hero_subtitle: '5개 국어로 말씀하시거나 아래에 입력하세요.',
      input_placeholder: '오늘 Lumi에게 무엇을 물어보시겠어요?',
      new_reply_pill: '새 응답이 있습니다',
      action_replay: '다시 듣기',
      action_report: '오류 신고',
      action_location: '위치 보기',
      chips: [
        { idx: '01', badge: '시설 안내', label: '교무처 A2-102는 어디에 있나요?', hint: '건물, 층수, 운영 시간 및 실내 길안내 조회', prompt: '교무처 A2-102는 어디에 있나요?' },
        { idx: '02', badge: '3D 안내', label: '쿠에반각으로 안내해 주세요', hint: '3D 문묘 환경에서 Lumi 로봇 자율 주행', prompt: '쿠에반각으로 안내해 주세요' },
        { idx: '03', badge: 'AI 비전', label: '로봇 앞에 무엇이 있나요?', hint: '카메라 비전과 5구역 LiDAR 센서 통합 분석', prompt: '로봇 앞에 무엇이 있나요?' },
        { idx: '04', badge: '다국어', label: '발음 평가 & 5개국 통역', hint: '실시간 발음 교정 및 다국어 통역 모드 시작', mode: 'pronounce' }
      ],
      fsm: {
        BOOTING: '시작 중',
        LISTENING: '듣는 중',
        DEBOUNCING: '수신 중',
        PROCESSING: '처리 중',
        SPEAKING: '응답 중',
        COOLDOWN: '에코 차단',
        PAUSED_MANUAL: '일시정지',
        DEGRADED_TEXT_ONLY: '텍스트 전용',
        ESTOP_LOCKED: '비상 정지됨'
      }
    },
    ja: {
      brand_sub: 'HPC',
      mode_qa: '学内案内',
      mode_pronounce: '発音評価',
      mode_roleplay: 'ロールプレイ',
      mode_translate: '翻訳',
      btn_directory: '施設案内',
      btn_system: 'システム',
      btn_estop: '緊急停止',
      btn_attach: '画像添付',
      btn_new_session: '新規会話',
      btn_send: '送信',
      btn_pause_mic: '一時停止',
      btn_resume_mic: '音声受付開始',
      btn_stop_speak: '読み上げ停止',
      hero_kicker: 'ハノイ工科専門学校 5言語自律対話アシスタント',
      hero_title: 'こんにちは、Lumiに何かお手伝いできますか？',
      hero_subtitle: '5言語でそのまま話すか、下に入力してください。',
      input_placeholder: '今日はLumiに何をお手伝いしましょうか？',
      new_reply_pill: '新しい応答があります',
      action_replay: 'もう一度再生',
      action_report: '誤りを報告',
      action_location: '場所を確認',
      chips: [
        { idx: '01', badge: '施設案内', label: '教務課 A2-102 はどこですか？', hint: '建物・階数・窓口時間と館内ルート案内', prompt: '教務課 A2-102 はどこですか？' },
        { idx: '02', badge: '3D案内', label: '奎文閣へ案内してください', hint: '文廟3D空間でLumiロボットを自律移動', prompt: '奎文閣へ案内してください' },
        { idx: '03', badge: 'AIビジョン', label: 'ロボットの前に何がありますか？', hint: 'アイカメラと5方向LiDAR距離センサーを統合解析', prompt: 'ロボットの前に何がありますか？' },
        { idx: '04', badge: '多言語', label: '発音評価・5言語通訳', hint: '単語別の発音判定または5言語通訳を開始', mode: 'pronounce' }
      ],
      fsm: {
        BOOTING: '起動中',
        LISTENING: '聞き取り中',
        DEBOUNCING: '受信中',
        PROCESSING: '処理中',
        SPEAKING: '応答中',
        COOLDOWN: 'エコー防止',
        PAUSED_MANUAL: '一時停止',
        DEGRADED_TEXT_ONLY: 'テキスト専用',
        ESTOP_LOCKED: '緊急停止中'
      }
    }
  };

  class LumiUIStore {
    constructor(initial) {
      const cfg = initial || {};
      const rawMax = Number(cfg.maxTurns);
      this.maxTurns = Number.isFinite(rawMax) ? Math.max(10, Math.min(500, Math.round(rawMax))) : 80;
      const rawScroll = Number(cfg.scrollThresholdPx);
      this.scrollThresholdPx = Number.isFinite(rawScroll) ? Math.max(10, Math.min(1000, rawScroll)) : 80;
      this.state = {
        fsmState: cfg.fsmState || 'BOOTING',
        activeMode: cfg.activeMode || 'qa',
        activeDrawer: cfg.activeDrawer || null,
        activeLang: cfg.activeLang || 'vi',
        theme: cfg.theme || 'light',
        contrast: cfg.contrast || 'standard',
        isKiosk: Boolean(cfg.isKiosk),
        isAutonomous: Boolean(cfg.isAutonomous),
        estopLocked: false,
        hasUserTyped: false,
        userScrolledUp: false,
        hasUnreadReply: false,
        sessionId: cfg.sessionId || ('sess_' + Date.now()),
        turns: [],
        attachedImage: null,
        cameraActive: false,
        tuning: {},
        capabilities: {}
      };
      this._listeners = new Set();
    }

    getState() {
      return this.state;
    }

    subscribe(fn) {
      this._listeners.add(fn);
      return () => this._listeners.delete(fn);
    }

    _emit(reason) {
      for (const fn of this._listeners) {
        try {
          fn(this.state, reason);
        } catch (_e) {
          // isolate subscriber failures
        }
      }
    }

    setState(patch, reason) {
      this.state = Object.assign({}, this.state, patch);
      this._emit(reason || 'patch');
    }

    getDict(lang) {
      const code = (lang || this.state.activeLang || 'vi').slice(0, 2).toLowerCase();
      return I18N[code] || I18N.vi;
    }

    getFsmLabel(fsmState) {
      const d = this.getDict();
      const key = fsmState || this.state.fsmState;
      return (d.fsm && d.fsm[key]) || key;
    }

    getPrimaryCtaAction() {
      const s = this.state;
      if (s.estopLocked) {
        return { action: 'estop_locked', label: this.getFsmLabel('ESTOP_LOCKED'), disabled: true };
      }
      if (s.hasUserTyped) {
        return { action: 'send', label: this.getDict().btn_send, disabled: false };
      }
      if (s.fsmState === 'SPEAKING') {
        return { action: 'interrupt', label: this.getDict().btn_stop_speak, disabled: false };
      }
      if (s.fsmState === 'LISTENING' || s.fsmState === 'DEBOUNCING') {
        return { action: 'pause', label: this.getDict().btn_pause_mic, disabled: false };
      }
      return { action: 'resume', label: this.getDict().btn_resume_mic, disabled: false };
    }

    addTurn(turn) {
      if (!turn || typeof turn !== 'object') {
        return this.state.turns.length;
      }
      const next = this.state.turns.concat([turn]);
      while (next.length > this.maxTurns) {
        next.shift();
      }
      const unread = this.state.userScrolledUp && turn.role === 'bot';
      this.state = Object.assign({}, this.state, {
        turns: next,
        hasUnreadReply: unread ? true : this.state.hasUnreadReply
      });
      this._emit('turn_added');
      return next.length;
    }

    clearTurns(newSessionId) {
      this.state = Object.assign({}, this.state, {
        turns: [],
        sessionId: newSessionId || ('sess_' + Date.now()),
        userScrolledUp: false,
        hasUnreadReply: false,
        attachedImage: null
      });
      this._emit('session_reset');
    }

    updateScrollPosition(scrollHeight, scrollTop, clientHeight) {
      const sh = Number(scrollHeight);
      const st = Number(scrollTop);
      const ch = Number(clientHeight);
      if (!Number.isFinite(sh) || !Number.isFinite(st) || !Number.isFinite(ch)) {
        return this.state.userScrolledUp;
      }
      const distanceFromBottom = sh - st - ch;
      const scrolledUp = distanceFromBottom > this.scrollThresholdPx;
      const changed = scrolledUp !== this.state.userScrolledUp || (!scrolledUp && this.state.hasUnreadReply);
      if (changed) {
        this.state = Object.assign({}, this.state, {
          userScrolledUp: scrolledUp,
          hasUnreadReply: scrolledUp ? this.state.hasUnreadReply : false
        });
        this._emit('scroll');
      }
      return scrolledUp;
    }

    shouldAutoScroll() {
      return !this.state.userScrolledUp;
    }
  }

  return { LumiUIStore, I18N };
}));
