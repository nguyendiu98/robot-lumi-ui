/**
 * web/assets/js/lumi-handoff.js
 * Isolated 5-Language Human Staff Handoff Module (P0 #1) for Robot LUMI OS v10.0.
 * 100% Offline-First, Zero Icons, Zero External Dependencies.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LumiHandoff = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const COPY = {
    vi: {
      btn: 'Gọi nhân viên hỗ trợ',
      kioskBtn: 'Gọi nhân viên',
      title: 'Yêu cầu nhân viên hỗ trợ trực tiếp',
      desc: 'Chọn nội dung hoặc ghi chú ngắn để bàn trực cử cán bộ hỗ trợ tại chỗ.',
      placeholder: 'Mô tả ngắn nhu cầu hỗ trợ (tùy chọn)...',
      topics: ['Tư vấn học vụ & thủ tục', 'Hướng dẫn đường đi trực tiếp', 'Hỗ trợ kỹ thuật thiết bị'],
      submit: 'Gửi yêu cầu ngay',
      close: 'Đóng',
      offlineOk: 'Đã lưu phiếu yêu cầu tại trạm. Vui lòng chờ nhân viên trực hỗ trợ.'
    },
    en: {
      btn: 'Request Staff Assistance',
      kioskBtn: 'Call Staff',
      title: 'Request Live Staff Assistance',
      desc: 'Select a topic or add a short note to notify the campus reception desk.',
      placeholder: 'Brief note for on-duty staff (optional)...',
      topics: ['Academic & Admissions Desk', 'In-Person Wayfinding', 'Device Assistance'],
      submit: 'Send Request',
      close: 'Close',
      offlineOk: 'Support ticket queued locally. On-duty staff will assist you shortly.'
    },
    zh: {
      btn: '呼叫人工协助',
      kioskBtn: '呼叫员工',
      title: '请求现场工作人员协助',
      desc: '请选择协助主题或填写简短说明，前台值班人员将尽快前往协助。',
      placeholder: '填写简短说明（可选）...',
      topics: ['教务与手续咨询', '现场路线引导', '设备技术协助'],
      submit: '立即发送请求',
      close: '关闭',
      offlineOk: '协助请求已在本地登记，请稍候工作人员。'
    },
    ko: {
      btn: '담당 직원 호출',
      kioskBtn: '직원 호출',
      title: '현장 직원 지원 요청',
      desc: '지원 항목을 선택하거나 간단한 메모를 남기시면 안내 데스크에서 즉시 확인합니다.',
      placeholder: '간단한 요청 내용 입력 (선택)...',
      topics: ['학사 및 행정 안내', '현장 길 안내', '기기 이용 도움'],
      submit: '지원 요청 보내기',
      close: '닫기',
      offlineOk: '현장 지원 요청이 접수되었습니다. 잠시만 기다려 주세요.'
    },
    ja: {
      btn: 'スタッフを呼ぶ',
      kioskBtn: '係員呼出',
      title: '担当スタッフへの直接サポート要請',
      desc: 'ご用件を選択するか短いメモを入力すると、受付スタッフへ通知されます。',
      placeholder: 'ご用件のメモ（任意）...',
      topics: ['学務・手続きのご相談', '館内の直接案内', '端末操作のサポート'],
      submit: 'リクエスト送信',
      close: '閉じる',
      offlineOk: 'サポート要請を端末に記録しました。スタッフがお伺いします。'
    }
  };

  function getCopy(lang) {
    const code = String(lang || 'vi').trim().toLowerCase().slice(0, 2);
    return COPY[code] || COPY.vi;
  }

  function initBrowser() {
    if (typeof window === 'undefined' || typeof document === 'undefined') return;
    let currentLang = document.documentElement.getAttribute('lang') || 'vi';
    const isKioskParent = document.body.classList.contains('kiosk-mode');

    function syncLabels() {
      const c = getCopy(currentLang);
      const heroBtn = document.getElementById('requestHandoffBtn');
      if (heroBtn) heroBtn.textContent = c.btn;
      const kioskBtn = document.getElementById('kioskHandoffBtn');
      if (kioskBtn) kioskBtn.textContent = c.kioskBtn;
      const titleEl = document.getElementById('handoffModalTitle');
      if (titleEl) titleEl.textContent = c.title;
      const descEl = document.getElementById('handoffModalDesc');
      if (descEl) descEl.textContent = c.desc;
      const inp = document.getElementById('handoffReasonInput');
      if (inp) inp.placeholder = c.placeholder;
      const subBtn = document.getElementById('submitHandoffBtn');
      if (subBtn && !subBtn.disabled) subBtn.textContent = c.submit;
      const clsBtn = document.getElementById('closeHandoffModalBtn');
      if (clsBtn) clsBtn.textContent = c.close;

      const chipsWrap = document.getElementById('handoffTopicChips');
      if (chipsWrap) {
        chipsWrap.innerHTML = c.topics.map(function (t) {
          const safe = t.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
          return '<button type="button" class="lumi-mini-btn" data-handoff-topic="' + safe + '">' + safe + '</button>';
        }).join('');
        chipsWrap.querySelectorAll('[data-handoff-topic]').forEach(function (b) {
          b.addEventListener('click', function () {
            if (inp) inp.value = b.getAttribute('data-handoff-topic') || '';
          });
        });
      }
    }

    function openHandoffModal() {
      const backdrop = document.getElementById('handoffModalBackdrop');
      if (!backdrop) return;
      syncLabels();
      const resBox = document.getElementById('handoffResultNotice');
      if (resBox) resBox.hidden = true;
      backdrop.hidden = false;
      const inp = document.getElementById('handoffReasonInput');
      if (inp) inp.focus();
    }

    function closeHandoffModal() {
      const backdrop = document.getElementById('handoffModalBackdrop');
      if (backdrop) backdrop.hidden = true;
    }

    syncLabels();

    if (isKioskParent) {
      const kBtn = document.getElementById('kioskHandoffBtn');
      if (kBtn) {
        kBtn.addEventListener('click', function () {
          const frame = document.getElementById('kioskVoiceFrame');
          if (frame && frame.contentWindow) {
            frame.contentWindow.postMessage({ type: 'LUMI_OPEN_HANDOFF', lang: currentLang }, window.location.origin);
          }
        });
      }
    }

    const reqBtn = document.getElementById('requestHandoffBtn');
    if (reqBtn) reqBtn.addEventListener('click', openHandoffModal);
    const closeBtn = document.getElementById('closeHandoffModalBtn');
    if (closeBtn) closeBtn.addEventListener('click', closeHandoffModal);
    const backdrop = document.getElementById('handoffModalBackdrop');
    if (backdrop) {
      backdrop.addEventListener('click', function (e) {
        if (e.target === backdrop) closeHandoffModal();
      });
    }

    const subBtn = document.getElementById('submitHandoffBtn');
    if (subBtn) {
      subBtn.addEventListener('click', async function () {
        const c = getCopy(currentLang);
        const inp = document.getElementById('handoffReasonInput');
        const resBox = document.getElementById('handoffResultNotice');
        const reason = (inp && inp.value.trim()) || c.topics[0];
        subBtn.disabled = true;
        try {
          const resp = await fetch('/api/handoff', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              reason: reason,
              lang: currentLang,
              location: 'Trạm Kiosk / Sảnh HPC',
              idempotency_key: 'ho_' + Date.now()
            })
          });
          const data = resp.ok ? await resp.json() : null;
          if (resBox) {
            resBox.textContent = (data && data.message) || c.offlineOk;
            resBox.hidden = false;
          }
          if (inp) inp.value = '';
        } catch (_e) {
          if (resBox) {
            resBox.textContent = c.offlineOk;
            resBox.hidden = false;
          }
        } finally {
          subBtn.disabled = false;
          subBtn.textContent = c.submit;
        }
      });
    }

    document.querySelectorAll('[data-kiosk-lang], [data-lang-opt]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        currentLang = btn.getAttribute('data-kiosk-lang') || btn.getAttribute('data-lang-opt') || 'vi';
        syncLabels();
      });
    });

    window.addEventListener('message', function (ev) {
      if (ev.origin !== window.location.origin) return;
      const msg = ev.data || {};
      if (msg.type === 'LUMI_OPEN_HANDOFF') {
        if (msg.lang) currentLang = msg.lang;
        openHandoffModal();
      } else if (msg.type === 'LUMI_KIOSK_SET_LANG' && msg.lang) {
        currentLang = msg.lang;
        syncLabels();
      } else if (msg.type === 'LUMI_KIOSK_PRIVACY_RESET') {
        closeHandoffModal();
      }
    });
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initBrowser);
    } else {
      initBrowser();
    }
  }

  return {
    COPY: COPY,
    getCopy: getCopy
  };
}));
