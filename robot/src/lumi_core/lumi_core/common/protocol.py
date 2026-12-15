"""Tạo và kiểm tra thông điệp JSON (phiên bản 1). Logic thuần, KHÔNG phụ thuộc ROS."""
import json
import time
from typing import Any, Dict, Optional

VERSION = 1
MODES = ('qa', 'translate', 'practice')
PLAYER_STATUSES = ('started', 'finished', 'error')
VALID_STATES = ('IDLE', 'LISTENING', 'THINKING', 'SPEAKING', 'ERROR')

# Các trường bắt buộc cho từng loại thông điệp (xem tài liệu 03, mục 6)
REQUIRED = {
    'utterance': ('v', 'id', 'path'),
    'stt_result': ('v', 'id', 'lang'),
    'reply': ('v', 'id', 'lang'),
    'tts_audio': ('v', 'id', 'path', 'lang'),
    'player_status': ('v', 'id', 'status'),
    'state': ('v', 'state'),
    'vad': ('v', 'speech'),
    'heartbeat': ('v', 'node', 'ts'),
    'cmd_mode': ('v', 'mode'),
    'cmd_say': ('v', 'text'),
    'cmd_estop': ('v', 'stop'),
}


class ProtocolError(ValueError):
    """Thông điệp sai khuôn dạng."""


def dumps(data: Dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def loads(text: str) -> Dict[str, Any]:
    try:
        obj = json.loads(text)
    except (TypeError, ValueError) as exc:
        raise ProtocolError('JSON không hợp lệ: %s' % exc)
    if not isinstance(obj, dict):
        raise ProtocolError('JSON phải là một đối tượng')
    return obj


def validate(kind: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Kiểm tra trường bắt buộc và giá trị liệt kê. Trả lại chính `data` nếu hợp lệ."""
    if kind not in REQUIRED:
        raise ProtocolError('loại thông điệp lạ: %s' % kind)
    missing = [k for k in REQUIRED[kind] if k not in data]
    if missing:
        raise ProtocolError('%s thiếu trường: %s' % (kind, ', '.join(missing)))
    if isinstance(data['v'], bool) or data['v'] != VERSION:
        raise ProtocolError('phiên bản không hỗ trợ: %r' % (data['v'],))
    if kind == 'state' and data['state'] not in VALID_STATES:
        raise ProtocolError('state lạ: %r' % (data['state'],))
    if kind == 'player_status' and data['status'] not in PLAYER_STATUSES:
        raise ProtocolError('status lạ: %r' % (data['status'],))
    if kind == 'cmd_mode' and data['mode'] not in MODES:
        raise ProtocolError('mode lạ: %r' % (data['mode'],))
    return data


def new_turn_id(seq: int, now: Optional[float] = None) -> str:
    """Mã lượt hội thoại: t-YYYYMMDD-HHMMSS-NNNN (giờ địa phương)."""
    stamp = time.strftime('%Y%m%d-%H%M%S', time.localtime(time.time() if now is None else now))
    return 't-%s-%04d' % (stamp, seq)


def make_utterance(turn_id, path, t0, t1, rate=16000, dur_s=None):
    return {'v': VERSION, 'id': turn_id, 'path': path, 'rate': rate,
            'dur_s': dur_s if dur_s is not None else round(t1 - t0, 2), 't0': t0, 't1': t1}


def make_stt_result(turn_id, text, lang, conf, provider, t0=None, t1=None, t2=None, error=None):
    return {'v': VERSION, 'id': turn_id, 'text': text, 'lang': lang, 'conf': conf,
            'provider': provider, 't0': t0, 't1': t1, 't2': t2, 'error': error}


def make_reply(turn_id, text, lang, mode, intent=None, kb_ids=None, provider=None, t3=None, error=None):
    return {'v': VERSION, 'id': turn_id, 'text': text, 'lang': lang, 'mode': mode,
            'intent': intent, 'kb_ids': kb_ids or [], 'provider': provider, 't3': t3, 'error': error}


def make_tts_audio(turn_id, path, lang, t4):
    return {'v': VERSION, 'id': turn_id, 'path': path, 'lang': lang, 't4': t4}


def make_player_status(turn_id, status, t5=None):
    return {'v': VERSION, 'id': turn_id, 'status': status, 't5': t5}


def make_state(state, mode='qa', ts=None, detail=''):
    return {'v': VERSION, 'state': state, 'mode': mode,
            'ts': time.time() if ts is None else ts, 'detail': detail}


def make_vad(speech, ts=None, discard=False):
    return {'v': VERSION, 'speech': bool(speech), 'discard': bool(discard),
            'ts': time.time() if ts is None else ts}


def make_heartbeat(node, ts=None, cpu_temp_c=None, uptime_s=None):
    return {'v': VERSION, 'node': node, 'ts': time.time() if ts is None else ts,
            'cpu_temp_c': cpu_temp_c, 'uptime_s': uptime_s}
