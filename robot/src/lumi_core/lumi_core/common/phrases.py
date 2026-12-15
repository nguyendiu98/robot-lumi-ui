"""Câu cố định (báo lỗi, chưa nghe rõ, câu đệm) cho 5 ngôn ngữ + chuẩn hóa mã ngôn ngữ."""

DEFAULT_LANG = 'vi'
SUPPORTED = ('vi', 'en', 'ja', 'ko', 'zh')

PHRASES = {
    'no_network': {
        'vi': 'Xin lỗi, mình đang mất kết nối mạng. Bạn vui lòng thử lại sau nhé.',
        'en': "Sorry, I've lost my network connection. Please try again in a moment.",
        'ja': '申し訳ありません。ネットワークに接続できません。しばらくしてからもう一度お試しください。',
        'ko': '죄송합니다. 네트워크 연결이 끊어졌습니다. 잠시 후 다시 시도해 주세요.',
        'zh': '抱歉，网络连接已断开，请稍后再试。',
    },
    'didnt_hear': {
        'vi': 'Mình chưa nghe rõ, bạn nói lại giúp mình nhé.',
        'en': "Sorry, I didn't catch that. Could you say it again?",
        'ja': 'すみません、よく聞こえませんでした。もう一度お願いします。',
        'ko': '죄송해요, 잘 못 들었어요. 다시 한번 말씀해 주시겠어요?',
        'zh': '抱歉，我没听清楚，能请您再说一遍吗？',
    },
    'generic': {
        'vi': 'Xin lỗi, đã có lỗi xảy ra. Bạn thử lại giúp mình nhé.',
        'en': 'Sorry, something went wrong. Please try again.',
        'ja': '申し訳ありません。エラーが発生しました。もう一度お試しください。',
        'ko': '죄송합니다. 오류가 발생했습니다. 다시 시도해 주세요.',
        'zh': '抱歉，发生了一些错误，请再试一次。',
    },
    'filler': {
        'vi': 'Để mình xem nhé.',
        'en': 'Let me check.',
        'ja': '少々お待ちください。',
        'ko': '잠시만요, 확인해 볼게요.',
        'zh': '请稍等，我来帮您查询一下。',
    },
}

_ALIASES = {
    'vie': 'vi', 'vn': 'vi', 'vietnamese': 'vi',
    'eng': 'en', 'english': 'en',
    'jpn': 'ja', 'jp': 'ja', 'japanese': 'ja',
    'kor': 'ko', 'kr': 'ko', 'korean': 'ko',
    'zho': 'zh', 'chi': 'zh', 'cmn': 'zh', 'cn': 'zh', 'chinese': 'zh', 'mandarin': 'zh',
}


def normalize_lang(code, default=DEFAULT_LANG):
    """'vi-VN' -> 'vi', 'ja_JP' -> 'ja', 'KOR' -> 'ko', 'vietnamese' -> 'vi'. Rỗng/None -> default."""
    if not code or not isinstance(code, str):
        return default
    base = code.strip().lower().replace('_', '-').split('-')[0]
    base = _ALIASES.get(base, base)
    return base or default


def phrase(kind, lang):
    """Câu cố định theo loại và ngôn ngữ; ngôn ngữ lạ thì dùng tiếng Việt."""
    table = PHRASES.get(kind, PHRASES['generic'])
    return table.get(normalize_lang(lang), table[DEFAULT_LANG])
