#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
legacy_standalone/media_engine.py
Universal Dynamic Audio Stream Resolver & HTTP Range Proxy for Robot Lumi.

Zero hardcoded song tables: dynamically resolves ANY random song, artist, mood,
or genre into a direct playable audio stream (M4A/MP3/WebM) for the minimal
inline MP3 bar via:
  1. Primary:  yt-dlp dynamic search (YouTube audio-only full-length stream)
  2. Fallback: yt-dlp SoundCloud search (full-length audio stream)
  3. Fallback: Deezer / iTunes dynamic search API (direct MP3/M4A stream)
"""
import hashlib
import importlib.util
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

# Lazy-load yt_dlp on first audio resolution (saves ~2.5s on server cold startup!)
HAS_YT_DLP = importlib.util.find_spec("yt_dlp") is not None
yt_dlp = None


def _get_yt_dlp():
    global yt_dlp, HAS_YT_DLP
    if yt_dlp is not None:
        return yt_dlp
    if not HAS_YT_DLP:
        return None
    try:
        import yt_dlp as _mod
        yt_dlp = _mod
        return yt_dlp
    except Exception:
        HAS_YT_DLP = False
        return None


_NOISE_PIPE_RE = re.compile(
    r'\s*\|\s*(?:official\s*(?:music\s*)?(?:video|mv|audio|lyric(?:s)?(?:\s*video)?)|'
    r'm/?v\s*official|mv\s*chính\s*thức|lyric(?:s)?\s*video|audio\s*only|visualizer)\s*\|',
    re.IGNORECASE,
)
_NOISE_TITLE_RE = re.compile(
    r'\s*(?:[\(\[\|]\s*(?:official\s*(?:music\s*)?(?:video|mv|audio|lyric(?:s)?(?:\s*video)?)|'
    r'm/?v\s*official|mv\s*chính\s*thức|full\s*hd|4k|hd|lyric(?:s)?\s*video|audio\s*only|'
    r'video\s*lyric(?:s)?|visualizer)\s*[\)\]\|]?|\|\s*official\s*(?:music\s*)?(?:video|mv)\s*\|?)',
    re.IGNORECASE,
)
_NOISE_ARTIST_RE = re.compile(
    r'\s*(?:-?\s*Topic|Official(?:\s+Channel)?|VEVO|Music|Entertainment|Records)\s*$',
    re.IGNORECASE,
)
_LONG_MIX_KEYWORDS = (
    "lofi", "lo-fi", "mix", "nonstop", "tuyen tap", "tuyển tập", "album",
    "playlist", "1 hour", "1 giờ", "study", "học bài", "ngủ ngon", "không lời",
    "khong loi", "chill", "nhạc nền", "nhac nen", "piano", "guitar", "acoustic",
)
_COMPILATION_TITLE_RE = re.compile(
    r'\b(?:top\s*\d+|list\s+nhạc|playlist|tuyển\s*tập|liên\s*khúc|nonstop|megamix|'
    r'mixtape|1\s*giờ|1\s*hour|2\s*hour|best\s+songs|full\s+album|những\s+bài\s+hát\s+hay\s+nhất)\b',
    re.IGNORECASE,
)


def _clean_track_meta(raw_title: str, raw_artist: str = "") -> tuple:
    """Làm sạch tiêu đề bài hát và tên nghệ sĩ để hiển thị gọn trên thanh MP3."""
    title = re.sub(r'\s+', ' ', str(raw_title or '')).strip()
    artist = re.sub(r'\s+', ' ', str(raw_artist or '')).strip()
    title = _NOISE_PIPE_RE.sub(' | ', title)
    title = _NOISE_TITLE_RE.sub('', title)
    title = re.sub(r'\s*\|\s*$', '', title).strip()
    title = re.sub(r'^\s*\|\s*', '', title).strip()
    title = re.sub(r'\s{2,}', ' ', title).strip(" -|")

    artist = _NOISE_ARTIST_RE.sub('', artist).strip(" -|")

    # Tách "Nghệ sĩ - Tên bài" hoặc "Tên bài | Nghệ sĩ" nếu artist trùng trong title
    if '|' in title:
        parts = [p.strip() for p in title.split('|') if p.strip()]
        if len(parts) >= 2:
            title = parts[0]
            if not artist:
                artist = parts[-1]
    if ' - ' in title and (not artist or artist.lower() in title.lower()):
        left, right = [p.strip() for p in title.split(' - ', 1)]
        if left and right:
            if artist and artist.lower() in left.lower():
                title = right
            elif artist and artist.lower() in right.lower():
                title = left
            elif not artist:
                artist, title = left, right

    return title[:90] or str(raw_title or "Nhạc trực tuyến")[:90], artist[:60]


def _is_hls_or_non_direct(url: str, proto: str = "") -> bool:
    u = str(url or "").lower()
    p = str(proto or "").lower()
    if any(bad in p for bad in ("m3u8", "dash", "rtmp", "rtsp", "hls")):
        return True
    if ".m3u8" in u or "/hls" in u or "manifest.googlevideo.com" in u:
        return True
    return False


def _pick_best_audio_format(entry: dict) -> tuple:
    """Chọn luồng âm thanh trực tiếp (M4A/MP3/WebM/OGG) tương thích tuyệt đối với thẻ <audio> trình duyệt."""
    fmts = entry.get("formats") or []
    candidates = []
    for f in fmts:
        url = f.get("url")
        if not url:
            continue
        proto = str(f.get("protocol") or "").lower()
        if _is_hls_or_non_direct(url, proto):
            continue
        acodec = str(f.get("acodec") or "none").lower()
        vcodec = str(f.get("vcodec") or "none").lower()
        ext = str(f.get("ext") or "").lower()
        if acodec == "none":
            continue
        is_audio_only = (vcodec == "none")
        # Ưu tiên M4A (AAC) / MP3 (tương thích 100% Chrome/Edge/Safari/Firefox), tiếp theo WebM Opus
        ext_rank = 0 if ext in ("mp3", "m4a", "mp4") else (1 if ext in ("webm", "ogg", "opus") else 2)
        abr = float(f.get("abr") or f.get("tbr") or 0.0)
        score = (0 if is_audio_only else 1, ext_rank, -abr)
        candidates.append((score, f))

    if candidates:
        candidates.sort(key=lambda x: x[0])
        best = candidates[0][1]
        ext = str(best.get("ext") or "").lower()
        ct_map = {
            "mp3": "audio/mpeg",
            "m4a": "audio/mp4",
            "mp4": "audio/mp4",
            "webm": "audio/webm",
            "ogg": "audio/ogg",
            "opus": "audio/ogg",
        }
        return best["url"], ct_map.get(ext, "audio/mp4"), dict(best.get("http_headers") or entry.get("http_headers") or {})

    direct = entry.get("url")
    if direct and not _is_hls_or_non_direct(direct, str(entry.get("protocol") or "")):
        ext = str(entry.get("ext") or "m4a").lower()
        ct = "audio/mpeg" if ext == "mp3" else ("audio/webm" if ext == "webm" else "audio/mp4")
        return direct, ct, dict(entry.get("http_headers") or {})
    return "", "", {}


def _normalize_raw_title_ascii(title: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", str(title or "").lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).replace("đ", "d")
    s = re.sub(r"\b(?:official|mv|audio|video|lyric|lyrics|remix|cover|live|acoustic|karaoke|beat|full|hd|4k|music|visualizer)\b", " ", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return " ".join(s.split())


def _normalize_track_title_key(title: str) -> str:
    """Chuẩn hóa tên bài hát (bỏ dấu, bỏ hậu tố official/lyric/remix) để chặn phát trùng bài cũ."""
    cleaned, _ = _clean_track_meta(title or "", "")
    cleaned_key = _normalize_raw_title_ascii(cleaned)
    raw_key = _normalize_raw_title_ascii(title)
    return cleaned_key if len(cleaned_key) >= 4 else raw_key


def _title_is_excluded(candidate_title: str, excluded_keys: set) -> bool:
    if not candidate_title or not excluded_keys:
        return False
    cand_key = _normalize_track_title_key(candidate_title)
    cand_raw_key = _normalize_raw_title_ascii(candidate_title)
    if not cand_key and not cand_raw_key:
        return False
    for ek_raw in excluded_keys:
        ek = _normalize_track_title_key(ek_raw) if ek_raw else ""
        if not ek:
            continue
        if cand_key == ek or cand_raw_key == ek:
            return True
        if len(ek) >= 5 and (ek in cand_key or ek in cand_raw_key or (cand_key and cand_key in ek)):
            return True
    return False


class UniversalAudioResolver:
    """Bộ phân giải âm thanh động toàn cầu — không dùng danh sách bài hát cố định."""

    CACHE_TTL_SEC = 1080  # 18 phút
    MAX_CACHE_ITEMS = 64

    def __init__(self):
        self._lock = threading.RLock()
        self._tracks = {}       # track_id -> dict
        self._query_index = {}  # norm_query -> (ts, track_id)

    def _evict_expired(self):
        now = time.time()
        expired = [tid for tid, item in self._tracks.items() if (now - item.get("cached_at", 0)) > self.CACHE_TTL_SEC]
        for tid in expired:
            self._tracks.pop(tid, None)
        if len(self._tracks) > self.MAX_CACHE_ITEMS:
            ordered = sorted(self._tracks.items(), key=lambda kv: kv[1].get("cached_at", 0))
            for tid, _ in ordered[: len(self._tracks) - self.MAX_CACHE_ITEMS]:
                self._tracks.pop(tid, None)
        # Evict expired and dangling entries from _query_index to prevent unbounded 24/7 RAM growth
        stale_q = [
            q for q, (ts, tid) in self._query_index.items()
            if (now - ts) > self.CACHE_TTL_SEC or tid not in self._tracks
        ]
        for q in stale_q:
            self._query_index.pop(q, None)
        max_qi = self.MAX_CACHE_ITEMS * 2
        if len(self._query_index) > max_qi:
            ordered_q = sorted(self._query_index.items(), key=lambda kv: kv[1][0])
            for q, _ in ordered_q[: len(self._query_index) - max_qi]:
                self._query_index.pop(q, None)

    def get_cache_stats(self) -> dict:
        with self._lock:
            self._evict_expired()
            return {
                "tracks_cached": len(self._tracks),
                "query_index_cached": len(self._query_index),
                "max_cache_items": self.MAX_CACHE_ITEMS,
            }

    def _store_track(self, track: dict, norm_query: str = "") -> dict:
        with self._lock:
            self._evict_expired()
            track["cached_at"] = time.time()
            tid = track["track_id"]
            self._tracks[tid] = track
            if norm_query:
                self._query_index[norm_query] = (time.time(), tid)
            return dict(track)

    def get_cached_track(self, track_id: str) -> dict | None:
        if not track_id:
            return None
        with self._lock:
            self._evict_expired()
            item = self._tracks.get(track_id)
            return dict(item) if item else None

    @staticmethod
    def _public_payload(track: dict) -> dict:
        tid = track["track_id"]
        return {
            "track_id": tid,
            "title": track.get("title", ""),
            "artist": track.get("artist", ""),
            "duration_sec": int(track.get("duration_sec") or 0),
            "provider": track.get("provider", "yt_audio"),
            "content_type": track.get("content_type", "audio/mp4"),
            "webpage_url": track.get("webpage_url", ""),
            "stream_url": f"/api/media/stream?tid={urllib.parse.quote(tid)}",
            "query": track.get("query", ""),
        }

    def _resolve_via_ytdlp(self, query: str, search_prefix: str = "ytsearch5",
                           exclude_ids: set = None, exclude_titles: set = None, pick_index: int = 0) -> dict | None:
        ydl_mod = _get_yt_dlp()
        if not ydl_mod or not query:
            return None
        excl = set(exclude_ids or set())
        excl_title_keys = {_normalize_track_title_key(t) for t in (exclude_titles or set()) if t}
        excl_title_keys.discard("")
        allow_long = any(k in query.lower() for k in _LONG_MIX_KEYWORDS)

        # Bước 1: Tìm danh sách ứng viên phẳng cực nhanh (~0.8s)
        flat_opts = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "extract_flat": True,
            "socket_timeout": 7,
        }
        ordered_targets = []
        try:
            with ydl_mod.YoutubeDL(flat_opts) as ydl:
                search_res = ydl.extract_info(f"{search_prefix}:{query}", download=False)
            entries = [e for e in (search_res.get("entries") or []) if isinstance(e, dict)] if isinstance(search_res, dict) else []
            preferred = []
            valid = []
            for e in entries:
                eid = str(e.get("id") or "")
                if eid and eid in excl:
                    continue
                if e.get("live_status") == "is_live":
                    continue
                dur = int(e.get("duration") or 0)
                if dur and dur < 25:
                    continue
                if not allow_long and dur and dur > 1800:
                    continue
                e_title = str(e.get("title") or "")
                if _title_is_excluded(e_title, excl_title_keys):
                    continue
                is_comp = bool(_COMPILATION_TITLE_RE.search(e_title))
                if not allow_long and (not is_comp) and (dur == 0 or dur <= 600):
                    preferred.append(e)
                valid.append(e)
            pool = preferred or valid
            if not pool and not excl_title_keys:
                pool = [e for e in entries if str(e.get("id") or "") not in excl] or entries
            if pool:
                start = pick_index % len(pool)
                rotated = pool[start:] + pool[:start]
                for cand in rotated[:3]:
                    u = cand.get("url") or cand.get("webpage_url")
                    if u and not str(u).startswith("http") and search_prefix.startswith("yt"):
                        u = f"https://www.youtube.com/watch?v={cand.get('id')}"
                    if u:
                        ordered_targets.append(u)
        except Exception:
            ordered_targets = []

        if not ordered_targets:
            if excl_title_keys:
                return None
            ordered_targets = [f"{search_prefix[:8]}1:{query}"]

        # Bước 2: Giải mã lần lượt ứng viên đầu tiên cho tới khi lấy được luồng audio trực tiếp (M4A/MP3/WebM, KHÔNG HLS)
        detail_opts = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "format": "bestaudio[protocol^=http][ext=m4a]/bestaudio[protocol^=http][ext=mp3]/bestaudio[protocol^=http]/bestaudio/best",
            "socket_timeout": 8,
        }
        with ydl_mod.YoutubeDL(detail_opts) as ydl:
            for target_url in ordered_targets:
                try:
                    raw = ydl.extract_info(target_url, download=False)
                    info = (raw.get("entries") or [raw])[0] if isinstance(raw, dict) and "entries" in raw else raw
                    if not isinstance(info, dict):
                        continue
                    stream_url, content_type, hdrs = _pick_best_audio_format(info)
                    if not stream_url:
                        continue
                    vid = str(info.get("id") or hashlib.sha1(stream_url.encode("utf-8")).hexdigest()[:12])
                    title, artist = _clean_track_meta(
                        info.get("track") or info.get("title") or query,
                        info.get("artist") or info.get("uploader") or info.get("channel") or "",
                    )
                    return {
                        "track_id": vid,
                        "title": title,
                        "artist": artist,
                        "duration_sec": int(info.get("duration") or 0),
                        "provider": "yt_audio" if search_prefix.startswith("yt") else "soundcloud_audio",
                        "stream_url_upstream": stream_url,
                        "content_type": content_type,
                        "http_headers": hdrs,
                        "webpage_url": info.get("webpage_url") or (target_url if str(target_url).startswith("http") else ""),
                        "query": query,
                    }
                except Exception:
                    continue
        return None

    def _resolve_via_deezer_itunes(self, query: str, exclude_ids: set = None, exclude_titles: set = None, pick_index: int = 0) -> dict | None:
        """Dự phòng động 100% không cần yt-dlp: Deezer MP3 -> iTunes M4A."""
        excl = set(exclude_ids or set())
        excl_title_keys = {_normalize_track_title_key(t) for t in (exclude_titles or set()) if t}
        excl_title_keys.discard("")
        q_enc = urllib.parse.quote(query.strip())

        # 1. Deezer public search API (direct MP3)
        try:
            req = urllib.request.Request(
                f"https://api.deezer.com/search?q={q_enc}&limit=8",
                headers={"User-Agent": "RobotLumi/9.0"},
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            items = [
                it for it in (data.get("data") or [])
                if it.get("preview")
                and f"dz_{it.get('id')}" not in excl
                and not _title_is_excluded(str(it.get("title") or ""), excl_title_keys)
            ]
            if items:
                it = items[pick_index % len(items)]
                tid = f"dz_{it.get('id')}"
                return {
                    "track_id": tid,
                    "title": str(it.get("title") or query)[:90],
                    "artist": str((it.get("artist") or {}).get("name") or "")[:60],
                    "duration_sec": 30,
                    "provider": "deezer_mp3",
                    "stream_url_upstream": it["preview"],
                    "content_type": "audio/mpeg",
                    "http_headers": {"User-Agent": "RobotLumi/9.0"},
                    "webpage_url": it.get("link") or "",
                    "query": query,
                }
        except Exception:
            pass

        # 2. iTunes Search API (direct M4A)
        try:
            req = urllib.request.Request(
                f"https://itunes.apple.com/search?term={q_enc}&media=music&limit=8",
                headers={"User-Agent": "RobotLumi/9.0"},
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            items = [
                it for it in (data.get("results") or [])
                if it.get("previewUrl")
                and f"it_{it.get('trackId')}" not in excl
                and not _title_is_excluded(str(it.get("trackName") or ""), excl_title_keys)
            ]
            if items:
                it = items[pick_index % len(items)]
                tid = f"it_{it.get('trackId')}"
                return {
                    "track_id": tid,
                    "title": str(it.get("trackName") or query)[:90],
                    "artist": str(it.get("artistName") or "")[:60],
                    "duration_sec": 30,
                    "provider": "itunes_m4a",
                    "stream_url_upstream": it["previewUrl"],
                    "content_type": "audio/mp4",
                    "http_headers": {"User-Agent": "RobotLumi/9.0"},
                    "webpage_url": it.get("trackViewUrl") or "",
                    "query": query,
                }
        except Exception:
            pass
        return None

    def resolve_track(self, query: str, exclude_ids=None, exclude_titles=None, pick_index: int = 0, force_refresh: bool = False) -> dict | None:
        """Phân giải động BẤT KỲ tên bài hát / ca sĩ / thể loại / tâm trạng nào thành luồng audio."""
        clean_q = re.sub(r'\s+', ' ', str(query or '')).strip()
        if not clean_q:
            return None
        excl = set(str(x).strip()[:80] for x in list(exclude_ids or [])[:50] if str(x).strip())
        excl_t = set(str(x).strip()[:120] for x in list(exclude_titles or [])[:50] if str(x).strip())
        norm_key = f"{clean_q.lower()}::{pick_index}"

        if not force_refresh and not excl and not excl_t:
            with self._lock:
                self._evict_expired()
                cached_ref = self._query_index.get(norm_key)
                if cached_ref and (time.time() - cached_ref[0]) < self.CACHE_TTL_SEC:
                    hit = self._tracks.get(cached_ref[1])
                    if hit:
                        return self._public_payload(hit)

        # Kiểm thử tự động offline không gọi mạng thật nếu có cờ LUMI_MEDIA_OFFLINE_TEST
        if os.environ.get("LUMI_MEDIA_OFFLINE_TEST") == "1":
            return None

        track = self._resolve_via_ytdlp(clean_q, search_prefix="ytsearch10", exclude_ids=excl, exclude_titles=excl_t, pick_index=pick_index)
        if not track:
            track = self._resolve_via_ytdlp(clean_q, search_prefix="scsearch4", exclude_ids=excl, exclude_titles=excl_t, pick_index=pick_index)
        if not track:
            track = self._resolve_via_deezer_itunes(clean_q, exclude_ids=excl, exclude_titles=excl_t, pick_index=pick_index)
        if not track:
            return None

        stored = self._store_track(track, norm_query="" if (excl or excl_t) else norm_key)
        return self._public_payload(stored)

    def resolve_next_track(self, current_query: str = "", current_artist: str = "",
                           exclude_ids=None, exclude_titles=None, pick_index: int = 1) -> dict | None:
        """Tự động tìm bài kế tiếp KHÁC hẳn bài đang phát (loại cả track_id lẫn tiêu đề trùng)."""
        excl = set(str(x).strip()[:80] for x in list(exclude_ids or [])[:50] if str(x).strip())
        excl_t = set(str(x).strip()[:120] for x in list(exclude_titles or [])[:50] if str(x).strip())
        fallback_seeds = (
            "vpop ballad official mv",
            "nhạc trẻ việt nam hit official mv",
            "nhạc indie việt official audio",
            "acoustic việt nam official mv",
            "us uk pop official audio",
        )
        candidates_q = []
        if current_artist and len(current_artist.strip()) >= 2:
            candidates_q.append(f"{current_artist.strip()} official mv")
        # Chỉ dùng current_query nếu nó mang tính thể loại/khám phá (KHÔNG tìm lại tên 1 bài hát đơn lẻ vừa phát!)
        cq = (current_query or "").strip()
        if cq and len(cq) >= 2 and not _title_is_excluded(cq, {_normalize_track_title_key(t) for t in excl_t if t}):
            candidates_q.append(cq)
        seed_start = (pick_index + len(excl) + len(excl_t)) % len(fallback_seeds)
        for off in range(2):
            candidates_q.append(fallback_seeds[(seed_start + off) % len(fallback_seeds)])

        for idx_q, q_try in enumerate(candidates_q):
            track = self.resolve_track(
                q_try,
                exclude_ids=excl,
                exclude_titles=excl_t,
                pick_index=pick_index + idx_q,
                force_refresh=True,
            )
            if track:
                return track
        return None

    def _refresh_track_upstream(self, track: dict) -> dict | None:
        """Làm mới URL luồng upstream nếu đường dẫn ký trước đó hết hạn (HTTP 403/410)."""
        target = track.get("webpage_url") or track.get("query")
        if not target:
            return None
        ydl_mod = _get_yt_dlp()
        if ydl_mod and str(target).startswith("http"):
            opts = {
                "quiet": True,
                "no_warnings": True,
                "noplaylist": True,
                "format": "bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio/best",
                "socket_timeout": 8,
            }
            try:
                with ydl_mod.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(target, download=False)
                if isinstance(info, dict):
                    s_url, ct, hdrs = _pick_best_audio_format(info)
                    if s_url:
                        updated = dict(track)
                        updated["stream_url_upstream"] = s_url
                        updated["content_type"] = ct
                        updated["http_headers"] = hdrs
                        return self._store_track(updated)
            except Exception:
                pass
        if track.get("query"):
            pub = self.resolve_track(track["query"], force_refresh=True)
            if pub:
                return self.get_cached_track(pub["track_id"])
        return None

    def open_upstream_stream(self, track_id: str = None, query: str = None, range_header: str = None):
        """
        Mở luồng âm thanh upstream với hỗ trợ đầy đủ HTTP Range (tua tới/lui mượt trên thanh MP3).
        Trả về (status_code, response_headers_dict, urllib_response) hoặc (None, None, None).
        """
        track = self.get_cached_track(track_id) if track_id else None
        if not track and query:
            pub = self.resolve_track(query)
            if pub:
                track = self.get_cached_track(pub["track_id"])
        if not track or not track.get("stream_url_upstream"):
            return None, None, None

        for attempt in range(2):
            upstream_url = str(track.get("stream_url_upstream") or "").strip()
            try:
                from lumi_os.runtime.security import validate_outbound_url as _val_url
                ok_u, _reason = _val_url(upstream_url, allow_loopback=False)
                if not ok_u:
                    return 403, None, None
            except Exception:
                if not upstream_url.startswith(("http://", "https://")):
                    return 403, None, None
            hdrs = dict(track.get("http_headers") or {})
            hdrs.setdefault(
                "User-Agent",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            )
            if range_header and re.fullmatch(r"bytes=\d*-\d*(?:,\s*\d*-\d*)*", str(range_header).strip()):
                hdrs["Range"] = str(range_header).strip()
            try:
                req = urllib.request.Request(upstream_url, headers=hdrs)
                resp = urllib.request.urlopen(req, timeout=12.0)
                out_headers = {
                    "Content-Type": resp.headers.get("Content-Type") or track.get("content_type") or "audio/mp4",
                    "Accept-Ranges": "bytes",
                    "Cache-Control": "no-store",
                }
                if resp.headers.get("Content-Length"):
                    out_headers["Content-Length"] = resp.headers.get("Content-Length")
                if resp.headers.get("Content-Range"):
                    out_headers["Content-Range"] = resp.headers.get("Content-Range")
                return resp.status, out_headers, resp
            except urllib.error.HTTPError as he:
                if attempt == 0 and he.code in (403, 404, 410):
                    refreshed = self._refresh_track_upstream(track)
                    if refreshed:
                        track = refreshed
                        continue
                return he.code, None, None
            except Exception:
                return None, None, None
        return None, None, None


UNIVERSAL_AUDIO_RESOLVER = UniversalAudioResolver()
