"""ChatAnalyser v2.0 — Evidence-first Telegram Chat Intelligence & Self-Evolving RAG."""

__version__ = "2.0.0"

from .config import Settings, load_settings, load_tuning
from .models import (
    AnalysisReport,
    ChatMessage,
    Citation,
    ConversationThread,
    PreprocessStats,
    RetrievedChunk,
)
from .parsers import parse_chat_file, parse_plain_text, parse_telegram_json
from .preprocessor import ChatPreprocessor
from .store import ChatStore
from .llm import UnifiedLLMClient
from .analyzer import ChatAnalyzer

__all__ = [
    "__version__",
    "Settings",
    "load_settings",
    "load_tuning",
    "ChatMessage",
    "ConversationThread",
    "PreprocessStats",
    "RetrievedChunk",
    "Citation",
    "AnalysisReport",
    "parse_telegram_json",
    "parse_plain_text",
    "parse_chat_file",
    "ChatPreprocessor",
    "ChatStore",
    "UnifiedLLMClient",
    "ChatAnalyzer",
]
