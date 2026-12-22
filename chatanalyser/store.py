"""
SQLite3 + FTS5 (CJK-aware) + Optional Dense Vector Cosine Hybrid RAG Store & Lessons Memory.
Zero external vector-DB binaries required; uses numpy when available with pure-Python fallback.
"""
from __future__ import annotations

import array
import json
import math
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .config import load_tuning
from .models import ChatMessage, ConversationThread, RetrievedChunk

CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]+")
WORD_RE = re.compile(r"[A-Za-z0-9_\u0400-\u04ff]{2,}")

# High-frequency stop words across EN/ZH/RU stripped from FTS query expansion (not from storage)
QUERY_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "what", "when", "where", "who", "how",
    "was", "were", "are", "is", "did", "does", "about", "from", "into", "have", "has",
    "什么", "怎么", "哪个", "哪些", "请问", "一下", "我们", "大家", "聊天", "记录", "里面", "关于", "说了",
    "что", "как", "где", "когда", "кто", "про", "или", "это", "был", "было", "для",
}


def build_cjk_fts_tokens(text: str) -> str:
    """
    Generate zero-dependency CJK character bigrams + unigrams + alphanumeric/Cyrillic tokens
    so SQLite FTS5 matches Chinese/English/Russian keywords, codes, URLs, and dates accurately.
    """
    tokens: List[str] = []
    for run in CJK_RUN_RE.findall(text or ""):
        if len(run) == 1:
            tokens.append(run)
        else:
            for i in range(len(run) - 1):
                tokens.append(run[i : i + 2])
            if len(run) <= 4:
                tokens.append(run)
    for w in WORD_RE.findall((text or "").lower()):
        tokens.append(w)
    return " ".join(tokens)


def build_fts_query(query: str) -> str:
    """Build a safe SQLite FTS5 MATCH expression combining word & CJK bigram terms."""
    terms: List[str] = []
    seen = set()

    for w in WORD_RE.findall((query or "").lower()):
        if w not in QUERY_STOPWORDS and w not in seen:
            seen.add(w)
            terms.append(f'"{w}"')

    for run in CJK_RUN_RE.findall(query or ""):
        if len(run) == 1:
            if run not in seen:
                seen.add(run)
                terms.append(f'"{run}"')
        else:
            for i in range(len(run) - 1):
                bg = run[i : i + 2]
                if bg not in QUERY_STOPWORDS and bg not in seen:
                    seen.add(bg)
                    terms.append(f'"{bg}"')

    if not terms:
        # Fallback: include even short tokens if query was tiny
        for ch in re.findall(r"[\u4e00-\u9fffA-Za-z0-9\u0400-\u04ff]+", (query or "").lower()):
            if ch not in seen:
                seen.add(ch)
                terms.append(f'"{ch}"')

    return " OR ".join(terms[:24])


def _pack_vector(vec: Sequence[float]) -> bytes:
    arr = array.array("f", (float(x) for x in vec))
    return arr.tobytes()


def _unpack_vector(blob: bytes) -> List[float]:
    arr = array.array("f")
    arr.frombytes(blob)
    return list(arr)


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na <= 1e-12 or nb <= 1e-12:
        return 0.0
    return dot / (na * nb)


