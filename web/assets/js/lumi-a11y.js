/**
 * web/assets/js/lumi-a11y.js
 * Isolated Accessibility Mode (Large Text & >= 48px Touch Targets) for Robot LUMI OS v10.0.
 * Zero Icons, Zero External Dependencies, 5-Language Localized (vi/en/zh/ko/ja).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LumiA11y = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const STORAGE_KEY = 'lumi_a11y_large';

  const LABELS = {
    vi: { short: 'A+', kioskOn: 'Chữ chuẩn', kioskOff: 'Chữ lớn', title: 'Chế độ chữ lớn và vùng chạm rộng 48px' },
    en: { short: 'A+', kioskOn: 'Standard Text', kioskOff: 'Large Text', title: 'Large text and 48px touch accessibility mode' },
    zh: { short: 'A+', kioskOn: '标准字号', kioskOff: '大字无障碍', title: '大字号与48px触控无障碍模式' },
    ko: { short: 'A+', kioskOn: '기본 글자', kioskOff: '큰 글자', title: '큰 글자 및 48px 터치 접근성 모드' },
    ja: { short: 'A+', kioskOn: '標準文字', kioskOff: '大きい文字', title: '大きな文字と48pxタッチ補助モード' }
  };

  function getLabels(lang) {
    const code = String(lang || 'vi').trim().toLowerCase().slice(0, 2);
    return LABELS[code] || LABELS.vi;
  }

  function applyDomState(doc, enabled, lang) {
    if (!doc || !doc.documentElement) return;
    const isLarge = Boolean(enabled);
    const copy = getLabels(lang || doc.documentElement.getAttribute('lang') || 'vi');
    doc.documentElement.setAttribute('data-a11y', isLarge ? 'large' : 'standard');

    const deskBtn = doc.getElementById('a11yToggleBtn');
    if (deskBtn) {
      deskBtn.setAttribute('aria-pressed', isLarge ? 'true' : 'false');
      deskBtn.textContent = copy.short;
      deskBtn.title = copy.title;
    }
    const kioskBtn = doc.getElementById('kioskA11yBtn');
    if (kioskBtn) {
      kioskBtn.setAttribute('aria-pressed', isLarge ? 'true' : 'false');
      kioskBtn.textContent = isLarge ? copy.kioskOn : copy.kioskOff;
      kioskBtn.title = copy.title;
    }
  }

  function initBrowser() {
    if (typeof window === 'undefined' || typeof document === 'undefined') return;
    const qs = new URLSearchParams(window.location.search || '');
    const isKiosk = qs.get('kiosk') === '1' || document.body.classList.contains('kiosk-mode');
    let enabled = qs.get('a11y') === 'large';
    if (!enabled && !isKiosk) {
      try {
        enabled = localStorage.getItem(STORAGE_KEY) === '1';
      } catch (_e) {}
    }
    let currentLang = document.documentElement.getAttribute('lang') || 'vi';
    applyDomState(document, enabled, currentLang);

    function setEnabled(next, persist) {
      enabled = Boolean(next);
      if (persist && !isKiosk) {
        try {
          localStorage.setItem(STORAGE_KEY, enabled ? '1' : '0');
        } catch (_e) {}
      }
      applyDomState(document, enabled, currentLang);
      const frame = document.getElementById('kioskVoiceFrame');
      if (frame && frame.contentWindow) {
        try {
          frame.contentWindow.postMessage({ type: 'LUMI_SET_A11Y', enabled: enabled, lang: currentLang }, window.location.origin);
        } catch (_e) {}
      }
    }

    const deskBtn = document.getElementById('a11yToggleBtn');
    if (deskBtn) {
      deskBtn.addEventListener('click', function () {
        setEnabled(!enabled, true);
      });
    }
    const kioskBtn = document.getElementById('kioskA11yBtn');
    if (kioskBtn) {
      kioskBtn.addEventListener('click', function () {
        setEnabled(!enabled, false);
      });
    }

    document.querySelectorAll('[data-kiosk-lang], [data-lang-opt]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        currentLang = btn.getAttribute('data-kiosk-lang') || btn.getAttribute('data-lang-opt') || 'vi';
        applyDomState(document, enabled, currentLang);
      });
    });

    window.addEventListener('message', function (ev) {
      if (ev.origin !== window.location.origin) return;
      const msg = ev.data || {};
      if (msg.type === 'LUMI_SET_A11Y') {
        if (msg.lang) currentLang = msg.lang;
        setEnabled(Boolean(msg.enabled), false);
      } else if (msg.type === 'LUMI_KIOSK_SET_LANG' && msg.lang) {
        currentLang = msg.lang;
        applyDomState(document, enabled, currentLang);
      } else if (msg.type === 'LUMI_KIOSK_PRIVACY_RESET' && isKiosk) {
        setEnabled(false, false);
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
    LABELS: LABELS,
    getLabels: getLabels,
    applyDomState: applyDomState
  };
}));
