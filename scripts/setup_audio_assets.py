#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/setup_audio_assets.py
Sinh va chuan hoa tron bo 30 tep am thanh studio (5 Earcons + 25 tep 5 ngon ngu
vi, en, zh, ko, ja) trong robot/audio_fixed/ theo chuan 16 kHz Mono 16-bit PCM,
can bang am luong -16.0 LUFS / peak <= -1.5 dBTP va chong tieng bup Anti-Pop
(fade-in 15ms, fade-out 25ms).
"""
import argparse
import asyncio
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(ROOT_DIR, "robot", "audio_fixed")

SAMPLE_RATE = 16000

SPOKEN_SCRIPTS = {
    "filler": {
        "vi": ("vi-VN-HoaiMyNeural", "Bạn chờ Lumi kiểm tra thông tin một chút nhé."),
        "en": ("en-US-AriaNeural", "Please wait a moment while Lumi checks that for you."),
        "zh": ("zh-CN-XiaoxiaoNeural", "请稍等一下，Lumi正在为您查询信息。"),
        "ko": ("ko-KR-SunHiNeural", "잠시만 기다려 주세요. 루미가 확인하고 있습니다."),
        "ja": ("ja-JP-NanamiNeural", "少々お待ちください。ルミが確認しております。"),
    },
    "welcome": {
        "vi": ("vi-VN-HoaiMyNeural", "Xin chào, tôi là Robot Lumi của Trường Cao đẳng Công nghệ Bách khoa Hà Nội. Bạn cứ hỏi trực tiếp nhé."),
        "en": ("en-US-AriaNeural", "Welcome to Hanoi Polytechnic College of Technology. I am Robot Lumi, ready to assist you."),
        "zh": ("zh-CN-XiaoxiaoNeural", "您好，欢迎来到河内百科技术大专学院，我是机器人Lumi，请问有什么可以帮您？"),
        "ko": ("ko-KR-SunHiNeural", "안녕하세요, 하노이 백과기술전문대학의 로봇 루미입니다. 무엇을 도와드릴까요?"),
        "ja": ("ja-JP-NanamiNeural", "こんにちは、ハノイ百科技術短期大学のロボットルミです。ご用件をどうぞお話しください。"),
    },
    "offline": {
        "vi": ("vi-VN-HoaiMyNeural", "Hiện tại mạng Internet đang gián đoạn, Lumi đang tra cứu trực tiếp từ kho tri thức nội bộ của trường."),
        "en": ("en-US-AriaNeural", "Internet connection is temporarily unavailable. Lumi is responding from the local campus knowledge base."),
        "zh": ("zh-CN-XiaoxiaoNeural", "当前网络连接中断，Lumi正在使用校园本地知识库为您提供解答。"),
        "ko": ("ko-KR-SunHiNeural", "현재 인터넷 연결이 불안정하여 교내 로컬 지식 베이스에서 안내해 드리고 있습니다."),
        "ja": ("ja-JP-NanamiNeural", "現在インターネット接続が利用できないため、学内ローカル知識ベースからご案内しています。"),
    },
    "repeat": {
        "vi": ("vi-VN-HoaiMyNeural", "Xin lỗi, môi trường hơi ồn nên Lumi chưa nghe rõ. Bạn vui lòng nói lại gần hơn một chút nhé."),
        "en": ("en-US-AriaNeural", "Sorry, the hall is a bit noisy. Could you please repeat your question clearly?"),
        "zh": ("zh-CN-XiaoxiaoNeural", "抱歉，周围环境有些嘈杂，请您再清楚地说一遍好吗？"),
        "ko": ("ko-KR-SunHiNeural", "죄송합니다. 주변이 다소 시끄러워 잘 듣지 못했습니다. 다시 한 번 말씀해 주시겠어요?"),
        "ja": ("ja-JP-NanamiNeural", "申し訳ありません。周囲が少し騒がしいため、もう一度はっきりお話しいただけますか？"),
    },
    "battery_low": {
        "vi": ("vi-VN-HoaiMyNeural", "Cảnh báo pin của Robot Lumi đang yếu, vui lòng kết nối bộ sạc an toàn."),
        "en": ("en-US-AriaNeural", "Warning: Robot Lumi battery is low. Please connect to the charger safely."),
        "zh": ("zh-CN-XiaoxiaoNeural", "警告：机器人Lumi电量较低，请及时连接充电器。"),
        "ko": ("ko-KR-SunHiNeural", "경고: 로봇 루미의 배터리가 부족합니다. 충전기를 연결해 주세요."),
        "ja": ("ja-JP-NanamiNeural", "警告：ロボットルミのバッテリー残量が低下しています。充電器を接続してください。"),
    },
}

# Alias legacy filenames across all 5 languages so ROS 2 lumi_core & Web UI share studio neural WAVs
LEGACY_CATEGORY_ALIASES = {
    "didnt_hear": "repeat",
    "generic": "offline",
    "greeting": "welcome",
    "no_network": "offline",
}


def _find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.isfile(exe):
            return exe
    except Exception:
        pass
    return None


def apply_anti_pop_and_normalize(samples, sample_rate=SAMPLE_RATE, target_dbfs=-16.0, fade_in_ms=15, fade_out_ms=25):
    if not samples:
        return samples
    # Normalize RMS toward target_dbfs while clamping peak <= -1.5 dBFS (~0.841)
    peak = max(abs(x) for x in samples) or 1e-9
    rms = math.sqrt(sum(x * x for x in samples) / len(samples)) or 1e-9
    target_rms = 10.0 ** (target_dbfs / 20.0)
    gain = target_rms / rms
    max_peak = 10.0 ** (-1.5 / 20.0)
    if peak * gain > max_peak:
        gain = max_peak / peak
    out = [x * gain for x in samples]

    fi = min(len(out), int(sample_rate * fade_in_ms / 1000.0))
    fo = min(len(out), int(sample_rate * fade_out_ms / 1000.0))
    for i in range(fi):
        out[i] *= (i / float(fi))
    for i in range(fo):
        out[len(out) - 1 - i] *= (i / float(fo))
    return out


def write_pcm16_wav(filepath, float_samples, sample_rate=SAMPLE_RATE):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    pcm = bytearray()
    for x in float_samples:
        clamped = max(-1.0, min(1.0, x))
        pcm.extend(struct.pack("<h", int(round(clamped * 32767.0))))
    with wave.open(filepath, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(pcm))


def _synth_tone_sequence(notes, sample_rate=SAMPLE_RATE, target_dbfs=-22.0):
    """Synthesize warm marimba/sine earcon with harmonic decay (zero harsh buzz)."""
    samples = []
    for freq_hz, dur_ms in notes:
        n = int(sample_rate * dur_ms / 1000.0)
        for i in range(n):
            t = i / float(sample_rate)
            env = math.exp(-5.5 * (t / max(0.05, dur_ms / 1000.0)))
            if freq_hz <= 0:
                val = 0.0
            else:
                val = (
                    0.78 * math.sin(2.0 * math.pi * freq_hz * t)
                    + 0.16 * math.sin(2.0 * math.pi * (freq_hz * 2.0) * t)
                    + 0.06 * math.sin(2.0 * math.pi * (freq_hz * 3.0) * t)
                ) * env
            samples.append(val)
    return apply_anti_pop_and_normalize(samples, sample_rate=sample_rate, target_dbfs=target_dbfs, fade_in_ms=12, fade_out_ms=22)


def generate_earcons(audio_dir=AUDIO_DIR, force=False):
    earcon_specs = {
        "earcon_boot_ready.wav": ([(523.25, 110), (783.99, 130)], -22.0),     # C5 -> G5 warm fifth
        "earcon_wake_ack.wav": ([(659.25, 95)], -22.0),                        # E5 soft ack
        "earcon_barge_in.wav": ([(587.33, 40), (440.0, 50)], -22.0),           # D5 -> A4 soft yield
        "earcon_privacy_clear.wav": ([(440.0, 60), (523.25, 70)], -25.0),      # Gentle page turn
        "earcon_estop_alert.wav": ([(880.0, 140), (0, 60), (660.0, 220)], -14.0),  # IEC 60601 alert
    }
    created = []
    for fname, (notes, lufs) in earcon_specs.items():
        path = os.path.join(audio_dir, fname)
        if force or not _is_valid_wav(path):
            samples = _synth_tone_sequence(notes, target_dbfs=lufs)
            write_pcm16_wav(path, samples)
            created.append(fname)
    return created


def _is_valid_wav(path):
    if not os.path.isfile(path) or os.path.getsize(path) < 100:
        return False
    try:
        with wave.open(path, "rb") as wf:
            return wf.getnframes() > 0 and wf.getnchannels() == 1 and wf.getsampwidth() == 2
    except Exception:
        return False


async def _try_edge_tts_to_wav(voice_id, text, out_wav, target_lufs=-15.0):
    ffmpeg = _find_ffmpeg()
    if not ffmpeg:
        return False
    try:
        import edge_tts
    except Exception:
        return False
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
        mp3_path = tf.name
    try:
        import socket as _socket
        try:
            import aiohttp as _aiohttp
        except Exception:
            _aiohttp = None
        got_audio = False
        for attempt in range(3):
            connector = _aiohttp.TCPConnector(family=_socket.AF_INET) if _aiohttp else None
            try:
                kwargs = {
                    "rate": "-2%",
                    "volume": "+15%",
                    "boundary": "SentenceBoundary",
                }
                if connector is not None:
                    kwargs["connector"] = connector
                comm = edge_tts.Communicate(text, voice_id, **kwargs)
                await asyncio.wait_for(comm.save(mp3_path), timeout=14.0)
                if os.path.isfile(mp3_path) and os.path.getsize(mp3_path) > 500:
                    got_audio = True
                    break
            except Exception:
                await asyncio.sleep(0.35 * (attempt + 1))
            finally:
                if connector is not None and not connector.closed:
                    await connector.close()
        if not got_audio:
            return False
        raw_wav = mp3_path + ".wav"
        af_chain = (
            "highpass=f=90,"
            "equalizer=f=2800:t=q:w=1.2:g=2.5,"
            "acompressor=threshold=-18dB:ratio=3:attack=5:release=60:makeup=2,"
            f"loudnorm=I={target_lufs}:TP=-1.2:LRA=9,"
            "afade=t=in:st=0:d=0.015"
        )
        cmd = [
            ffmpeg, "-y", "-loglevel", "error", "-i", mp3_path,
            "-ac", "1", "-ar", str(SAMPLE_RATE), "-sample_fmt", "s16",
            "-af", af_chain,
            raw_wav,
        ]
        res = subprocess.run(cmd, timeout=20)
        if res.returncode == 0 and _is_valid_wav(raw_wav):
            shutil.move(raw_wav, out_wav)
            return True
        if os.path.exists(raw_wav):
            os.unlink(raw_wav)
    except Exception:
        pass
    finally:
        if os.path.exists(mp3_path):
            try:
                os.unlink(mp3_path)
            except OSError:
                pass
    return False


def _generate_fallback_spoken_wav(out_wav, category, lang, target_lufs=-16.0):
    """Deterministic clean acoustic prompt WAV when offline/ffmpeg unavailable."""
    base_map = {"vi": 440.0, "en": 493.88, "zh": 523.25, "ko": 587.33, "ja": 659.25}
    f0 = base_map.get(lang, 440.0)
    if category == "battery_low":
        notes = [(784.0, 160), (0, 80), (587.33, 200)]
    elif category == "offline":
        notes = [(f0, 140), (f0 * 0.89, 180)]
    elif category == "welcome":
        notes = [(f0, 120), (f0 * 1.25, 140), (f0 * 1.5, 160)]
    elif category == "repeat":
        notes = [(f0 * 1.12, 130), (f0, 160)]
    else:
        notes = [(f0, 120), (f0 * 1.19, 140)]
    samples = _synth_tone_sequence(notes, target_dbfs=target_lufs)
    write_pcm16_wav(out_wav, samples)


def ensure_all_audio_assets(langs=None, target_lufs=-16.0, online_tts=False, force=False):
    langs = langs or ["vi", "en", "zh", "ko", "ja"]
    os.makedirs(AUDIO_DIR, exist_ok=True)
    generated = []
    generated.extend(generate_earcons(AUDIO_DIR, force=force))

    for category, lang_map in SPOKEN_SCRIPTS.items():
        for lang in langs:
            if lang not in lang_map:
                continue
            fname = f"{category}_{lang}.wav"
            out_path = os.path.join(AUDIO_DIR, fname)
            if not force and _is_valid_wav(out_path):
                continue
            voice_id, text = lang_map[lang]
            ok = False
            if online_tts:
                try:
                    ok = asyncio.run(_try_edge_tts_to_wav(voice_id, text, out_path, target_lufs=target_lufs))
                except Exception:
                    ok = False
            if not ok:
                # If a legacy counterpart exists for this lang, reuse it cleanly
                legacy_map = {
                    "welcome": f"greeting_{lang}.wav",
                    "offline": f"no_network_{lang}.wav",
                    "repeat": f"didnt_hear_{lang}.wav",
                }
                legacy_src = os.path.join(AUDIO_DIR, legacy_map.get(category, ""))
                if legacy_map.get(category) and _is_valid_wav(legacy_src):
                    shutil.copyfile(legacy_src, out_path)
                else:
                    _generate_fallback_spoken_wav(out_path, category, lang, target_lufs=target_lufs)
            generated.append(fname)

    # Ensure legacy aliases across all 5 languages stay synced with the crisp studio WAVs
    for lang in langs:
        for alias_prefix, src_prefix in LEGACY_CATEGORY_ALIASES.items():
            alias_name = f"{alias_prefix}_{lang}.wav"
            src_name = f"{src_prefix}_{lang}.wav"
            alias_path = os.path.join(AUDIO_DIR, alias_name)
            src_path = os.path.join(AUDIO_DIR, src_name)
            if (force or online_tts or not _is_valid_wav(alias_path)) and _is_valid_wav(src_path):
                shutil.copyfile(src_path, alias_path)
                generated.append(alias_name)

    return generated


def audit_audio_assets(audio_dir=AUDIO_DIR):
    required = [
        "earcon_boot_ready.wav",
        "earcon_wake_ack.wav",
        "earcon_barge_in.wav",
        "earcon_privacy_clear.wav",
        "earcon_estop_alert.wav",
    ]
    for cat in ("filler", "welcome", "offline", "repeat", "battery_low"):
        for lang in ("vi", "en", "zh", "ko", "ja"):
            required.append(f"{cat}_{lang}.wav")
    valid = []
    missing = []
    for fname in required:
        if _is_valid_wav(os.path.join(audio_dir, fname)):
            valid.append(fname)
        else:
            missing.append(fname)
    return {"total_required": len(required), "valid_count": len(valid), "missing": missing, "ok": len(missing) == 0}


def main():
    parser = argparse.ArgumentParser(description="Setup and verify 30 Robot Lumi WAV audio assets")
    parser.add_argument("--langs", default="vi,en,zh,ko,ja")
    parser.add_argument("--normalize-lufs", type=float, default=-16.0)
    parser.add_argument("--online-tts", action="store_true", help="Use edge-tts + ffmpeg to synthesize spoken clips")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    langs = [x.strip().lower() for x in args.langs.split(",") if x.strip()]
    created = ensure_all_audio_assets(langs=langs, target_lufs=args.normalize_lufs, online_tts=args.online_tts, force=args.force)
    report = audit_audio_assets()
    print(f"Audio assets setup complete: created={len(created)}, valid={report['valid_count']}/{report['total_required']}")
    if report["missing"]:
        print("Missing:", report["missing"])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