class ChatStore:
    """Persistent SQLite3 store for messages, reconstructed threads, hybrid FTS5+vector index, and lessons."""

    def __init__(self, db_path: str = "./data/chatanalyser.sqlite", tuning: Optional[Dict[str, Any]] = None):
        self.db_path = db_path
        self.tuning = tuning if tuning is not None else load_tuning()
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._mem_conn: Optional[sqlite3.Connection] = None
        if db_path == ":memory:":
            self._mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
            self._mem_conn.row_factory = sqlite3.Row
        self._init_schema()

    def _conn(self) -> sqlite3.Connection:
        if self._mem_conn is not None:
            return self._mem_conn
        conn = sqlite3.connect(self.db_path, timeout=20)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        conn = self._conn()
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS chats (
                chat_id INTEGER PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '',
                message_count INTEGER NOT NULL DEFAULT 0,
                thread_count INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS messages (
                chat_id INTEGER NOT NULL,
                msg_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                sender TEXT NOT NULL,
                sender_role TEXT NOT NULL DEFAULT 'member',
                reply_to_msg_id INTEGER,
                reactions_count INTEGER NOT NULL DEFAULT 0,
                is_pinned INTEGER NOT NULL DEFAULT 0,
                agreements_folded INTEGER NOT NULL DEFAULT 0,
                text TEXT NOT NULL,
                urls_json TEXT NOT NULL DEFAULT '[]',
                PRIMARY KEY (chat_id, msg_id)
            );
            CREATE INDEX IF NOT EXISTS idx_messages_chat_ts ON messages(chat_id, ts);

            CREATE TABLE IF NOT EXISTS threads (
                chat_id INTEGER NOT NULL,
                thread_id INTEGER NOT NULL,
                start_ts TEXT NOT NULL,
                end_ts TEXT NOT NULL,
                msg_ids_json TEXT NOT NULL,
                participants_json TEXT NOT NULL,
                salience_score REAL NOT NULL DEFAULT 0.0,
                signals_json TEXT NOT NULL DEFAULT '{}',
                entities_json TEXT NOT NULL DEFAULT '{}',
                text TEXT NOT NULL,
                embedding_blob BLOB,
                PRIMARY KEY (chat_id, thread_id)
            );
            CREATE INDEX IF NOT EXISTS idx_threads_chat_salience ON threads(chat_id, salience_score DESC);

            CREATE VIRTUAL TABLE IF NOT EXISTS threads_fts USING fts5(
                chat_id UNINDEXED,
                thread_id UNINDEXED,
                raw_text,
                cjk_tokens,
                tokenize='unicode61'
            );

            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                scene TEXT NOT NULL DEFAULT 'auto',
                user_request TEXT NOT NULL DEFAULT '',
                insight TEXT NOT NULL DEFAULT '',
                improvement TEXT NOT NULL DEFAULT '',
                feedback_score INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_lessons_chat ON lessons(chat_id, id DESC);
            """
        )
        conn.commit()
        if self._mem_conn is None:
            conn.close()

    def index_chat(
        self,
        chat_id: int,
        chat_title: str,
        raw_messages: List[ChatMessage],
        threads: List[ConversationThread],
        embed_fn: Optional[Callable[[List[str]], List[List[float]]]] = None,
    ) -> int:
        """Persist raw messages + reconstructed threads into SQLite + FTS5 (+ optional embeddings)."""
        now_iso = datetime.now().isoformat(timespec="seconds")
        thread_texts = [t.render_text() for t in threads]
        embeddings: List[Optional[bytes]] = [None] * len(threads)

        if embed_fn and thread_texts:
            try:
                vecs = embed_fn([txt[:2500] for txt in thread_texts])
                if len(vecs) == len(threads):
                    embeddings = [_pack_vector(v) if v else None for v in vecs]
            except Exception:
                # Graceful degradation to FTS5 lexical + salience retrieval
                embeddings = [None] * len(threads)

        conn = self._conn()
        try:
            conn.execute(
                """
                INSERT INTO chats(chat_id, title, message_count, thread_count, updated_at)
                VALUES(?, ?, ?, ?, ?)
                ON CONFLICT(chat_id) DO UPDATE SET
                    title=excluded.title,
                    message_count=excluded.message_count,
                    thread_count=excluded.thread_count,
                    updated_at=excluded.updated_at
                """,
                (int(chat_id), chat_title, len(raw_messages), len(threads), now_iso),
            )
            conn.execute("DELETE FROM messages WHERE chat_id=?", (int(chat_id),))
            conn.executemany(
                """
                INSERT OR REPLACE INTO messages(
                    chat_id, msg_id, ts, sender, sender_role, reply_to_msg_id,
                    reactions_count, is_pinned, agreements_folded, text, urls_json
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        int(chat_id),
                        int(m.msg_id),
                        m.timestamp.isoformat(timespec="seconds"),
                        m.sender,
                        m.sender_role,
                        m.reply_to_msg_id,
                        int(m.reactions_count),
                        1 if m.is_pinned else 0,
                        int(m.agreements_folded),
                        m.text,
                        json.dumps(m.urls, ensure_ascii=False),
                    )
                    for m in raw_messages
                ],
            )

            conn.execute("DELETE FROM threads WHERE chat_id=?", (int(chat_id),))
            conn.execute("DELETE FROM threads_fts WHERE chat_id=?", (int(chat_id),))

            for t, txt, emb in zip(threads, thread_texts, embeddings):
                conn.execute(
                    """
                    INSERT INTO threads(
                        chat_id, thread_id, start_ts, end_ts, msg_ids_json, participants_json,
                        salience_score, signals_json, entities_json, text, embedding_blob
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        int(chat_id),
                        int(t.thread_id),
                        t.start_time.isoformat(timespec="seconds"),
                        t.end_time.isoformat(timespec="seconds"),
                        json.dumps(t.msg_ids),
                        json.dumps(t.participants, ensure_ascii=False),
                        float(t.salience_score),
                        json.dumps(t.signals, ensure_ascii=False),
                        json.dumps(t.entities, ensure_ascii=False),
                        txt,
                        emb,
                    ),
                )
                conn.execute(
                    "INSERT INTO threads_fts(chat_id, thread_id, raw_text, cjk_tokens) VALUES(?, ?, ?, ?)",
                    (int(chat_id), int(t.thread_id), txt, build_cjk_fts_tokens(txt)),
                )
            conn.commit()
            return len(threads)
        finally:
            if self._mem_conn is None:
                conn.close()

    def get_message_lookup(self, chat_id: int) -> Dict[int, Dict[str, Any]]:
        conn = self._conn()
        try:
            rows = conn.execute(
                "SELECT msg_id, ts, sender, text FROM messages WHERE chat_id=?",
                (int(chat_id),),
            ).fetchall()
            return {int(r["msg_id"]): dict(r) for r in rows}
        finally:
            if self._mem_conn is None:
                conn.close()

    def search_threads(
        self,
        chat_id: int,
        query: str,
        *,
        top_k: Optional[int] = None,
        embed_fn: Optional[Callable[[List[str]], List[List[float]]]] = None,
        dt_from: Optional[str] = None,
        dt_to: Optional[str] = None,
    ) -> List[RetrievedChunk]:
        """
        Hybrid RRF retrieval combining:
        1. CJK-aware SQLite FTS5 BM25 lexical search (exact names, numbers, dates, URLs, keywords)
        2. Dense vector cosine similarity (semantic paraphrases, when embeddings exist)
        3. Normalized salience prior (breaks ties in favor of high-value decision threads)
        """
        rcfg = self.tuning.get("retrieval", {})
        k_out = int(top_k or rcfg.get("default_top_k", 6))
        rrf_k = float(rcfg.get("rrf_k", 60))
        fts_w = float(rcfg.get("fts_weight", 1.15))
        vec_w = float(rcfg.get("vector_weight", 1.0))
        sal_w = float(rcfg.get("salience_boost_weight", 0.15))

        conn = self._conn()
        try:
            all_rows = conn.execute(
                "SELECT * FROM threads WHERE chat_id=? ORDER BY thread_id ASC",
                (int(chat_id),),
            ).fetchall()
            if not all_rows:
                return []

            threads_by_id: Dict[int, sqlite3.Row] = {}
            for r in all_rows:
                if dt_from and r["end_ts"] < dt_from:
                    continue
                if dt_to and r["start_ts"] > dt_to:
                    continue
                threads_by_id[int(r["thread_id"])] = r
            if not threads_by_id:
                return []

            # 1. Lexical FTS5 BM25 ranking
            fts_ranks: Dict[int, Tuple[int, float]] = {}
            fts_q = build_fts_query(query)
            if fts_q:
                try:
                    fts_rows = conn.execute(
                        """
                        SELECT thread_id, bm25(threads_fts) AS rank_score
                        FROM threads_fts
                        WHERE chat_id=? AND threads_fts MATCH ?
                        ORDER BY rank_score ASC
                        LIMIT ?
                        """,
                        (int(chat_id), fts_q, max(30, k_out * 5)),
                    ).fetchall()
                    r_idx = 1
                    for fr in fts_rows:
                        tid = int(fr["thread_id"])
                        if tid in threads_by_id:
                            # bm25() in SQLite is negative (lower = better); invert to positive score
                            fts_ranks[tid] = (r_idx, max(0.0, -float(fr["rank_score"])))
                            r_idx += 1
                except sqlite3.OperationalError:
                    pass

            # 2. Dense vector cosine ranking (if embeddings are present and embed_fn is supplied)
            vec_ranks: Dict[int, Tuple[int, float]] = {}
            has_any_emb = any(r["embedding_blob"] is not None for r in threads_by_id.values())
            if has_any_emb and embed_fn:
                try:
                    q_vecs = embed_fn([query])
                    if q_vecs and q_vecs[0]:
                        qv = q_vecs[0]
                        scored_vec = []
                        for tid, row in threads_by_id.items():
                            if row["embedding_blob"]:
                                tv = _unpack_vector(row["embedding_blob"])
                                sim = _cosine_similarity(qv, tv)
                                scored_vec.append((tid, sim))
                        scored_vec.sort(key=lambda x: x[1], reverse=True)
                        for idx, (tid, sim) in enumerate(scored_vec, start=1):
                            if sim > 0.0:
                                vec_ranks[tid] = (idx, sim)
                except Exception:
                    pass

            # 3. Direct substring bonus for exact IDs/URLs/numbers missed by tokenization
            q_lower = (query or "").strip().lower()
            exact_hits = set()
            for tok in re.findall(r"(?:https?://\S+|#\d+|v\d+\.\d+|[A-Za-z0-9_-]{4,})", q_lower):
                for tid, row in threads_by_id.items():
                    if tok in row["text"].lower():
                        exact_hits.add(tid)

            # 4. Fuse via RRF + subtle salience prior
            max_sal = max((float(r["salience_score"]) for r in threads_by_id.values()), default=1.0) or 1.0
            candidate_ids = set(fts_ranks.keys()) | set(vec_ranks.keys()) | exact_hits
            if not candidate_ids:
                # Fallback: return top salience threads when query had zero lexical/vector overlap
                candidate_ids = set(threads_by_id.keys())

            results: List[RetrievedChunk] = []
            for tid in candidate_ids:
                row = threads_by_id[tid]
                rrf = 0.0
                fts_score = 0.0
                vec_score = 0.0
                if tid in fts_ranks:
                    rk, fts_score = fts_ranks[tid]
                    rrf += fts_w / (rrf_k + rk)
                if tid in vec_ranks:
                    rk, vec_score = vec_ranks[tid]
                    rrf += vec_w / (rrf_k + rk)
                if tid in exact_hits:
                    rrf += 0.015
                sal_norm = float(row["salience_score"]) / max_sal
                rrf += sal_w * (sal_norm / (rrf_k + 1.0))

                results.append(
                    RetrievedChunk(
                        thread_id=tid,
                        chat_id=int(chat_id),
                        msg_ids=json.loads(row["msg_ids_json"]),
                        start_ts=row["start_ts"],
                        end_ts=row["end_ts"],
                        text=row["text"],
                        salience_score=float(row["salience_score"]),
                        fts_score=round(fts_score, 4),
                        vector_score=round(vec_score, 4),
                        rrf_score=round(rrf, 6),
                    )
                )

            results.sort(key=lambda c: (c.rrf_score, c.salience_score), reverse=True)
            return results[:k_out]
        finally:
            if self._mem_conn is None:
                conn.close()

    # --- Adaptive Reflection & Lessons Store ---

    def add_lesson(
        self,
        chat_id: Optional[int],
        scene: str,
        user_request: str,
        insight: str,
        improvement: str = "",
        feedback_score: int = 0,
    ) -> int:
        now_iso = datetime.now().isoformat(timespec="seconds")
        conn = self._conn()
        try:
            cur = conn.execute(
                """
                INSERT INTO lessons(chat_id, scene, user_request, insight, improvement, feedback_score, created_at)
                VALUES(?, ?, ?, ?, ?, ?, ?)
                """,
                (chat_id, scene, user_request[:300], insight[:500], improvement[:500], int(feedback_score), now_iso),
            )
            conn.commit()
            return int(cur.lastrowid)
        finally:
            if self._mem_conn is None:
                conn.close()

    def get_recent_lessons(self, chat_id: Optional[int] = None, limit: int = 5) -> List[Dict[str, Any]]:
        conn = self._conn()
        try:
            if chat_id is not None:
                rows = conn.execute(
                    "SELECT * FROM lessons WHERE chat_id=? ORDER BY feedback_score DESC, id DESC LIMIT ?",
                    (int(chat_id), int(limit)),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM lessons ORDER BY feedback_score DESC, id DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
            return [dict(r) for r in rows]
        finally:
            if self._mem_conn is None:
                conn.close()
