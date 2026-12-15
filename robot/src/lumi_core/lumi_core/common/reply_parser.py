"""Đọc và kiểm tra câu trả lời JSON của LLM (tài liệu 08, mục 3.1). Logic thuần."""
import json
import re

from lumi_core.common.phrases import normalize_lang

INTENTS = ('campus_info', 'translate', 'practice', 'smalltalk', 'unknown')


class ReplyParseError(ValueError):
    pass


_THINK_TAG_RE = re.compile(r'<\s*(?:think|thought|reasoning)\s*>[\s\S]*?<\s*/\s*(?:think|thought|reasoning)\s*>', re.IGNORECASE)


def extract_json_object(text):
    """Lấy đối tượng JSON {...} cân bằng đầu tiên trong text (gỡ rào ```json & thẻ <think>)."""
    if not isinstance(text, str):
        raise ReplyParseError('không phải chuỗi')
    cleaned = _THINK_TAG_RE.sub('', text[:65536])
    start = cleaned.find('{')
    if start < 0:
        raise ReplyParseError('không có đối tượng JSON')
    depth, in_str, esc = 0, False, False
    for i in range(start, len(cleaned)):
        ch = cleaned[i]
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return cleaned[start:i + 1]
    raise ReplyParseError('JSON không cân bằng')


def parse_reply(raw, default_lang='vi'):
    """Trả dict chuẩn hóa: reply_text, reply_lang, intent, kb_ids, needs_clarification."""
    try:
        obj = json.loads(extract_json_object(raw))
    except json.JSONDecodeError as exc:
        raise ReplyParseError('JSON hỏng: %s' % exc)
    if not isinstance(obj, dict):
        raise ReplyParseError('đối tượng JSON không phải dict')
    text = obj.get('reply_text')
    if not isinstance(text, str) or not text.strip():
        raise ReplyParseError('thiếu reply_text')
    intent = obj.get('intent')
    raw_kb = obj.get('kb_ids')
    if isinstance(raw_kb, (list, tuple)):
        kb_ids = [i for i in raw_kb if isinstance(i, int) and not isinstance(i, bool)]
    else:
        kb_ids = []
    return {
        'reply_text': text.strip(),
        'reply_lang': normalize_lang(obj.get('reply_lang'), default=normalize_lang(default_lang)),
        'intent': intent if intent in INTENTS else 'unknown',
        'kb_ids': kb_ids,
        'needs_clarification': bool(obj.get('needs_clarification', False)),
    }


_SENT_END = re.compile(
    r'(?:(?<=[。！？])\s*|'
    r'(?<!\bDr\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bSt\.)(?<!\bTS\.)(?<!\bGS\.)'
    r'(?<!\bMrs\.)(?<!\bThS\.)(?<!\bPGS\.)(?<!\bProf\.)'
    r'(?<=[.!?])\s+)'
)


def shorten(text, max_sentences=2):
    """Giữ tối đa max_sentences câu đầu (để TTS không đọc quá dài)."""
    cleaned = (text or '').strip()
    if not cleaned:
        return ''
    parts = [p.strip() for p in _SENT_END.split(cleaned) if p and p.strip()]
    return ' '.join(parts[:max_sentences]) if parts else cleaned
