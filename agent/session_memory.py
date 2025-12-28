"""
Session Memory - 會話記憶管理 (Fixed Version)

修復說明：
1. 為 sentence_transformers 和 sklearn 增加了 try-except 導入保護。
2. 如果沒有安裝 AI 庫，自動降級為無向量模式，避免程序崩潰。
"""

import json
import os
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict

# 引入向量庫 (帶安全保護)
try:
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity
    HAS_VECTOR_DB = True
except ImportError:
    print("警告: 未找到 sentence_transformers 或 sklearn，Session Memory 將不具備語義檢索功能。")
    HAS_VECTOR_DB = False
    SentenceTransformer = None
    cosine_similarity = None

# 懶加載模型單例
_EMBEDDING_MODEL = None

def get_embedding_model():
    global _EMBEDDING_MODEL
    if not HAS_VECTOR_DB:
        return None

    if _EMBEDDING_MODEL is None:
        try:
            print("[Memory] Loading embedding model...")
            _EMBEDDING_MODEL = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        except Exception as e:
            print(f"錯誤: 模型加載失敗: {e}")
            return None
    return _EMBEDDING_MODEL


@dataclass
class SessionContext:
    """單個會話的上下文"""
    chat_id: Optional[int] = None
    chat_name: str = ""
    messages: List[Dict[str, str]] = field(default_factory=list)
    mode: str = "analyze"
    request_endpoint: str = ""
    lessons: List[Dict[str, Any]] = field(default_factory=list)
    conversation_history: List[Dict[str, str]] = field(default_factory=list)
    last_analysis: str = ""
    last_action: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    language: str = "zh"

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> "SessionContext":
        return cls(**data)


