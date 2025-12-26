"""
Session Memory - 会话记忆管理

负责存储和管理每个用户会话的上下文信息，包括：
- 聊天记录
- 当前模式
- 历史经验（lessons）
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict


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
        """添加一条经验"""
        ctx = self.get_or_create_session(session_id)
        lesson["created_at"] = datetime.now().isoformat()
        ctx.lessons.append(lesson)
        # 保持最近50条经验
        if len(ctx.lessons) > 50:
            ctx.lessons = ctx.lessons[-50:]
        # 持久化
        self._save_lessons(session_id)
    
    def get_relevant_lessons(self, session_id: str, query: str, 
                            limit: int = 5) -> List[Dict]:
        """获取与查询相关的经验（简单实现：返回最近的经验）"""
        ctx = self.get_session(session_id)
        if not ctx or not ctx.lessons:
            return []
        # TODO: 可以用向量相似度搜索来优化
        return ctx.lessons[-limit:]
    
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
        """从文件加载经验"""
        ctx = self.get_session(session_id)
        if not ctx:
            return
        try:
            path = self._get_lessons_path(session_id)
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    ctx.lessons = json.load(f)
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
