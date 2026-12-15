"""Client truy xuất kho kiến thức trường (REST API Laravel + đệm cục bộ data/kb_seed.csv)."""
import os
import re
import csv
import json
import threading
import unicodedata
import urllib.request
import urllib.parse
from typing import List, Dict, Any
from lumi_core.common.phrases import normalize_lang

_CJK_RUN_RE = re.compile(r'[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]+')
_PUNCT_RE = re.compile(r'[?？,，.。!！:;、/\\()（）\[\]"\'“”]+')


def _fold_vn(text: str) -> str:
    nfd = unicodedata.normalize('NFD', text or '')
    out = ''.join(ch for ch in nfd if unicodedata.category(ch) != 'Mn')
    return out.replace('đ', 'd').replace('Đ', 'D')


class KbClient:
    """Client tra cứu kiến thức trường đại học cho chế độ qa của Robot Lumi (tự nạp nóng khi kb_seed.csv thay đổi)."""

    def __init__(self, api_url: str = None, token: str = None, local_csv_path: str = None):
        self.api_url = (api_url if api_url is not None else os.getenv('KB_API_URL', '')).rstrip('/')
        self.token = token if token is not None else os.getenv('KB_API_TOKEN', '')
        raw_csv = local_csv_path or os.getenv('KB_LOCAL_CSV') or 'data/kb_seed.csv'
        self.local_csv_path = self._resolve_csv_path(raw_csv)
        self._lock = threading.RLock()
        self._csv_mtime = 0.0
        self._cached_items: List[Dict[str, Any]] = []
        self._load_local_cache()

    @staticmethod
    def _resolve_csv_path(path: str) -> str:
        if os.path.isfile(path):
            return path
        if not os.path.isabs(path):
            # Tìm tương đối theo thư mục gốc dự án (robot/src/lumi_core/lumi_core/adapters -> 5 cấp lên)
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))
            candidate = os.path.join(repo_root, path)
            if os.path.isfile(candidate):
                return candidate
        return path

    def reload(self) -> int:
        """Ép nạp lại kb_seed.csv từ đĩa vào RAM (dùng khi nhận /lumi/kb/reload)."""
        with self._lock:
            self._csv_mtime = 0.0
            self._load_local_cache()
            return len(self._cached_items)

    def _reload_if_changed(self):
        """Tự động phát hiện kb_seed.csv cập nhật thông qua os.stat().st_mtime (AUD-12)."""
        if not os.path.isfile(self.local_csv_path):
            return
        try:
            mtime = os.stat(self.local_csv_path).st_mtime
            if mtime != self._csv_mtime:
                self._load_local_cache()
        except OSError:
            pass

    def _load_local_cache(self):
        with self._lock:
            if not os.path.isfile(self.local_csv_path):
                return
            items = []
            try:
                mtime = os.stat(self.local_csv_path).st_mtime
                with open(self.local_csv_path, 'r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f)
                    for idx, row in enumerate(reader, 1):
                        if not isinstance(row, dict):
                            continue
                        raw_active = row.get('is_active')
                        try:
                            is_active = int(raw_active) if str(raw_active or '').strip() != '' else 1
                        except (TypeError, ValueError):
                            is_active = 1
                        items.append({
                            'id': idx,
                            'category': (row.get('category') or '').strip(),
                            'lang': normalize_lang(row.get('lang') or 'vi'),
                            'title': (row.get('title') or '').strip(),
                            'content': (row.get('content') or '').strip(),
                            'keywords': (row.get('keywords') or '').strip(),
                            'is_active': is_active
                        })
                self._csv_mtime = mtime
            except Exception:
                items = []
            self._cached_items = items

    def search(self, query: str, lang: str = 'vi', limit: int = 3) -> List[Dict[str, Any]]:
        """Tìm kiếm kiến thức. Ưu tiên gọi API Laravel; nếu lỗi/mất mạng thì tra bản đệm CSV."""
        if not query or not query.strip():
            return []
        limit = max(1, min(int(limit or 3), 20))
        norm_lang = normalize_lang(lang, default='') if lang else ''

        # 1. Thử gọi API Laravel nếu đã cấu hình hợp lệ (chỉ cho phép http/https)
        parsed_api = urllib.parse.urlparse(self.api_url) if self.api_url else None
        if self.api_url and parsed_api and parsed_api.scheme in ('http', 'https') and parsed_api.hostname:
            try:
                params = urllib.parse.urlencode({'q': query, 'lang': norm_lang, 'limit': limit})
                url = f'{self.api_url}/api/v1/knowledge/search?{params}'
                headers = {'Accept': 'application/json'}
                if self.token:
                    headers['Authorization'] = f'Bearer {self.token}'
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=2.0) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                    if isinstance(data, list):
                        return data[:limit]
                    if isinstance(data, dict) and isinstance(data.get('data'), list):
                        return data['data'][:limit]
            except Exception:
                pass  # Rớt mạng -> dùng bản đệm cục bộ (luật thiết kế 2)

        # 2. Tra bản đệm cục bộ (keyword + CJK bigram matching)
        return self._search_local(query, norm_lang, limit)

    @staticmethod
    def _extract_tokens(query: str) -> List[str]:
        cleaned = _PUNCT_RE.sub(' ', query.lower())
        tokens = set()
        for word in cleaned.split():
            if len(word) > 1:
                tokens.add(word)
        for run in _CJK_RUN_RE.findall(cleaned):
            if len(run) >= 2:
                tokens.add(run)
                for i in range(len(run) - 1):
                    tokens.add(run[i:i + 2])
            elif len(run) == 1:
                tokens.add(run)
        return list(tokens)

    def _search_local(self, query: str, lang: str, limit: int) -> List[Dict[str, Any]]:
        self._reload_if_changed()
        q_tokens = self._extract_tokens(query)
        if not q_tokens:
            return []

        scored = []
        with self._lock:
            items_snap = list(self._cached_items)
        for item in items_snap:
            if not item.get('is_active'):
                continue
            item_lang = item.get('lang', 'vi')
            if lang and item_lang != lang:
                continue

            title_l = item.get('title', '').lower()
            kw_l = item.get('keywords', '').lower()
            target_text = f"{title_l} {item.get('content', '').lower()} {kw_l}"
            title_fold = _fold_vn(title_l)
            kw_fold = _fold_vn(kw_l)
            target_fold = _fold_vn(target_text)
            score = 0
            for w in q_tokens:
                w_fold = _fold_vn(w)
                if w in target_text or (w_fold and w_fold in target_fold):
                    if w in title_l or (w_fold and w_fold in title_fold):
                        score += 3
                    elif w in kw_l or (w_fold and w_fold in kw_fold):
                        score += 2
                    else:
                        score += 1

            if score > 0:
                scored.append((score, item))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:limit]]
