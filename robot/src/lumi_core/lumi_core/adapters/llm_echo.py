"""Nhà cung cấp 'echo': CHỈ ĐỂ THỬ ĐƯỜNG ỐNG. Đây KHÔNG phải AI."""
import json

from lumi_core.adapters.llm_base import LlmClient


class EchoLlm(LlmClient):
    name = 'echo'

    def reply(self, system, history, user, max_tokens=200, lang=''):
        text = '[echo:%s] %s' % (lang or '?', user)
        return json.dumps({'reply_text': text, 'reply_lang': lang or 'vi', 'intent': 'unknown',
                           'kb_ids': [], 'needs_clarification': False}, ensure_ascii=False)
