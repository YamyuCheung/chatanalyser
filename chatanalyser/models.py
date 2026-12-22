"""Core rich data models preserving Telegram structure, threads, salience, and citations."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class ChatMessage:
    msg_id: int
    chat_id: int
    timestamp: datetime
    sender: str
    text: str
    sender_id: Optional[str] = None
    sender_role: str = "member"  # owner | admin | bot | member
    reply_to_msg_id: Optional[int] = None
    reactions_count: int = 0
    is_pinned: bool = False
    forward_from: str = ""
    media_type: str = ""  # photo | document | voice | video | poll | ""
    file_name: str = ""
    urls: List[str] = field(default_factory=list)
    agreements_folded: int = 0
    is_noise: bool = False

    def iso_ts(self) -> str:
        return self.timestamp.strftime("%Y-%m-%d %H:%M")

    def role_prefix(self) -> str:
        if self.sender_role == "owner":
            return "[Owner] "
        if self.sender_role == "admin":
            return "[Admin] "
        if self.sender_role == "bot":
            return "[Bot] "
        return ""

    def format_line(self) -> str:
        tags = []
        if self.is_pinned:
            tags.append("PINNED")
        if self.reply_to_msg_id:
            tags.append(f"reply->#{self.reply_to_msg_id}")
        if self.reactions_count > 0:
            tags.append(f"reactions:{self.reactions_count}")
        if self.agreements_folded > 0:
            tags.append(f"+{self.agreements_folded} agrees")
        if self.forward_from:
            tags.append(f"fwd:{self.forward_from}")
        if self.file_name:
            tags.append(f"file:{self.file_name}")
        elif self.media_type:
            tags.append(f"media:{self.media_type}")
        tag_str = f" ({', '.join(tags)})" if tags else ""
        return f"[#{self.msg_id} | {self.iso_ts()}] {self.role_prefix()}{self.sender}{tag_str}: {self.text}"

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["timestamp"] = self.timestamp.isoformat()
        return d


@dataclass
class ConversationThread:
    thread_id: int
    chat_id: int
    messages: List[ChatMessage]
    salience_score: float = 0.0
    signals: Dict[str, Any] = field(default_factory=dict)
    entities: Dict[str, List[str]] = field(default_factory=dict)
    folded_agreements: int = 0

    @property
    def start_time(self) -> datetime:
        return self.messages[0].timestamp

    @property
    def end_time(self) -> datetime:
        return self.messages[-1].timestamp

    @property
    def msg_ids(self) -> List[int]:
        return [m.msg_id for m in self.messages]

    @property
    def participants(self) -> List[str]:
        seen = []
        for m in self.messages:
            if m.sender and m.sender not in seen:
                seen.append(m.sender)
        return seen

    def render_text(self, max_chars: Optional[int] = None) -> str:
        header = (
            f"=== Thread #{self.thread_id} "
            f"[{self.start_time.strftime('%Y-%m-%d %H:%M')} ~ {self.end_time.strftime('%H:%M')} | "
            f"msgs={len(self.messages)} | users={len(self.participants)} | "
            f"salience={self.salience_score:.2f}] ==="
        )
        lines = [header] + [m.format_line() for m in self.messages]
        out = "\n".join(lines)
        if max_chars and len(out) > max_chars:
            return out[: max_chars - 24] + "\n...[thread truncated]"
        return out


@dataclass
class PreprocessStats:
    raw_messages: int
    kept_messages: int
    noise_dropped: int
    agreements_folded: int
    threads_count: int
    raw_chars: int
    kept_chars: int

    @property
    def compression_ratio(self) -> float:
        if self.raw_messages <= 0:
            return 0.0
        return round(1.0 - (self.kept_messages / self.raw_messages), 4)


@dataclass
class RetrievedChunk:
    thread_id: int
    chat_id: int
    msg_ids: List[int]
    start_ts: str
    end_ts: str
    text: str
    salience_score: float
    fts_score: float = 0.0
    vector_score: float = 0.0
    rrf_score: float = 0.0


@dataclass
class Citation:
    msg_id: int
    sender: str
    timestamp: str
    excerpt: str
    verified: bool = True


@dataclass
class AnalysisReport:
    chat_id: int
    chat_name: str
    scene: str
    language: str
    mode: str
    markdown: str
    structured: Dict[str, Any] = field(default_factory=dict)
    citations: List[Citation] = field(default_factory=list)
    invalid_citations: List[int] = field(default_factory=list)
    stats: Optional[PreprocessStats] = None
    model_used: str = "extractive"
    latency_ms: int = 0
