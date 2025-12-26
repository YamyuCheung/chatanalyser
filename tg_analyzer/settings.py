from __future__ import annotations
import os
from dotenv import load_dotenv

load_dotenv()

def _get_bool(name: str, default: bool=False) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "y", "on")

# =========================================================
# 修改部分：内置官方 Key，实现“即开即用”
# =========================================================

# 1. 定义官方通用的 Telegram Android Key (无需申请，直接使用)
# OFFICIAL_API_ID = 6
# OFFICIAL_API_HASH = "eb06d4abfb49dc3eeb1aeb98ae0f581e"

# 2. 逻辑修改：
# 如果用户在 .env 里填了自己的 ID，就用用户的；
# 如果用户没填（例如新用户），就自动使用上面的官方 Key。

env_api_id = os.getenv("TELEGRAM_API_ID")
TELEGRAM_API_ID: int = int(env_api_id) if env_api_id else OFFICIAL_API_ID

TELEGRAM_API_HASH: str = os.getenv("TELEGRAM_API_HASH") or OFFICIAL_API_HASH

# 3. Session 名称设置一个默认值（比如叫 'user'），这样用户连 .env 都不用建
TELEGRAM_SESSION: str = os.getenv("TELEGRAM_SESSION", "user_session")

# =========================================================
# 下面的内容保持原样，不需要改动
# =========================================================

DEFAULT_CHATS: str = os.getenv("DEFAULT_CHATS", "")

DB_PATH: str = os.getenv("DB_PATH", "./data/messages.sqlite")
INDEX_DIR: str = os.getenv("INDEX_DIR", "./data/index")

OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_CHAT_MODEL: str = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:7b-instruct")
OLLAMA_EMBED_MODEL: str = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

CLOUD_PROVIDER: str = os.getenv("CLOUD_PROVIDER", "")
CLOUD_BASE_URL: str = os.getenv("CLOUD_BASE_URL", "")
CLOUD_API_KEY: str = os.getenv("CLOUD_API_KEY", "")
CLOUD_MODEL: str = os.getenv("CLOUD_MODEL", "")

REDACT_PERSONAL: bool = _get_bool("REDACT_PERSONAL", True)

# 新增：Session 存放目录
SESSIONS_DIR = "sessions"
if not os.path.exists(SESSIONS_DIR):
    os.makedirs(SESSIONS_DIR)

def get_session_path(session_id):
    """根据 ID 获取 session 文件路径"""
    return os.path.join(SESSIONS_DIR, f"{session_id}")