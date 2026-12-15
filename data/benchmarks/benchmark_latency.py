import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
import time
import urllib.error
import urllib.request
import urllib.parse
import json
import statistics


def run_benchmarks(base_url: str = None):
    base_url = (base_url or os.environ.get("LUMI_BASE_URL") or f"http://127.0.0.1:{os.environ.get('UI_PORT', '8085')}").rstrip("/")
    test_queries = [
        ("Hôm nay ngày bao nhiêu?", "DATETIME"),
        ("Mở bài Nơi này có anh", "MEDIA"),
        ("Tính 25 nhân 4", "MATH"),
        ("Tìm thông tin mới nhất về Bitcoin", "WEB_SEARCH"),
        ("Giải thích AI Agent là gì", "KNOWLEDGE")
    ]

    print("=" * 65)
    print(f"GIAI ĐOẠN 1: ĐO ĐẠC ĐỘ TRỄ THỰC TẾ ({base_url})")
    print("=" * 65)

    chat_times = []
    nlu_times = []
    tts_first_times = []
    tts_cached_times = []

    for query, cat in test_queries:
        # 1. Đo HTTP POST /api/chat
        t0 = time.perf_counter()
        req = urllib.request.Request(
            f'{base_url}/api/chat',
            data=json.dumps({'text': query, 'lang': 'vi'}).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode('utf-8'))
        except urllib.error.URLError as exc:
            print(f"[!] Không kết nối được tới {base_url} ({exc}). Hãy chạy 'python3 main.py 2' trước.")
            return False
        t_chat = (time.perf_counter() - t0) * 1000
        nlu_ms = (data.get("timings_ms") or {}).get("nlu_ms", 0)
        chat_times.append(t_chat)
        nlu_times.append(nlu_ms)
        reply_text = data.get("text", "") or data.get("reply", "")

        # 2. Đo TTS lần đầu (Uncached)
        t_tts0 = time.perf_counter()
        url = f"{base_url}/api/tts?lang=vi&gender=nam&style=adam&text={urllib.parse.quote(reply_text)}"
        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                audio_bytes = resp.read()
            t_tts = (time.perf_counter() - t_tts0) * 1000
            tts_first_times.append(t_tts)

            # 3. Đo TTS lần 2 (In-memory cached)
            t_tts_c0 = time.perf_counter()
            with urllib.request.urlopen(url, timeout=15) as resp:
                _ = resp.read()
            t_tts_cached = (time.perf_counter() - t_tts_c0) * 1000
            tts_cached_times.append(t_tts_cached)
        except Exception as exc:
            audio_bytes = b""
            t_tts = 0.0
            t_tts_cached = 0.0
            print(f"   [!] Bỏ qua đo TTS ({exc})")

        print(f"[{cat}] Q: '{query}'")
        print(f"   - NLU Engine: {nlu_ms:.2f} ms")
        print(f"   - HTTP /api/chat Roundtrip: {t_chat:.2f} ms")
        print(f"   - TTS Network/Synthesis: {t_tts:.2f} ms (Audio size: {len(audio_bytes):,} bytes)")
        print(f"   - TTS In-memory Cached: {t_tts_cached:.2f} ms")
        print(f"   - Tổng thời gian tuần tự (Chat + TTS): {t_chat + t_tts:.2f} ms")
        print("-" * 65)

    def _p95(vals):
        s = sorted(vals)
        return s[min(len(s) - 1, int(len(s) * 0.95))]

    print("\n" + "=" * 65)
    print("TỔNG HỢP PHÂN VỊ ĐỘ TRỄ (BENCHMARK SUMMARY):")
    print("=" * 65)
    print(f"1. NLU Processing : Trung bình: {statistics.mean(nlu_times):.2f} ms | Max: {max(nlu_times):.2f} ms")
    print(f"2. /api/chat HTTP : P50: {statistics.median(chat_times):.2f} ms | P95: {_p95(chat_times):.2f} ms | Max: {max(chat_times):.2f} ms")
    if tts_first_times:
        print(f"3. TTS Synthesis  : P50: {statistics.median(tts_first_times):.2f} ms | P95: {_p95(tts_first_times):.2f} ms | Max: {max(tts_first_times):.2f} ms")
    if tts_cached_times:
        print(f"4. TTS Cached     : Trung bình: {statistics.mean(tts_cached_times):.2f} ms | P95: {_p95(tts_cached_times):.2f} ms")
    print("=" * 65)
    return True


if __name__ == "__main__":
    sys.exit(0 if run_benchmarks() else 1)
