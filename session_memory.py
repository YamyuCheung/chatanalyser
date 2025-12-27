"""
Session Memory - 会话记忆管理

负责存储和管理每个用户会话的上下文信息，包括：
- 聊天记录
- 当前模式
- 历史经验（lessons）
"""

import json
import os
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict

# 引入向量库 (复用 planner 的依赖)
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# 懒加载模型单例，防止多处实例化占用内存
_EMBEDDING_MODEL = None

def get_embedding_model():
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is None:
        print("[Memory] Loading embedding model...")
        _EMBEDDING_MODEL = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    return _EMBEDDING_MODEL


@dataclass
class SessionContext:
    """单个会话的上下文"""
    chat_id: Optional[int] = None
    chat_name: str = ""
    messages: List[Dict[str, str]] = field(default_factory=list)
    mode: str = "analyze"  # analyze, question, suggest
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
    会话记忆管理器

    功能：
    1. 存储每个session的上下文
    2. 管理聊天消息历史
    3. 存储和加载历史经验（lessons）
    """

    def __init__(self, lessons_dir: str = "./lessons"):
        self._sessions: Dict[str, SessionContext] = {}
        self._lessons_dir = lessons_dir
        os.makedirs(lessons_dir, exist_ok=True)
        # 缓存向量数据 {session_id: matrix}
        self._lesson_vectors: Dict[str, Any] = {}

    def get_or_create_session(self, session_id: str) -> SessionContext:
        """获取或创建会话上下文"""
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionContext()
            # 尝试加载历史经验
            self._load_lessons(session_id)
        return self._sessions[session_id]

    def get_session(self, session_id: str) -> Optional[SessionContext]:
        """获取会话上下文"""
        return self._sessions.get(session_id)

    def update_session(self, session_id: str, **kwargs) -> SessionContext:
        """更新会话上下文"""
        ctx = self.get_or_create_session(session_id)
        for key, value in kwargs.items():
            if hasattr(ctx, key):
                setattr(ctx, key, value)
        ctx.updated_at = datetime.now().isoformat()
        return ctx

    def set_chat_context(self, session_id: str, chat_id: int, chat_name: str,
                         messages: List[Dict[str, str]]) -> SessionContext:
        """设置聊天上下文"""
        ctx = self.get_or_create_session(session_id)
        ctx.chat_id = chat_id
        ctx.chat_name = chat_name
        ctx.messages = messages
        ctx.updated_at = datetime.now().isoformat()
        return ctx

    def add_conversation_turn(self, session_id: str, role: str, content: str):
        """添加一轮对话"""
        ctx = self.get_or_create_session(session_id)
        ctx.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        # 保持最近20轮对话
        if len(ctx.conversation_history) > 20:
            ctx.conversation_history = ctx.conversation_history[-20:]

    def get_messages_text(self, session_id: str) -> str:
        """获取消息文本"""
        ctx = self.get_session(session_id)
        if not ctx or not ctx.messages:
            return ""
        return "\n".join([f"[{m.get('sender', 'User')}]: {m.get('text', '')}"
                          for m in ctx.messages])

    def get_recent_messages(self, session_id: str, count: int = 10) -> List[Dict]:
        """获取最近的N条消息"""
        ctx = self.get_session(session_id)
        if not ctx or not ctx.messages:
            return []
        return ctx.messages[-count:]

    # ===========================
    # Lessons 经验管理
    # ===========================

    def add_lesson(self, session_id: str, lesson: Dict[str, Any]):
        """添加一条经验（并计算向量）"""
        ctx = self.get_or_create_session(session_id)
        lesson["created_at"] = datetime.now().isoformat()

        # 1. 保存文本数据
        ctx.lessons.append(lesson)

        # 2. 计算并更新向量索引
        self._update_vector_index(session_id, lesson)

        # 持久化
        self._save_lessons(session_id)

    def _update_vector_index(self, session_id: str, new_lesson: Dict):
        """更新内存中的向量索引"""
        model = get_embedding_model()

        # 我们把 "User Request" 和 "Insight" 拼在一起做向量化
        # 这样以后遇到类似的请求，或者需要类似洞察的时候，都能搜到
        text_to_embed = f"{new_lesson.get('user_request', '')} {new_lesson.get('insight', '')}"
        vector = model.encode([text_to_embed])[0]

        if session_id not in self._lesson_vectors:
            self._lesson_vectors[session_id] = []

        self._lesson_vectors[session_id].append(vector)

    def get_relevant_lessons(self, session_id: str, query: str, limit: int = 3) -> List[Dict]:
        """
        🔥 智能检索：获取与当前 Query 最相似的历史教训
        """
        ctx = self.get_session(session_id)
        if not ctx or not ctx.lessons:
            return []

        # 如果没有向量索引（比如刚启动加载了旧JSON），先重建索引
        if session_id not in self._lesson_vectors or len(self._lesson_vectors[session_id]) != len(ctx.lessons):
            self._rebuild_index(session_id, ctx.lessons)

        vectors = np.array(self._lesson_vectors[session_id])
        if len(vectors) == 0:
            return []

        # 1. 计算查询向量
        model = get_embedding_model()
        query_vec = model.encode([query])

        # 2. 计算余弦相似度
        scores = cosine_similarity(query_vec, vectors)[0]

        # 3. 获取分数最高的 top_k 索引
        # argsort 返回从小到大的索引，所以取最后 limit 个并反转
        top_indices = np.argsort(scores)[-limit:][::-1]

        relevant_lessons = []
        for idx in top_indices:
            score = scores[idx]
            # 过滤掉相似度太低的（比如 < 0.3），避免强行关联
            if score > 0.3:
                lesson = ctx.lessons[idx]
                # 可以在这里把相似度也塞进去，用于调试
                # lesson['_score'] = float(score)
                relevant_lessons.append(lesson)

        # print(f"[Memory] Found {len(relevant_lessons)} relevant lessons for '{query}'")
        return relevant_lessons

    def _rebuild_index(self, session_id: str, lessons: List[Dict]):
        """重建某个会话的向量索引"""
        model = get_embedding_model()
        texts = [f"{l.get('user_request', '')} {l.get('insight', '')}" for l in lessons]
        if texts:
            embeddings = model.encode(texts)
            self._lesson_vectors[session_id] = list(embeddings)

    def _get_lessons_path(self, session_id: str) -> str:
        """获取经验文件路径"""
        # 使用chat_id作为文件名（如果有的话）
        ctx = self.get_session(session_id)
        if ctx and ctx.chat_id:
            return os.path.join(self._lessons_dir, f"chat_{ctx.chat_id}.json")
        return os.path.join(self._lessons_dir, f"session_{session_id[:8]}.json")

    def _save_lessons(self, session_id: str):
        """保存经验到文件"""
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
        """加载经验时，顺便重建向量索引"""

        # 原有的加载逻辑
        ctx = self.get_session(session_id)
        if not ctx: return
        try:
            path = self._get_lessons_path(session_id)
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    ctx.lessons = json.load(f)
                    # 🔥 加载完数据后，立即重建向量索引
                    self._rebuild_index(session_id, ctx.lessons)
        except Exception as e:
            print(f"[SessionMemory] Failed to load lessons: {e}")

    def load_past_lessons(self, chat_id: int) -> List[Dict]:
        """加载指定聊天的历史经验"""
        path = os.path.join(self._lessons_dir, f"chat_{chat_id}.json")
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"[SessionMemory] Failed to load past lessons: {e}")
        return []

    def clear_session(self, session_id: str):
        """清除会话"""
        if session_id in self._sessions:
            del self._sessions[session_id]


# 全局实例
session_memory = SessionMemory()