class SessionMemory:
    """
    會話記憶管理器
    """

    def __init__(self, lessons_dir: str = "./lessons"):
        self._sessions: Dict[str, SessionContext] = {}
        self._lessons_dir = lessons_dir
        os.makedirs(lessons_dir, exist_ok=True)
        self._lesson_vectors: Dict[str, Any] = {}

    def get_or_create_session(self, session_id: str) -> SessionContext:
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionContext()
            self._load_lessons(session_id)
        return self._sessions[session_id]

    def get_session(self, session_id: str) -> Optional[SessionContext]:
        return self._sessions.get(session_id)

    def update_session(self, session_id: str, **kwargs) -> SessionContext:
        ctx = self.get_or_create_session(session_id)
        for key, value in kwargs.items():
            if hasattr(ctx, key):
                setattr(ctx, key, value)
        ctx.updated_at = datetime.now().isoformat()
        return ctx

    def set_chat_context(self, session_id: str, chat_id: int, chat_name: str,
                         messages: List[Dict[str, str]]) -> SessionContext:
        ctx = self.get_or_create_session(session_id)
        ctx.chat_id = chat_id
        ctx.chat_name = chat_name
        ctx.messages = messages
        ctx.updated_at = datetime.now().isoformat()
        return ctx

    def add_conversation_turn(self, session_id: str, role: str, content: str):
        ctx = self.get_or_create_session(session_id)
        ctx.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        if len(ctx.conversation_history) > 20:
            ctx.conversation_history = ctx.conversation_history[-20:]

    def get_messages_text(self, session_id: str) -> str:
        ctx = self.get_session(session_id)
        if not ctx or not ctx.messages:
            return ""
        return "\n".join([f"[{m.get('sender', 'User')}]: {m.get('text', '')}"
                          for m in ctx.messages])

    def get_recent_messages(self, session_id: str, count: int = 10) -> List[Dict]:
        ctx = self.get_session(session_id)
        if not ctx or not ctx.messages:
            return []
        return ctx.messages[-count:]

    # ===========================
    # Lessons 經驗管理
    # ===========================

    def add_lesson(self, session_id: str, lesson: Dict[str, Any]):
        """添加一條經驗（並計算向量）"""
        ctx = self.get_or_create_session(session_id)
        lesson["created_at"] = datetime.now().isoformat()

        ctx.lessons.append(lesson)

        # 嘗試計算向量
        if HAS_VECTOR_DB:
            self._update_vector_index(session_id, lesson)

        self._save_lessons(session_id)

    def _update_vector_index(self, session_id: str, new_lesson: Dict):
        """更新內存中的向量索引"""
        model = get_embedding_model()
        if not model:
            return

        text_to_embed = f"{new_lesson.get('user_request', '')} {new_lesson.get('insight', '')}"
        try:
            vector = model.encode([text_to_embed])[0]
            if session_id not in self._lesson_vectors:
                self._lesson_vectors[session_id] = []
            self._lesson_vectors[session_id].append(vector)
        except Exception as e:
            print(f"[Memory] Vector encoding failed: {e}")

    def get_relevant_lessons(self, session_id: str, query: str, limit: int = 3) -> List[Dict]:
        """
        🔥 智能檢索：獲取與當前 Query 最相似的歷史教訓
        """
        ctx = self.get_session(session_id)
        if not ctx or not ctx.lessons:
            return []

        if not HAS_VECTOR_DB:
            # 降級：如果沒有向量庫，簡單返回最新的幾條
            return ctx.lessons[-limit:]

        # 重建索引檢查
        if session_id not in self._lesson_vectors or len(self._lesson_vectors[session_id]) != len(ctx.lessons):
            self._rebuild_index(session_id, ctx.lessons)

        vectors = self._lesson_vectors.get(session_id)
        if not vectors or len(vectors) == 0:
            return []

        try:
            vectors_np = np.array(vectors)
            model = get_embedding_model()
            if not model: return ctx.lessons[-limit:]

            query_vec = model.encode([query])
            scores = cosine_similarity(query_vec, vectors_np)[0]

            top_indices = np.argsort(scores)[-limit:][::-1]

            relevant_lessons = []
            for idx in top_indices:
                score = scores[idx]
                if score > 0.3:
                    relevant_lessons.append(ctx.lessons[idx])

            return relevant_lessons
        except Exception as e:
            print(f"[Memory] Similarity search failed: {e}")
            return ctx.lessons[-limit:]

    def _rebuild_index(self, session_id: str, lessons: List[Dict]):
        """重建某個會話的向量索引"""
        model = get_embedding_model()
        if not model:
            return

        texts = [f"{l.get('user_request', '')} {l.get('insight', '')}" for l in lessons]
        if texts:
            try:
                embeddings = model.encode(texts)
                self._lesson_vectors[session_id] = list(embeddings)
            except Exception as e:
                print(f"[Memory] Index rebuild failed: {e}")

    def _get_lessons_path(self, session_id: str) -> str:
        ctx = self.get_session(session_id)
        if ctx and ctx.chat_id:
            return os.path.join(self._lessons_dir, f"chat_{ctx.chat_id}.json")
        return os.path.join(self._lessons_dir, f"session_{session_id[:8]}.json")

    def _save_lessons(self, session_id: str):
        ctx = self.get_session(session_id)
        if not ctx or not ctx.lessons:
            return
        try:
            path = self._get_lessons_path(session_id)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(ctx.lessons, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[SessionMemory] Failed to save lessons: {e}")

    def _load_lessons(self, session_id: str):
        ctx = self.get_session(session_id)
        if not ctx: return
        try:
            path = self._get_lessons_path(session_id)
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    ctx.lessons = json.load(f)
                    if HAS_VECTOR_DB:
                        self._rebuild_index(session_id, ctx.lessons)
        except Exception as e:
            print(f"[SessionMemory] Failed to load lessons: {e}")

    def load_past_lessons(self, chat_id: int) -> List[Dict]:
        path = os.path.join(self._lessons_dir, f"chat_{chat_id}.json")
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"[SessionMemory] Failed to load past lessons: {e}")
        return []

    def clear_session(self, session_id: str):
        if session_id in self._sessions:
            del self._sessions[session_id]


# 全局實例
session_memory = SessionMemory()