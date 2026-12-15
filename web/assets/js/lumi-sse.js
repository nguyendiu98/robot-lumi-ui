/**
 * web/assets/js/lumi-sse.js
 * Real-Time Server-Sent Events (SSE) Telemetry Client & Streaming Chat Consumer (v10.0).
 * UMD export for both Browser runtime and Node.js unit testing.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.LumiSSEModule = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  /**
   * Pure RFC-8895 SSE frame parser for streaming fetch() responses.
   */
  function parseSseFrames(buffer) {
    const events = [];
    const normalized = String(buffer || '').replace(/\r\n/g, '\n');
    const blocks = normalized.split('\n\n');
    const remainder = blocks.pop() || '';
    for (let i = 0; i < blocks.length; i++) {
      const block = blocks[i].trim();
      if (!block) continue;
      let evName = 'message';
      const dataLines = [];
      const lines = block.split('\n');
      for (let j = 0; j < lines.length; j++) {
        const ln = lines[j];
        if (!ln || ln.startsWith(':')) continue;
        if (ln.startsWith('event:')) {
          evName = ln.slice(6).trim();
        } else if (ln.startsWith('data:')) {
          dataLines.push(ln.slice(5).replace(/^ /, ''));
        }
      }
      if (dataLines.length) {
        const raw = dataLines.join('\n');
        let parsed = raw;
        try {
          parsed = JSON.parse(raw);
        } catch (_e) {}
        events.push({ event: evName, data: parsed });
      }
    }
    return { events: events, remainder: remainder };
  }

  class LumiRealtimeClient {
    constructor(opts) {
      const cfg = opts || {};
      this.url = cfg.url || '/api/events/stream';
      this.onSystem = cfg.onSystem || null;
      this.onSim3d = cfg.onSim3d || null;
      this.onActivity = cfg.onActivity || null;
      this.onActivityInit = cfg.onActivityInit || null;
      this.onSparkline = cfg.onSparkline || null;
      this.onReminderDue = cfg.onReminderDue || null;
      this.onConnectionChange = cfg.onConnectionChange || null;
      this._es = null;
      this._closed = false;
      this._retryDelay = 1200;
      this._retryTimer = null;
      this._unloadBound = null;
      this.connected = false;
    }

    start() {
      if (typeof EventSource === 'undefined') {
        this._setConnected(false);
        return false;
      }
      this._closed = false;
      if (typeof window !== 'undefined' && typeof window.addEventListener === 'function' && !this._unloadBound) {
        this._unloadBound = () => { this.stop(); };
        window.addEventListener('beforeunload', this._unloadBound);
      }
      this._connect();
      return true;
    }

    _setConnected(flag) {
      if (this.connected !== Boolean(flag)) {
        this.connected = Boolean(flag);
        if (typeof this.onConnectionChange === 'function') {
          try { this.onConnectionChange(this.connected); } catch (_e) {}
        }
      }
    }

    _connect() {
      if (this._closed || typeof EventSource === 'undefined') return;
      this._cleanupSource();
      try {
        const es = new EventSource(this.url);
        this._es = es;
        es.onopen = () => {
          this._retryDelay = 1200;
          this._setConnected(true);
        };
        es.onerror = () => {
          this._setConnected(false);
          this._cleanupSource();
          if (!this._closed) {
            const jitter = 0.8 + (Math.random() * 0.4);
            const delay = Math.round(this._retryDelay * jitter);
            this._retryDelay = Math.min(12000, Math.round(this._retryDelay * 1.6));
            this._retryTimer = setTimeout(() => this._connect(), delay);
          }
        };
        const bind = (name, fn) => {
          es.addEventListener(name, (ev) => {
            if (typeof fn !== 'function') return;
            try {
              fn(JSON.parse(ev.data));
            } catch (_e) {}
          });
        };
        bind('system', this.onSystem);
        bind('sim3d', this.onSim3d);
        bind('activity', this.onActivity);
        bind('activity_init', this.onActivityInit);
        bind('sparkline', this.onSparkline);
        bind('reminder_due', this.onReminderDue);
      } catch (_e) {
        this._setConnected(false);
      }
    }

    _cleanupSource() {
      if (this._retryTimer) {
        clearTimeout(this._retryTimer);
        this._retryTimer = null;
      }
      if (this._es) {
        try { this._es.close(); } catch (_e) {}
        this._es = null;
      }
    }

    stop() {
      this._closed = true;
      this._setConnected(false);
      this._cleanupSource();
      if (this._unloadBound && typeof window !== 'undefined' && typeof window.removeEventListener === 'function') {
        try { window.removeEventListener('beforeunload', this._unloadBound); } catch (_e) {}
        this._unloadBound = null;
      }
    }
  }

  /**
   * Stream chat responses from POST /api/chat/stream with transparent JSON fallback.
   */
  async function streamChat(payload, opts) {
    const cfg = opts || {};
    const url = cfg.url || '/api/chat/stream';
    const headers = Object.assign({ 'Content-Type': 'application/json' }, cfg.headers || {});
    const res = await fetch(url, {
      method: 'POST',
      headers: headers,
      body: JSON.stringify(payload || {}),
      signal: cfg.signal
    });
    const ctype = (res.headers.get('content-type') || '').toLowerCase();
    if (!res.ok || !ctype.includes('text/event-stream') || !res.body || !res.body.getReader) {
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const err = new Error((data.error && data.error.message) || data.error || ('Máy chủ tạm bận (mã ' + res.status + ')'));
        err.status = res.status;
        err.data = data;
        throw err;
      }
      return data;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    let finalPayload = null;
    try {
      while (true) {
        const step = await reader.read();
        if (step.done) break;
        buffer += decoder.decode(step.value, { stream: true });
        if (buffer.length > 524288) {
          buffer = buffer.slice(-65536);
        }
        const parsed = parseSseFrames(buffer);
        buffer = parsed.remainder;
        for (let i = 0; i < parsed.events.length; i++) {
          const ev = parsed.events[i];
          if (ev.event === 'meta' && typeof cfg.onMeta === 'function') cfg.onMeta(ev.data);
          else if (ev.event === 'chunk' && typeof cfg.onChunk === 'function') cfg.onChunk(ev.data);
          else if (ev.event === 'action' && typeof cfg.onAction === 'function') cfg.onAction(ev.data);
          else if (ev.event === 'error' && typeof cfg.onError === 'function') cfg.onError(ev.data);
          else if (ev.event === 'done') finalPayload = ev.data;
        }
      }
      if (buffer.trim()) {
        const tail = parseSseFrames(buffer + '\n\n');
        for (let i = 0; i < tail.events.length; i++) {
          if (tail.events[i].event === 'done') finalPayload = tail.events[i].data;
        }
      }
    } finally {
      try { reader.releaseLock(); } catch (_e) {}
    }
    return finalPayload || {};
  }

  return {
    parseSseFrames: parseSseFrames,
    LumiRealtimeClient: LumiRealtimeClient,
    streamChat: streamChat
  };
}));
