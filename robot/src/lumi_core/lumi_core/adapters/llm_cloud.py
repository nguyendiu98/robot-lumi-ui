"""Adapter LLM đám mây (Gemini / OpenAI API) với định dạng JSON bắt buộc (tài liệu 08)."""
import os
import json
import urllib.error
import urllib.request
import urllib.parse
from lumi_core.adapters.llm_base import LlmClient, LlmError


class CloudLlm(LlmClient):
    """Adapter gọi LLM qua REST API (Gemini / OpenAI). Cấm bịa câu trả lời khi thiếu khóa/lỗi."""

    def __init__(self, api_key: str = None, model: str = None, provider: str = 'cloud', timeout_s: float = None):
        self.provider = (provider or 'cloud').strip().lower()
        self.api_key = (
            api_key
            or os.getenv('LLM_API_KEY')
            or os.getenv('GEMINI_API_KEY')
            or os.getenv('OPENAI_API_KEY')
            or ''
        ).strip()
        env_model = (os.getenv('LLM_MODEL') or os.getenv('GEMINI_MODEL') or '').strip()
        if model:
            self.model = model.strip()
        elif env_model:
            self.model = env_model
        elif self.provider == 'openai' or self.api_key.startswith('sk-'):
            self.model = 'gpt-4o-mini'
        else:
            self.model = 'models/gemini-4-hydrogen'
        try:
            self.timeout_s = float(timeout_s if timeout_s is not None else (os.getenv('LLM_TIMEOUT_S') or 12.0))
        except (TypeError, ValueError):
            self.timeout_s = 12.0

    def reply(self, system: str, history: list, user: str, max_tokens: int = 200, lang: str = '') -> str:
        if not self.api_key:
            raise LlmError('Thiếu LLM_API_KEY trong .env. Vui lòng cấu hình khóa trước khi gọi LLM.')

        endpoint = (os.getenv('LLM_ENDPOINT') or '').strip()
        use_gemini = (
            not endpoint
            and self.provider != 'openai'
            and not self.api_key.startswith('sk-')
            and (self.provider == 'gemini' or self.api_key.startswith(('AIza', 'AQ.')) or 'gemini' in self.model.lower())
        )
        if use_gemini:
            return self._call_gemini(system, history, user, max_tokens)
        return self._call_openai_compatible(system, history, user, max_tokens)

    def _call_gemini(self, system: str, history: list, user: str, max_tokens: int) -> str:
        low_model = self.model.lower()
        if low_model.startswith('models/') or 'gemini-4' in low_model:
            return self._call_gemini_interactions(system, history, user, max_tokens)

        model_id = urllib.parse.quote(self.model, safe='')
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent'

        contents = []
        for h in history or []:
            role = 'user' if h.get('role') == 'user' else 'model'
            contents.append({'role': role, 'parts': [{'text': h.get('text', '') or h.get('content', '')}]})

        contents.append({'role': 'user', 'parts': [{'text': user}]})

        payload = {
            'system_instruction': {'parts': [{'text': system}]},
            'contents': contents,
            'generationConfig': {
                'temperature': 0.2,
                'maxOutputTokens': max_tokens,
                'responseMimeType': 'application/json'
            }
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'x-goog-api-key': self.api_key,
            },
            method='POST'
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                candidates = data.get('candidates') or []
                if not candidates:
                    raise LlmError('Gemini không trả về candidate nào.')
                parts = (candidates[0].get('content') or {}).get('parts') or []
                if not parts:
                    raise LlmError('Gemini trả về phản hồi rỗng (có thể bị bộ lọc an toàn chặn).')
                text = ''.join(
                    str(p.get('text') or '')
                    for p in parts
                    if isinstance(p, dict) and p.get('text') and not p.get('thought')
                ).strip()
                if not text:
                    raise LlmError('Gemini không trả về văn bản nào.')
                return text
        except urllib.error.HTTPError as he:
            err = he.read().decode('utf-8', errors='ignore')
            raise LlmError(f'Gemini HTTP {he.code}: {err}')
        except LlmError:
            raise
        except Exception as e:
            raise LlmError(f'Lỗi kết nối Gemini: {e}')

    def _call_gemini_interactions(self, system: str, history: list, user: str, max_tokens: int) -> str:
        inter_model = self.model if self.model.startswith('models/') else f'models/{self.model}'
        url = (os.getenv('GEMINI_INTERACTIONS_URL') or 'https://generativelanguage.googleapis.com/v1beta/interactions').strip()
        thinking_level = (os.getenv('GEMINI_THINKING_LEVEL') or 'high').strip().lower()
        if thinking_level not in ('minimal', 'low', 'medium', 'high'):
            thinking_level = 'high'

        if history:
            lines = []
            for h in history[-6:]:
                who = 'User' if h.get('role') == 'user' else 'Assistant'
                content = h.get('text', '') or h.get('content', '')
                if content:
                    lines.append(f'{who}: {content}')
            prompt_input = '\n'.join(lines) + f'\nUser: {user}' if lines else user
        else:
            prompt_input = user

        payload = {
            'model': inter_model,
            'input': prompt_input,
            'tools': [{'type': 'url_context'}],
            'generation_config': {
                'max_output_tokens': max(int(max_tokens or 200), 2048),
                'thinking_level': thinking_level,
            },
        }
        if system:
            payload['system_instruction'] = system

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'x-goog-api-key': self.api_key,
                'User-Agent': 'RobotLumi/9.0',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=max(self.timeout_s, 30.0)) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                status = str(data.get('status') or 'completed').strip().lower()
                if status in ('incomplete', 'failed', 'cancelled'):
                    raise LlmError(f'Gemini Interactions trả về trạng thái chưa hoàn tất: {status}')
                if isinstance(data.get('output_text'), str) and data['output_text'].strip():
                    return data['output_text'].strip()
                collected = []
                for step in reversed(data.get('steps') or data.get('outputs') or []):
                    if not isinstance(step, dict):
                        continue
                    s_type = str(step.get('type') or '').lower()
                    if s_type in ('thought', 'thinking', 'tool_call', 'function_call', 'tool_result', 'user', 'input'):
                        if collected:
                            break
                        continue
                    content = step.get('content')
                    if isinstance(content, list):
                        parts = [
                            str(c.get('text'))
                            for c in content
                            if isinstance(c, dict)
                            and c.get('text')
                            and not c.get('thought')
                            and str(c.get('type') or '').lower() not in ('thought', 'thinking')
                        ]
                        if parts:
                            collected.append(''.join(parts) if len(parts) > 1 and all('\n' not in p for p in parts) else '\n'.join(parts))
                            continue
                    if isinstance(step.get('text'), str) and step['text'].strip():
                        collected.append(step['text'].strip())
                if collected:
                    collected.reverse()
                    return '\n'.join(c.strip() for c in collected if c.strip()).strip()
                raise LlmError('Gemini Interactions không trả về văn bản nào.')
        except urllib.error.HTTPError as he:
            err = he.read().decode('utf-8', errors='ignore')
            raise LlmError(f'Gemini Interactions HTTP {he.code}: {err}')
        except LlmError:
            raise
        except Exception as e:
            raise LlmError(f'Lỗi kết nối Gemini Interactions: {e}')

    def _call_openai_compatible(self, system: str, history: list, user: str, max_tokens: int) -> str:
        url = (os.getenv('LLM_ENDPOINT') or 'https://api.openai.com/v1/chat/completions').strip()
        messages = [{'role': 'system', 'content': system}]
        for h in history or []:
            content = h.get('content', '') or h.get('text', '')
            messages.append({'role': h.get('role', 'user'), 'content': content})
        messages.append({'role': 'user', 'content': user})

        payload = {
            'model': self.model,
            'messages': messages,
            'temperature': 0.3,
            'max_tokens': max_tokens,
            'response_format': {'type': 'json_object'}
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.api_key}'
            },
            method='POST'
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                raw = resp.read().decode('utf-8', errors='ignore')
                # 9Router proxy can append telemetry on line 2, so parse first line if needed
                first_line = raw.strip().split('\n')[0]
                try:
                    data = json.loads(first_line)
                except Exception:
                    data = json.loads(raw)
                choices = data.get('choices') or []
                if not choices:
                    raise LlmError('LLM không trả về lựa chọn nào.')
                content = ((choices[0].get('message') or {}).get('content') or '').strip()
                if not content:
                    raise LlmError('LLM trả về nội dung rỗng.')
                return content
        except urllib.error.HTTPError as he:
            err = he.read().decode('utf-8', errors='ignore')
            raise LlmError(f'OpenAI-compatible HTTP {he.code}: {err}')
        except LlmError:
            raise
        except Exception as e:
            raise LlmError(f'Lỗi kết nối LLM: {e}')
