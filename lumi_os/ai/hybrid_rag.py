#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/hybrid_rag.py
LUMI THESIS CORE v14.0 — Hybrid Vector + Lexical Retrieval-Augmented Generation Engine:
  * Qdrant Vector Database (Local Embedded Disk or Remote Server) + Gemini Embedding (gemini-embedding-001)
  * Precomputed Okapi BM25 (k1=1.5, b=0.75) + L2-Normalized TF-IDF Cosine Similarity
  * Weighted Reciprocal Rank Fusion (RRF) combining Semantic Dense Vectors + Lexical Matching
  * Automatic SQLite WAL Vector Cache + 100% Offline BM25 Fallback when disconnected
  * Multilingual Accent-Folded Word + CJK Bigram Tokenizer (VI/EN/ZH/KO/JA)
  * Grounded Citations ([KB-xxx] / [DOC-xxx] / [LRN-xxx]) with Strict Secret & Injection Guard
"""
from __future__ import annotations

import atexit
import collections
import contextlib
import csv
import hashlib
import json
import math
import os
import re
import sqlite3
import struct
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from lumi_os.ai.language import strip_accents
from lumi_os.ai.signature_engines import _is_unsafe_or_secret
from lumi_os.paths import REPO_ROOT
from lumi_os.runtime.security import scrub_secrets

try:
    import numpy as np
except ImportError:
    np = None

QdrantClient = None
qdrant_models = None
try:
    from qdrant_client import QdrantClient as _ImportedQdrantClient
    from qdrant_client import models as _imported_qdrant_models

    QdrantClient = _ImportedQdrantClient
    qdrant_models = _imported_qdrant_models
except ImportError:
    pass

HAS_QDRANT = QdrantClient is not None and qdrant_models is not None

VN_TZ = timezone(timedelta(hours=7))
DEFAULT_RAG_DB = os.path.join(REPO_ROOT, "data", "robot_local_store.db")
DEFAULT_KB_CSV = os.path.join(REPO_ROOT, "data", "kb_seed.csv")
DEFAULT_QDRANT_DIR = os.path.join(REPO_ROOT, "data", "qdrant_db")
DEFAULT_COLLECTION_NAME = "lumi_knowledge_v1"
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
DEFAULT_EMBEDDING_DIM = 768

_PLACEHOLDER_KEY_MARKERS = (
    "your_", "your-", "local_mock", "changeme", "change_me", "placeholder",
    "dummy", "example", "sk-xxx", "xxx", "todo", "<", ">", "insert_", "paste_",
)

_STOPWORDS = {
    "la", "gi", "o", "dau", "nao", "co", "khong", "cua", "va", "cho", "minh", "toi",
    "ban", "voi", "ve", "trong", "may", "gio", "khi", "the", "sao", "nhu", "duoc",
    "cac", "nhung", "mot", "nay", "kia", "do", "day", "tai", "tu", "den", "hay",
    "what", "where", "when", "who", "how", "why", "is", "are", "was", "were", "the",
    "a", "an", "in", "on", "at", "of", "to", "for", "and", "or", "with", "about",
}

_QDRANT_POOL_LOCK = threading.Lock()
_QDRANT_CLIENT_POOL: Dict[Tuple[str, str], Any] = {}


def _cleanup_qdrant_pool():
    with _QDRANT_POOL_LOCK:
        for client in list(_QDRANT_CLIENT_POOL.values()):
            try:
                client.close()
            except Exception:
                pass
        _QDRANT_CLIENT_POOL.clear()


atexit.register(_cleanup_qdrant_pool)


def _now_iso() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S")


def _today_str() -> str:
    return datetime.now(VN_TZ).strftime("%Y-%m-%d")


def _content_sha256(text: str) -> str:
    return hashlib.sha256(str(text or "").encode("utf-8", errors="replace")).hexdigest()[:32]


def _point_uuid(point_key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"lumi_rag:{point_key}"))


def _l2_normalize(vec: List[float]) -> List[float]:
    if not vec:
        return []
    if np is not None:
        arr = np.asarray(vec, dtype=np.float32)
        norm = float(np.linalg.norm(arr))
        if norm > 1e-12 and math.isfinite(norm):
            arr = arr / norm
        return [float(x) for x in arr.tolist()]
    norm = math.sqrt(sum(float(x) * float(x) for x in vec))
    if norm <= 1e-12 or not math.isfinite(norm):
        return [float(x) for x in vec]
    return [float(x) / norm for x in vec]


def _pack_vector(vec: List[float]) -> bytes:
    return struct.pack(f"<{len(vec)}f", *(float(x) for x in vec))


def _unpack_vector(blob: bytes, dim: int) -> List[float]:
    if not blob or dim <= 0:
        return []
    expected_bytes = dim * 4
    if len(blob) != expected_bytes:
        return []
    return list(struct.unpack(f"<{dim}f", blob))


def _is_test_or_offline_env() -> bool:
    if os.environ.get("LUMI_ALLOW_LIVE_EMBEDDINGS") == "1":
        return False
    if os.environ.get("ROBOT_ENV") == "test" or str(os.environ.get("LUMI_TEST_MODE") or "").lower() in ("1", "true", "yes"):
        return True
    if str(os.environ.get("LUMI_OFFLINE_ONLY") or "").lower() in ("1", "true", "yes"):
        return True
    if "pytest" in sys.modules or os.environ.get("PYTEST_CURRENT_TEST"):
        return True
    return False


@contextlib.contextmanager
def _open_rag_db(db_path: str, init_wal: bool = False):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        try:
            if init_wal:
                conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA busy_timeout=5000")
        except Exception:
            pass
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass


def tokenize_multilingual(text: str) -> List[str]:
    """Accent-folded word + CJK character bigram tokenizer supporting VI/EN/ZH/KO/JA."""
    raw = str(text or "").strip().lower()
    if not raw:
        return []
    folded = strip_accents(raw)
    tokens: List[str] = []

    for w in re.findall(r"[a-z0-9]+|[\uac00-\ud7a3]{2,}", folded):
        if len(w) >= 2 and w not in _STOPWORDS:
            tokens.append(w)

    for seg in re.findall(r"[\u4e00-\u9fff\u3040-\u30ff]+", raw):
        if len(seg) == 1:
            tokens.append(seg)
        else:
            for i in range(len(seg) - 1):
                tokens.append(seg[i : i + 2])
            if len(seg) <= 4:
                tokens.append(seg)
    return tokens


def chunk_document_text(text: str, max_chars: int = 420, overlap_chars: int = 60) -> List[str]:
    """Paragraph-aware document chunker with bounded overlap for precise RAG citations."""
    clean = re.sub(r"\r\n?", "\n", str(text or "")).strip()
    if not clean:
        return []
    paras = [p.strip() for p in re.split(r"\n{2,}", clean) if p.strip()]
    chunks: List[str] = []
    cur = ""
    for p in paras:
        if len(p) > max_chars:
            if cur:
                chunks.append(cur.strip())
                cur = ""
            sents = [s.strip() for s in re.split(r"(?<=[.!?。！？])\s+", p) if s.strip()]
            buf = ""
            for s in sents:
                if len(buf) + len(s) + 1 <= max_chars:
                    buf = (buf + " " + s).strip()
                else:
                    if buf:
                        chunks.append(buf)
                    buf = s[:max_chars]
            if buf:
                chunks.append(buf)
            continue
        if len(cur) + len(p) + 2 <= max_chars:
            cur = (cur + "\n" + p).strip()
        else:
            if cur:
                chunks.append(cur.strip())
            tail = cur[-overlap_chars:].strip() if (cur and overlap_chars > 0) else ""
            cur = (tail + "\n" + p).strip() if tail and len(tail) + len(p) + 1 <= max_chars else p
    if cur:
        chunks.append(cur.strip())
    return chunks[:80]


class GeminiEmbeddingProvider:
    """Thread-safe Gemini Embedding client with query LRU cache & cooldown fallback."""

    def __init__(
        self,
        model: Optional[str] = None,
        dim: Optional[int] = None,
        embed_fn: Optional[Callable[[List[str], str], List[List[float]]]] = None,
    ):
        self.model = (model or os.environ.get("GEMINI_EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL).strip()
        if self.model.startswith("models/"):
            self.model = self.model[len("models/") :]
        try:
            self.dim = max(1, min(3072, int(dim or os.environ.get("GEMINI_EMBEDDING_DIM") or DEFAULT_EMBEDDING_DIM)))
        except (TypeError, ValueError):
            self.dim = DEFAULT_EMBEDDING_DIM
        self._embed_fn = embed_fn
        self._lock = threading.Lock()
        self._cooldown_until = 0.0
        self._query_cache: "collections.OrderedDict[Tuple[str, str], List[float]]" = collections.OrderedDict()
        self.last_error = ""

    @staticmethod
    def _get_api_key() -> str:
        raw = (
            os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or os.environ.get("GOOGLE_GENERATIVE_AI_API_KEY")
            or ""
        ).strip()
        if len(raw) < 20:
            return ""
        low = raw.lower()
        if any(m in low for m in _PLACEHOLDER_KEY_MARKERS):
            return ""
        return raw

    def is_available(self) -> bool:
        if self._embed_fn is not None:
            return True
        if str(os.environ.get("RAG_DISABLE_EMBEDDING") or "").lower() in ("1", "true", "yes"):
            return False
        if _is_test_or_offline_env():
            return False
        if not self._get_api_key():
            return False
        return time.monotonic() >= self._cooldown_until

    def embed_query(self, text: str) -> Optional[List[float]]:
        clean = str(text or "").strip()
        if not clean or not self.is_available():
            return None
        cache_key = (self.model, clean[:512])
        with self._lock:
            cached = self._query_cache.get(cache_key)
            if cached is not None:
                self._query_cache.move_to_end(cache_key)
                return list(cached)

        vecs = self.embed_texts([clean[:2048]], task_type="RETRIEVAL_QUERY")
        if not vecs or not vecs[0]:
            return None
        vec = vecs[0]
        with self._lock:
            self._query_cache[cache_key] = list(vec)
            while len(self._query_cache) > 256:
                self._query_cache.popitem(last=False)
        return vec

    def embed_texts(self, texts: List[str], task_type: str = "RETRIEVAL_DOCUMENT") -> Optional[List[List[float]]]:
        clean_texts = [str(t or "").strip()[:4000] for t in texts if str(t or "").strip()]
        if not clean_texts:
            return []
        if not self.is_available():
            return None

        if self._embed_fn is not None:
            try:
                raw_vecs = self._embed_fn(clean_texts, task_type)
                if not raw_vecs or len(raw_vecs) != len(clean_texts):
                    return None
                return [_l2_normalize([float(x) for x in v]) for v in raw_vecs]
            except Exception as exc:
                self.last_error = str(exc)[:160]
                return None

        api_key = self._get_api_key()
        if not api_key:
            return None

        out: List[List[float]] = []
        batch_size = 32
        for start in range(0, len(clean_texts), batch_size):
            chunk = clean_texts[start : start + batch_size]
            if len(chunk) == 1:
                vec = self._request_single_embed(api_key, chunk[0], task_type)
                if vec is None:
                    return None
                out.append(vec)
            else:
                vecs = self._request_batch_embed(api_key, chunk, task_type)
                if vecs is None:
                    return None
                out.extend(vecs)
        return out

    def _request_single_embed(self, api_key: str, text: str, task_type: str) -> Optional[List[float]]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:embedContent"
        payload = json.dumps({
            "model": f"models/{self.model}",
            "content": {"parts": [{"text": text}]},
            "taskType": task_type,
            "outputDimensionality": self.dim,
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
                "User-Agent": "RobotLumi-RAG/14.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            vals = (data.get("embedding") or {}).get("values") or []
            if not vals:
                return None
            self.last_error = ""
            return _l2_normalize([float(x) for x in vals])
        except urllib.error.HTTPError as he:
            self.last_error = f"HTTP {he.code}"
            if he.code in (401, 403, 429, 500, 503):
                self._cooldown_until = time.monotonic() + 30.0
            return None
        except Exception as exc:
            self.last_error = str(exc)[:160]
            self._cooldown_until = time.monotonic() + 20.0
            return None

    def _request_batch_embed(self, api_key: str, texts: List[str], task_type: str) -> Optional[List[List[float]]]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:batchEmbedContents"
        requests_list = [
            {
                "model": f"models/{self.model}",
                "content": {"parts": [{"text": t}]},
                "taskType": task_type,
                "outputDimensionality": self.dim,
            }
            for t in texts
        ]
        payload = json.dumps({"requests": requests_list}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
                "User-Agent": "RobotLumi-RAG/14.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            embs = data.get("embeddings") or []
            if len(embs) != len(texts):
                return None
            self.last_error = ""
            return [_l2_normalize([float(x) for x in (e.get("values") or [])]) for e in embs]
        except urllib.error.HTTPError as he:
            self.last_error = f"HTTP {he.code}"
            if he.code in (401, 403, 429, 500, 503):
                self._cooldown_until = time.monotonic() + 30.0
            return None
        except Exception as exc:
            self.last_error = str(exc)[:160]
            self._cooldown_until = time.monotonic() + 20.0
            return None


class _QdrantVectorStore:
    """Qdrant Vector DB wrapper supporting Embedded Local Path and Remote URL Server."""

    def __init__(
        self,
        local_path: str,
        collection_name: str,
        dim: int,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
    ):
        self.local_path = os.path.abspath(local_path)
        self.collection_name = collection_name
        self.dim = dim
        self.url = (url or os.environ.get("QDRANT_URL") or "").strip()
        self.api_key = (api_key or os.environ.get("QDRANT_API_KEY") or "").strip() or None
        self.mode = "disabled"
        self.client = None
        self.last_error = ""
        self._lock = threading.RLock()
        self._init_client()

    def _init_client(self):
        if not HAS_QDRANT:
            self.mode = "unavailable"
            return
        if str(os.environ.get("RAG_DISABLE_QDRANT") or "").lower() in ("1", "true", "yes"):
            self.mode = "disabled"
            return

        key = ("remote", self.url) if self.url else ("local", self.local_path)
        with _QDRANT_POOL_LOCK:
            existing = _QDRANT_CLIENT_POOL.get(key)
            if existing is not None:
                self.client = existing
                self.mode = key[0]
            else:
                try:
                    if self.url:
                        cli = QdrantClient(url=self.url, api_key=self.api_key, timeout=5.0)
                        self.mode = "remote"
                    else:
                        os.makedirs(self.local_path, exist_ok=True)
                        cli = QdrantClient(path=self.local_path)
                        self.mode = "local"
                    _QDRANT_CLIENT_POOL[key] = cli
                    self.client = cli
                except Exception as exc:
                    self.last_error = str(exc)[:180]
                    self.client = None
                    self.mode = "lock_fallback"
                    return

        self._ensure_collection()

    def _ensure_collection(self):
        if self.client is None or qdrant_models is None:
            return
        try:
            if not self.client.collection_exists(self.collection_name):
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=qdrant_models.VectorParams(
                        size=self.dim,
                        distance=qdrant_models.Distance.COSINE,
                    ),
                )
            else:
                info = self.client.get_collection(self.collection_name)
                cfg = getattr(getattr(info, "config", None), "params", None)
                vecs = getattr(cfg, "vectors", None)
                existing_size = getattr(vecs, "size", None)
                if existing_size and int(existing_size) != int(self.dim):
                    self.client.delete_collection(self.collection_name)
                    self.client.create_collection(
                        collection_name=self.collection_name,
                        vectors_config=qdrant_models.VectorParams(
                            size=self.dim,
                            distance=qdrant_models.Distance.COSINE,
                        ),
                    )
        except Exception as exc:
            self.last_error = str(exc)[:180]

    @property
    def active(self) -> bool:
        return self.client is not None and self.mode in ("local", "remote")

    def count(self) -> int:
        if not self.active:
            return 0
        try:
            with self._lock:
                return int(self.client.count(collection_name=self.collection_name, exact=False).count)
        except Exception:
            return 0

    def upsert_points(self, items: List[Tuple[str, List[float], Dict[str, Any]]]) -> int:
        if not self.active or not items or qdrant_models is None:
            return 0
        points = [
            qdrant_models.PointStruct(
                id=_point_uuid(point_key),
                vector=[float(x) for x in vec],
                payload={**payload, "point_key": point_key},
            )
            for point_key, vec, payload in items
            if vec and len(vec) == self.dim
        ]
        if not points:
            return 0
        try:
            with self._lock:
                self.client.upsert(collection_name=self.collection_name, points=points, wait=True)
            return len(points)
        except Exception as exc:
            self.last_error = str(exc)[:180]
            return 0

    def delete_by_point_keys(self, point_keys: List[str]) -> bool:
        if not self.active or not point_keys or qdrant_models is None:
            return False
        ids = [_point_uuid(pk) for pk in point_keys]
        try:
            with self._lock:
                self.client.delete(
                    collection_name=self.collection_name,
                    points_selector=qdrant_models.PointIdsList(points=ids),
                    wait=True,
                )
            return True
        except Exception as exc:
            self.last_error = str(exc)[:180]
            return False

    def search(
        self,
        query_vector: List[float],
        limit: int = 12,
        lang_hint: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if not self.active or not query_vector or qdrant_models is None:
            return []
        q_filter = None
        if lang_hint:
            q_filter = qdrant_models.Filter(
                must=[
                    qdrant_models.FieldCondition(
                        key="lang",
                        match=qdrant_models.MatchValue(value=lang_hint[:2].lower()),
                    )
                ]
            )
        try:
            with self._lock:
                res = self.client.query_points(
                    collection_name=self.collection_name,
                    query=[float(x) for x in query_vector],
                    query_filter=q_filter,
                    limit=max(1, min(50, int(limit))),
                    with_payload=True,
                )
            points = getattr(res, "points", None) or []
            out: List[Dict[str, Any]] = []
            for pt in points:
                pl = getattr(pt, "payload", None) or {}
                raw_score = float(getattr(pt, "score", 0.0) or 0.0)
                if not math.isfinite(raw_score):
                    raw_score = 0.0
                cos_norm = max(0.0, min(1.0, raw_score))
                out.append({
                    "point_key": str(pl.get("point_key") or ""),
                    "score": cos_norm,
                    "payload": pl,
                })
            return out
        except Exception as exc:
            self.last_error = str(exc)[:180]
            return []


class HybridRAGEngine:
    """
    Hybrid Vector (Qdrant + Gemini Embedding) + Lexical (Okapi BM25 + TF-IDF Cosine) Retrieval Engine
    backed by kb_seed.csv + LearnedKnowledge + SQLite WAL custom docs + Qdrant Vector Store.
    """

    def __init__(
        self,
        db_path: Optional[str] = None,
        kb_csv_path: Optional[str] = None,
        qdrant_path: Optional[str] = None,
        qdrant_url: Optional[str] = None,
        qdrant_api_key: Optional[str] = None,
        collection_name: Optional[str] = None,
        embed_fn: Optional[Callable[[List[str], str], List[List[float]]]] = None,
        embed_dim: Optional[int] = None,
        enable_vector: bool = True,
    ):
        self.db_path = db_path or DEFAULT_RAG_DB
        self.kb_csv_path = kb_csv_path or DEFAULT_KB_CSV
        self._lock = threading.RLock()
        self._kb_docs: List[Dict[str, Any]] = []
        self._kb_mtime: float = -1.0
        self._custom_chunk_count: int = 0
        self._custom_docs_cache: Optional[List[Dict[str, Any]]] = None
        self._custom_chunks_cache: Optional[List[Dict[str, Any]]] = None
        self._learned_docs_cache: Optional[List[Dict[str, Any]]] = None
        self._bm25_cache: Optional[Dict[str, Any]] = None
        self._index_dirty: bool = True

        self.embedder = GeminiEmbeddingProvider(dim=embed_dim, embed_fn=embed_fn)
        self.enable_vector = bool(enable_vector)
        resolved_q_path = self._resolve_qdrant_path(qdrant_path)
        col_name = (collection_name or os.environ.get("QDRANT_COLLECTION") or DEFAULT_COLLECTION_NAME).strip()
        if self.enable_vector:
            self.qdrant = _QdrantVectorStore(
                local_path=resolved_q_path,
                collection_name=col_name,
                dim=self.embedder.dim,
                url=qdrant_url,
                api_key=qdrant_api_key,
            )
        else:
            self.qdrant = None

        self._init_db()
        self._load_kb_seed()

    def _resolve_qdrant_path(self, explicit_path: Optional[str]) -> str:
        if explicit_path:
            return os.path.abspath(explicit_path)
        env_path = (os.environ.get("QDRANT_PATH") or "").strip()
        if os.path.abspath(self.db_path) == os.path.abspath(DEFAULT_RAG_DB):
            return os.path.abspath(env_path or DEFAULT_QDRANT_DIR)
        db_dir = os.path.dirname(os.path.abspath(self.db_path))
        stem = os.path.splitext(os.path.basename(self.db_path))[0]
        return os.path.join(db_dir, f".qdrant_{stem}")

    def _init_db(self):
        with self._lock:
            with _open_rag_db(self.db_path, init_wal=True) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_rag_chunks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        doc_code TEXT NOT NULL,
                        title TEXT NOT NULL,
                        category TEXT NOT NULL DEFAULT 'custom',
                        lang TEXT NOT NULL DEFAULT 'vi',
                        chunk_index INTEGER NOT NULL DEFAULT 0,
                        content TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lumi_rag_vectors (
                        point_key    TEXT PRIMARY KEY,
                        origin       TEXT NOT NULL,
                        doc_code     TEXT NOT NULL,
                        title        TEXT NOT NULL,
                        category     TEXT NOT NULL DEFAULT 'campus',
                        lang         TEXT NOT NULL DEFAULT 'vi',
                        content_hash TEXT NOT NULL,
                        embed_model  TEXT NOT NULL,
                        dim          INTEGER NOT NULL,
                        vector_blob  BLOB NOT NULL,
                        updated_at   TEXT NOT NULL
                    )
                    """
                )
                conn.commit()
                r = conn.execute("SELECT COUNT(*) FROM lumi_rag_chunks").fetchone()
                self._custom_chunk_count = int(r[0]) if r else 0

    def has_custom_documents(self) -> bool:
        return self._custom_chunk_count > 0

    def invalidate_cache(self):
        with self._lock:
            self._custom_docs_cache = None
            self._custom_chunks_cache = None
            self._learned_docs_cache = None
            self._bm25_cache = None
            self._index_dirty = True

    def _reload_kb_if_changed(self):
        if not os.path.isfile(self.kb_csv_path):
            return
        try:
            mtime = os.stat(self.kb_csv_path).st_mtime
        except OSError:
            return
        if mtime != self._kb_mtime:
            self._load_kb_seed()

    def _load_kb_seed(self):
        docs: List[Dict[str, Any]] = []
        new_mtime = -1.0
        if os.path.isfile(self.kb_csv_path):
            try:
                new_mtime = os.stat(self.kb_csv_path).st_mtime
                with open(self.kb_csv_path, "r", encoding="utf-8-sig", newline="") as f:
                    reader = csv.DictReader(f)
                    for idx, row in enumerate(reader, start=1):
                        if str(row.get("is_active", "1")).strip() in ("0", "false", "False"):
                            continue
                        cat = str(row.get("category") or "campus").strip()
                        if cat.startswith("learned_"):
                            continue
                        title = str(row.get("title") or "").strip()
                        content = str(row.get("content") or "").strip()
                        keywords = str(row.get("keywords") or "").strip()
                        if not content and not title:
                            continue
                        doc_id = f"KB-{idx:03d}"
                        blob = f"{title} {content} {keywords}".strip()
                        docs.append({
                            "point_key": f"kb:{doc_id}",
                            "id": doc_id,
                            "db_id": None,
                            "origin": "kb_seed",
                            "title": title or f"Tri thức HPC #{idx}",
                            "category": cat,
                            "lang": str(row.get("lang") or "vi").strip().lower()[:2],
                            "content": content,
                            "search_blob": blob,
                            "content_hash": _content_sha256(blob),
                        })
            except Exception:
                docs = []
        with self._lock:
            self._kb_docs = docs
            self._kb_mtime = new_mtime
            self._bm25_cache = None
            self._index_dirty = True

    def _load_learned_docs(self) -> List[Dict[str, Any]]:
        if self._learned_docs_cache is not None:
            return list(self._learned_docs_cache)
        items: List[Dict[str, Any]] = []
        today = _today_str()
        try:
            with _open_rag_db(self.db_path) as conn:
                tbl = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='LearnedKnowledge'"
                ).fetchone()
                if tbl:
                    rows = conn.execute(
                        """
                        SELECT id, kb_code, lang, category, question_norm, keywords,
                               answer_text, valid_from, valid_until
                        FROM LearnedKnowledge
                        WHERE active = 1
                        ORDER BY id DESC
                        LIMIT 500
                        """
                    ).fetchall()
                    for r in rows:
                        vf = (r["valid_from"] or "").strip()
                        vu = (r["valid_until"] or "").strip()
                        if (vf and today < vf) or (vu and today > vu):
                            continue
                        kb_code = str(r["kb_code"] or f"LRN-{r['id']}")
                        q_norm = str(r["question_norm"] or "").strip()
                        ans = str(r["answer_text"] or "").strip()
                        kws = str(r["keywords"] or "").strip()
                        blob = f"{q_norm} {ans} {kws}".strip()
                        items.append({
                            "point_key": f"learned:{kb_code}",
                            "id": kb_code,
                            "db_id": int(r["id"]),
                            "origin": "learned_knowledge",
                            "title": q_norm[:120] or kb_code,
                            "category": str(r["category"] or "learned").strip(),
                            "lang": str(r["lang"] or "vi").strip().lower()[:2],
                            "content": ans,
                            "search_blob": blob,
                            "content_hash": _content_sha256(blob),
                        })
        except Exception:
            items = []
        self._learned_docs_cache = items
        return list(items)

    def _get_all_corpus(self, include_learned: bool = True) -> List[Dict[str, Any]]:
        with self._lock:
            self._reload_kb_if_changed()
            base = list(self._kb_docs)
            if self._custom_chunk_count > 0:
                if self._custom_chunks_cache is None:
                    with _open_rag_db(self.db_path) as conn:
                        rows = conn.execute("SELECT * FROM lumi_rag_chunks ORDER BY id DESC LIMIT 2000").fetchall()
                    self._custom_chunks_cache = [
                        {
                            "point_key": f"doc:{r['doc_code']}:{r['id']}",
                            "id": r["doc_code"],
                            "db_id": int(r["id"]),
                            "origin": "uploaded_doc",
                            "title": r["title"],
                            "category": r["category"],
                            "lang": r["lang"],
                            "content": r["content"],
                            "search_blob": f"{r['title']} {r['content']}",
                            "content_hash": _content_sha256(f"{r['title']} {r['content']}"),
                            "created_at": r["created_at"],
                        }
                        for r in rows
                    ]
                base.extend(self._custom_chunks_cache)
            if include_learned:
                base.extend(self._load_learned_docs())
            return base

    def _get_cached_vector_map(self, model_name: str, dim: int) -> Dict[str, Tuple[str, List[float]]]:
        cached: Dict[str, Tuple[str, List[float]]] = {}
        try:
            with _open_rag_db(self.db_path) as conn:
                rows = conn.execute(
                    """
                    SELECT point_key, content_hash, vector_blob
                    FROM lumi_rag_vectors
                    WHERE embed_model = ? AND dim = ?
                    """,
                    (model_name, int(dim)),
                ).fetchall()
            for r in rows:
                vec = _unpack_vector(r["vector_blob"], int(dim))
                if vec:
                    cached[str(r["point_key"])] = (str(r["content_hash"]), vec)
        except Exception:
            pass
        return cached

    def _sync_corpus_vectors(self, corpus: List[Dict[str, Any]], max_new: int = 96) -> int:
        """Incrementally embed & upsert unindexed/changed corpus items into SQLite + Qdrant."""
        if not self.enable_vector or not self.embedder.is_available():
            return 0
        if not corpus:
            return 0

        model_name = self.embedder.model
        dim = self.embedder.dim
        cached = self._get_cached_vector_map(model_name, dim)

        need_embed: List[Dict[str, Any]] = []
        already_cached_for_qdrant: List[Tuple[str, List[float], Dict[str, Any]]] = []
        qdrant_empty = self.qdrant is not None and self.qdrant.active and self.qdrant.count() == 0

        for doc in corpus:
            pk = doc["point_key"]
            chash = doc["content_hash"]
            hit = cached.get(pk)
            if hit is not None and hit[0] == chash:
                if qdrant_empty:
                    already_cached_for_qdrant.append((
                        pk,
                        hit[1],
                        {
                            "doc_code": doc["id"],
                            "origin": doc["origin"],
                            "title": doc["title"],
                            "category": doc["category"],
                            "lang": doc["lang"],
                            "content": doc["content"],
                            "content_hash": chash,
                        },
                    ))
            else:
                need_embed.append(doc)

        upserted_qdrant = 0
        if already_cached_for_qdrant and self.qdrant is not None and self.qdrant.active:
            upserted_qdrant += self.qdrant.upsert_points(already_cached_for_qdrant)

        if not need_embed:
            return upserted_qdrant

        batch = need_embed[:max_new]
        vecs = self.embedder.embed_texts([d["search_blob"] for d in batch], task_type="RETRIEVAL_DOCUMENT")
        if not vecs or len(vecs) != len(batch):
            return upserted_qdrant

        now = _now_iso()
        qdrant_points: List[Tuple[str, List[float], Dict[str, Any]]] = []
        with _open_rag_db(self.db_path) as conn:
            for doc, vec in zip(batch, vecs):
                if not vec or len(vec) != dim:
                    continue
                pk = doc["point_key"]
                conn.execute(
                    """
                    INSERT INTO lumi_rag_vectors (
                        point_key, origin, doc_code, title, category, lang,
                        content_hash, embed_model, dim, vector_blob, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(point_key) DO UPDATE SET
                        origin=excluded.origin,
                        doc_code=excluded.doc_code,
                        title=excluded.title,
                        category=excluded.category,
                        lang=excluded.lang,
                        content_hash=excluded.content_hash,
                        embed_model=excluded.embed_model,
                        dim=excluded.dim,
                        vector_blob=excluded.vector_blob,
                        updated_at=excluded.updated_at
                    """,
                    (
                        pk,
                        doc["origin"],
                        doc["id"],
                        doc["title"],
                        doc["category"],
                        doc["lang"],
                        doc["content_hash"],
                        model_name,
                        dim,
                        _pack_vector(vec),
                        now,
                    ),
                )
                qdrant_points.append((
                    pk,
                    vec,
                    {
                        "doc_code": doc["id"],
                        "origin": doc["origin"],
                        "title": doc["title"],
                        "category": doc["category"],
                        "lang": doc["lang"],
                        "content": doc["content"],
                        "content_hash": doc["content_hash"],
                    },
                ))
            conn.commit()

        if self.qdrant is not None and self.qdrant.active and qdrant_points:
            upserted_qdrant += self.qdrant.upsert_points(qdrant_points)
        return len(qdrant_points) or upserted_qdrant

    def sync_vector_index(self, force: bool = False) -> Dict[str, Any]:
        """Batch-embed and index the full corpus into Qdrant + SQLite vector cache."""
        with self._lock:
            corpus = self._get_all_corpus()
            if force:
                with _open_rag_db(self.db_path) as conn:
                    conn.execute("DELETE FROM lumi_rag_vectors")
                    conn.commit()
            total_synced = 0
            # Sync in slices of 96 until all items are embedded
            for start in range(0, len(corpus), 96):
                total_synced += self._sync_corpus_vectors(corpus[start : start + 96], max_new=96)
            return {
                "corpus_size": len(corpus),
                "synced_vectors": total_synced,
                "qdrant_active": bool(self.qdrant and self.qdrant.active),
                "qdrant_points": self.qdrant.count() if (self.qdrant and self.qdrant.active) else 0,
                "embedding_model": self.embedder.model,
            }

    def ingest_document(
        self, title: str, content: str, category: str = "thesis_doc", lang: str = "vi"
    ) -> Dict[str, Any]:
        clean_title = str(title or "").strip()[:140]
        raw_content = str(content or "").strip()
        if len(clean_title) < 2 or len(raw_content) < 12:
            raise ValueError("Tiêu đề hoặc nội dung tài liệu quá ngắn (tối thiểu 12 ký tự).")
        unsafe, reason = _is_unsafe_or_secret(f"{clean_title}\n{raw_content}")
        if unsafe:
            raise PermissionError(f"Tài liệu chứa thông tin nhạy cảm hoặc mã độc bị chặn ({reason}).")

        scrubbed = scrub_secrets(raw_content)[:20000]
        chunks = chunk_document_text(scrubbed)
        if not chunks:
            raise ValueError("Không thể tách đoạn văn bản hợp lệ từ tài liệu.")

        now = _now_iso()
        doc_prefix = f"DOC-{int(time.time() * 1000) % 100000:05d}"
        norm_lang = (lang or "vi")[:2].lower()
        norm_cat = (category or "thesis_doc")[:40]
        inserted_ids: List[int] = []
        new_docs: List[Dict[str, Any]] = []

        with self._lock:
            with _open_rag_db(self.db_path) as conn:
                for idx, ch in enumerate(chunks, start=1):
                    code = f"{doc_prefix}-{idx}" if len(chunks) > 1 else doc_prefix
                    cur = conn.execute(
                        """
                        INSERT INTO lumi_rag_chunks (doc_code, title, category, lang, chunk_index, content, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (code, clean_title, norm_cat, norm_lang, idx, ch, now),
                    )
                    rid = int(cur.lastrowid)
                    inserted_ids.append(rid)
                    blob = f"{clean_title} {ch}"
                    new_docs.append({
                        "point_key": f"doc:{code}:{rid}",
                        "id": code,
                        "db_id": rid,
                        "origin": "uploaded_doc",
                        "title": clean_title,
                        "category": norm_cat,
                        "lang": norm_lang,
                        "content": ch,
                        "search_blob": blob,
                        "content_hash": _content_sha256(blob),
                    })
                conn.commit()
                self._custom_chunk_count += len(inserted_ids)
                self._custom_docs_cache = None
                self._custom_chunks_cache = None
                self._bm25_cache = None
                self._index_dirty = True

            # Embed & push new chunks to Qdrant immediately (no-op if offline/test)
            vectors_indexed = self._sync_corpus_vectors(new_docs, max_new=len(new_docs))

        return {
            "doc_code": doc_prefix,
            "title": clean_title,
            "chunks_created": len(chunks),
            "chunk_ids": inserted_ids,
            "vectors_indexed": vectors_indexed,
            "lang": norm_lang,
            "created_at": now,
        }

    def list_custom_documents(self) -> List[Dict[str, Any]]:
        with self._lock:
            if self._custom_chunk_count <= 0:
                return []
            if self._custom_docs_cache is not None:
                return [dict(d) for d in self._custom_docs_cache]
            with _open_rag_db(self.db_path) as conn:
                rows = conn.execute(
                    """
                    SELECT MIN(id) AS first_id, title, category, lang, COUNT(*) AS chunk_count, MAX(created_at) AS created_at,
                           SUBSTR(MIN(content), 1, 140) AS preview
                    FROM lumi_rag_chunks
                    GROUP BY title, category, lang
                    ORDER BY MAX(id) DESC
                    LIMIT 50
                    """
                ).fetchall()
            self._custom_docs_cache = [dict(r) for r in rows]
            return [dict(d) for d in self._custom_docs_cache]

    def delete_custom_document(self, doc_id: Optional[int] = None, title: Optional[str] = None) -> int:
        with self._lock:
            point_keys: List[str] = []
            with _open_rag_db(self.db_path) as conn:
                if doc_id is not None:
                    row = conn.execute("SELECT title FROM lumi_rag_chunks WHERE id = ?", (int(doc_id),)).fetchone()
                    if not row:
                        return 0
                    target_title = row["title"]
                elif title:
                    target_title = str(title).strip()
                else:
                    return 0

                del_rows = conn.execute(
                    "SELECT id, doc_code FROM lumi_rag_chunks WHERE title = ?",
                    (target_title,),
                ).fetchall()
                point_keys = [f"doc:{r['doc_code']}:{r['id']}" for r in del_rows]
                cur = conn.execute("DELETE FROM lumi_rag_chunks WHERE title = ?", (target_title,))
                if point_keys:
                    placeholders = ",".join("?" for _ in point_keys)
                    conn.execute(f"DELETE FROM lumi_rag_vectors WHERE point_key IN ({placeholders})", point_keys)
                conn.commit()
                r = conn.execute("SELECT COUNT(*) FROM lumi_rag_chunks").fetchone()
                self._custom_chunk_count = int(r[0]) if r else 0
                self._custom_docs_cache = None
                self._custom_chunks_cache = None
                self._bm25_cache = None
                self._index_dirty = True

            if point_keys and self.qdrant is not None and self.qdrant.active:
                self.qdrant.delete_by_point_keys(point_keys)
            return int(cur.rowcount)

    def _get_bm25_index(self, corpus: List[Dict[str, Any]]) -> Dict[str, Any]:
        with self._lock:
            if not self._index_dirty and self._bm25_cache is not None and len(self._bm25_cache["corpus"]) == len(corpus):
                return self._bm25_cache

            doc_tokens_list: List[List[str]] = []
            doc_tf_list: List[collections.Counter] = []
            df: Dict[str, int] = collections.Counter()
            total_len = 0
            for doc in corpus:
                toks = tokenize_multilingual(doc["search_blob"])
                doc_tokens_list.append(toks)
                doc_tf_list.append(collections.Counter(toks))
                total_len += len(toks)
                for ut in set(toks):
                    df[ut] += 1

            n_docs = len(corpus)
            avgdl = max(1.0, total_len / max(1, n_docs))
            doc_norms: List[float] = []
            doc_tfidf_vecs: List[Dict[str, float]] = []
            for d_tf in doc_tf_list:
                d_sq = 0.0
                tv: Dict[str, float] = {}
                for term, cnt in d_tf.items():
                    idf = math.log((n_docs + 1.0) / (df.get(term, 0) + 1.0)) + 1.0
                    w = (1.0 + math.log(cnt)) * idf
                    tv[term] = w
                    d_sq += w * w
                doc_tfidf_vecs.append(tv)
                doc_norms.append(math.sqrt(d_sq) or 1.0)

            self._bm25_cache = {
                "corpus": corpus,
                "doc_tokens_list": doc_tokens_list,
                "doc_tf_list": doc_tf_list,
                "df": df,
                "n_docs": n_docs,
                "avgdl": avgdl,
                "doc_tfidf_vecs": doc_tfidf_vecs,
                "doc_norms": doc_norms,
            }
            self._index_dirty = False
            return self._bm25_cache

    def _vector_search_sqlite_fallback(
        self, query_vec: List[float], corpus: List[Dict[str, Any]], limit: int = 12
    ) -> Dict[str, float]:
        if np is None or not query_vec:
            return {}
        cached = self._get_cached_vector_map(self.embedder.model, self.embedder.dim)
        if not cached:
            return {}
        q_arr = np.asarray(query_vec, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_arr))
        if q_norm <= 1e-12:
            return {}
        q_arr = q_arr / q_norm

        scored: List[Tuple[str, float]] = []
        valid_keys = {d["point_key"] for d in corpus}
        for pk, (_h, vec) in cached.items():
            if pk not in valid_keys or len(vec) != len(query_vec):
                continue
            v_arr = np.asarray(vec, dtype=np.float32)
            v_norm = float(np.linalg.norm(v_arr))
            if v_norm <= 1e-12:
                continue
            sim = float(np.dot(q_arr, v_arr / v_norm))
            if math.isfinite(sim) and sim > 0.0:
                scored.append((pk, max(0.0, min(1.0, sim))))
        scored.sort(key=lambda x: -x[1])
        return dict(scored[:limit])

    def _run_vector_search(
        self, query: str, corpus: List[Dict[str, Any]], top_k: int, lang_hint: Optional[str]
    ) -> Tuple[Dict[str, float], str]:
        if not self.enable_vector or not self.embedder.is_available():
            return {}, "lexical_only"

        q_vec = self.embedder.embed_query(query)
        if not q_vec:
            return {}, "lexical_fallback"

        self._sync_corpus_vectors(corpus, max_new=64)
        cand_limit = max(12, min(40, int(top_k) * 4))

        if self.qdrant is not None and self.qdrant.active:
            vec_scores: Dict[str, float] = {}
            # Query unfiltered first for cross-lingual & high recall, then optionally lang-filtered
            for hit in self.qdrant.search(q_vec, limit=cand_limit, lang_hint=None):
                pk = hit["point_key"]
                if pk:
                    vec_scores[pk] = max(vec_scores.get(pk, 0.0), float(hit["score"]))
            if lang_hint:
                for hit in self.qdrant.search(q_vec, limit=cand_limit, lang_hint=lang_hint):
                    pk = hit["point_key"]
                    if pk:
                        vec_scores[pk] = max(vec_scores.get(pk, 0.0), float(hit["score"]))
            if vec_scores:
                return vec_scores, f"qdrant_{self.qdrant.mode}"

        sqlite_scores = self._vector_search_sqlite_fallback(q_vec, corpus, limit=cand_limit)
        if sqlite_scores:
            return sqlite_scores, "sqlite_numpy"
        return {}, "lexical_fallback"

    def get_corpus_stats(self) -> Dict[str, Any]:
        corpus = self._get_all_corpus()
        custom_docs = self.list_custom_documents()
        learned_cnt = sum(1 for d in corpus if d.get("origin") == "learned_knowledge")
        qdrant_active = bool(self.qdrant and self.qdrant.active)
        qdrant_points = self.qdrant.count() if qdrant_active else 0
        cached_vectors = 0
        try:
            with _open_rag_db(self.db_path) as conn:
                r = conn.execute("SELECT COUNT(*) FROM lumi_rag_vectors").fetchone()
                cached_vectors = int(r[0]) if r else 0
        except Exception:
            pass
        return {
            "total_chunks": len(corpus),
            "kb_seed_chunks": len(self._kb_docs),
            "custom_chunks": self._custom_chunk_count,
            "learned_chunks": learned_cnt,
            "custom_documents": len(custom_docs),
            "qdrant_active": qdrant_active,
            "qdrant_mode": self.qdrant.mode if self.qdrant else "disabled",
            "qdrant_collection": self.qdrant.collection_name if self.qdrant else "",
            "indexed_vectors": max(qdrant_points, cached_vectors),
            "embedding_model": self.embedder.model,
            "embedding_dim": self.embedder.dim,
            "embedding_ready": self.embedder.is_available(),
        }

    def search(
        self,
        query: str,
        top_k: int = 4,
        alpha: float = 0.60,
        lang_hint: Optional[str] = None,
        min_score: float = 0.08,
    ) -> Dict[str, Any]:
        """Hybrid Vector (Qdrant + Gemini Embedding) + Okapi BM25 + TF-IDF Cosine RRF ranking."""
        t0 = time.perf_counter()
        try:
            raw_alpha = float(alpha)
            alpha = max(0.0, min(1.0, raw_alpha)) if math.isfinite(raw_alpha) else 0.60
        except (TypeError, ValueError):
            alpha = 0.60
        try:
            raw_min = float(min_score)
            min_score = max(0.0, min(1.0, raw_min)) if math.isfinite(raw_min) else 0.08
        except (TypeError, ValueError):
            min_score = 0.08

        q_tokens = tokenize_multilingual(query)
        corpus = self._get_all_corpus()
        if (not q_tokens and not str(query or "").strip()) or not corpus:
            return {
                "query": query,
                "results": [],
                "corpus_size": len(corpus),
                "retrieval_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "algorithm": "Hybrid Qdrant Vector + Okapi BM25 + TF-IDF RRF",
                "vector_backend": "none",
                "qdrant_active": bool(self.qdrant and self.qdrant.active),
                "vector_hits": 0,
            }

        idx_data = self._get_bm25_index(corpus)
        n_docs = idx_data["n_docs"]
        avgdl = idx_data["avgdl"]
        df = idx_data["df"]
        doc_tokens_list = idx_data["doc_tokens_list"]
        doc_tf_list = idx_data["doc_tf_list"]
        doc_tfidf_vecs = idx_data["doc_tfidf_vecs"]
        doc_norms = idx_data["doc_norms"]
        k1 = 1.5
        b = 0.75

        q_tf = collections.Counter(q_tokens)
        q_tfidf: Dict[str, float] = {}
        for term, cnt in q_tf.items():
            idf = math.log((n_docs + 1.0) / (df.get(term, 0) + 1.0)) + 1.0
            q_tfidf[term] = (1.0 + math.log(cnt)) * idf
        q_norm = math.sqrt(sum(v * v for v in q_tfidf.values())) or 1.0

        raw_bm25_scores: List[float] = []
        cos_scores: List[float] = []
        for i, toks in enumerate(doc_tokens_list):
            if not toks or not q_tokens:
                raw_bm25_scores.append(0.0)
                cos_scores.append(0.0)
                continue
            d_tf = doc_tf_list[i]
            dl = len(toks)
            bm25 = 0.0
            for term in q_tf:
                f = d_tf.get(term, 0)
                if f <= 0:
                    continue
                n_qi = df.get(term, 0)
                idf_bm25 = math.log(((n_docs - n_qi + 0.5) / (n_qi + 0.5)) + 1.0)
                denom = f + k1 * (1.0 - b + b * (dl / avgdl))
                bm25 += idf_bm25 * ((f * (k1 + 1.0)) / max(1e-9, denom))
            raw_bm25_scores.append(bm25)

            tv = doc_tfidf_vecs[i]
            dot = 0.0
            for term, q_w in q_tfidf.items():
                if term in tv:
                    dot += tv[term] * q_w
            cos_scores.append(dot / (q_norm * doc_norms[i]))

        # Optional Dense Semantic Vector retrieval via Qdrant / SQLite cache
        vec_scores_map, vec_backend = self._run_vector_search(query, corpus, top_k=top_k, lang_hint=lang_hint)
        has_vector_hits = len(vec_scores_map) > 0

        # Build Reciprocal Rank Fusion (RRF, k=60) ranks when vector hits exist
        lex_rank_map: Dict[str, int] = {}
        vec_rank_map: Dict[str, int] = {}
        max_bm25 = max(raw_bm25_scores) if raw_bm25_scores else 0.0

        if has_vector_hits:
            lex_pairs = [
                (corpus[i]["point_key"], (raw_bm25_scores[i] / max_bm25 if max_bm25 > 1e-9 else 0.0) * alpha + cos_scores[i] * (1.0 - alpha))
                for i in range(n_docs)
                if raw_bm25_scores[i] > 0.0 or cos_scores[i] > 0.0
            ]
            lex_pairs.sort(key=lambda x: -x[1])
            for rk, (pk, _) in enumerate(lex_pairs, start=1):
                lex_rank_map[pk] = rk

            vec_pairs = sorted(vec_scores_map.items(), key=lambda x: -x[1])
            for rk, (pk, _) in enumerate(vec_pairs, start=1):
                vec_rank_map[pk] = rk

        rrf_k = 60.0
        max_possible_rrf = (1.0 / (rrf_k + 1.0)) * 2.0

        scored: List[Dict[str, Any]] = []
        for i, doc in enumerate(corpus):
            pk = doc["point_key"]
            bm_norm = (raw_bm25_scores[i] / max_bm25) if max_bm25 > 1e-9 else 0.0
            tfidf_cos = cos_scores[i]
            vec_sim = float(vec_scores_map.get(pk, 0.0))

            if bm_norm <= 0.0 and tfidf_cos <= 0.0 and vec_sim <= 0.0:
                continue

            if has_vector_hits:
                rrf_raw = 0.0
                if pk in lex_rank_map:
                    rrf_raw += 1.0 / (rrf_k + lex_rank_map[pk])
                if pk in vec_rank_map:
                    rrf_raw += 1.0 / (rrf_k + vec_rank_map[pk])
                rrf_norm = min(1.0, rrf_raw / max_possible_rrf)
                hybrid = (0.45 * vec_sim) + (0.25 * bm_norm) + (0.15 * tfidf_cos) + (0.15 * rrf_norm)
                reported_cos = max(tfidf_cos, vec_sim)
            else:
                hybrid = alpha * bm_norm + (1.0 - alpha) * tfidf_cos
                reported_cos = tfidf_cos

            if lang_hint and doc.get("lang") == lang_hint[:2].lower():
                hybrid = min(1.0, hybrid * 1.06)

            if hybrid >= min_score:
                scored.append({
                    "citation_id": doc["id"],
                    "origin": doc["origin"],
                    "title": doc["title"],
                    "category": doc["category"],
                    "lang": doc["lang"],
                    "content": doc["content"],
                    "bm25_score": round(max(0.0, min(1.0, bm_norm)), 4),
                    "cosine_score": round(max(0.0, min(1.0, reported_cos)), 4),
                    "vector_score": round(max(0.0, min(1.0, vec_sim)), 4),
                    "hybrid_score": round(max(0.0, min(1.0, hybrid)), 4),
                })

        scored.sort(key=lambda x: (-x["hybrid_score"], -x["vector_score"], -x["cosine_score"]))
        hits = scored[: max(1, min(10, int(top_k)))]
        return {
            "query": query,
            "query_tokens": q_tokens[:16],
            "results": hits,
            "corpus_size": n_docs,
            "retrieval_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "algorithm": (
                "Hybrid Qdrant Vector + Okapi BM25 + TF-IDF RRF"
                if has_vector_hits
                else "Hybrid Okapi BM25 (k1=1.5, b=0.75) + TF-IDF Cosine"
            ),
            "vector_backend": vec_backend,
            "qdrant_active": bool(self.qdrant and self.qdrant.active),
            "vector_hits": len(vec_scores_map),
        }

    def answer_with_citations(
        self,
        query: str,
        lang: str = "vi",
        top_k: int = 3,
        min_score: float = 0.28,
        origin_filter: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Retrieve grounded document passages with inline citations."""
        res = self.search(query, top_k=max(top_k, 5) if origin_filter else top_k, lang_hint=lang, min_score=min_score)
        hits = res.get("results") or []
        if origin_filter:
            hits = [h for h in hits if h.get("origin") == origin_filter][:top_k]
        if not hits:
            return None
        top = hits[0]
        citations = [f"[{h['citation_id']}] {h['title']} (score={h['hybrid_score']:.2f})" for h in hits]
        return {
            "top_hit": top,
            "hits": hits,
            "citations": citations,
            "retrieval_ms": res["retrieval_ms"],
            "vector_backend": res.get("vector_backend", "none"),
            "answer_text": f"Theo tài liệu [{top['citation_id']} — {top['title']}]: {top['content']}",
        }

    def close(self):
        if self.qdrant is not None and self.qdrant.client is not None and self.qdrant.mode == "local":
            key = ("local", self.qdrant.local_path)
            with _QDRANT_POOL_LOCK:
                cli = _QDRANT_CLIENT_POOL.pop(key, None)
                if cli is not None:
                    try:
                        cli.close()
                    except Exception:
                        pass
            self.qdrant.client = None


_RAG_LOCK = threading.Lock()
_RAG_SINGLETON: Optional[HybridRAGEngine] = None


def get_hybrid_rag_engine(db_path: Optional[str] = None, kb_csv_path: Optional[str] = None) -> HybridRAGEngine:
    global _RAG_SINGLETON
    if db_path or kb_csv_path:
        return HybridRAGEngine(db_path=db_path, kb_csv_path=kb_csv_path)
    with _RAG_LOCK:
        if _RAG_SINGLETON is None:
            _RAG_SINGLETON = HybridRAGEngine()
        return _RAG_SINGLETON
