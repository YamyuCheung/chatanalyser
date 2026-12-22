"""Zero-crash configuration loader supporting .env files, environment variables, and tuning.json."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

PACKAGE_DIR = Path(__file__).resolve().parent
TUNING_PATH = PACKAGE_DIR / "tuning.json"


def _load_dotenv_file(env_path: Optional[str] = None) -> Dict[str, str]:
    """Minimal stdlib .env parser (does not require python-dotenv)."""
    candidates = []
    if env_path:
        candidates.append(Path(env_path))
    candidates.append(Path.cwd() / ".env")
    candidates.append(PACKAGE_DIR.parent / ".env")

    loaded: Dict[str, str] = {}
    for p in candidates:
        if p.is_file():
            try:
                for raw in p.read_text(encoding="utf-8").splitlines():
                    line = raw.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    val = v.strip()
                    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                        val = val[1:-1]
                    loaded[k.strip()] = val
            except OSError:
                pass
            break
    return loaded


def _get_env(key: str, file_env: Dict[str, str], default: str = "") -> str:
    if key in os.environ and os.environ[key] != "":
        return os.environ[key]
    if key in file_env and file_env[key] != "":
        return file_env[key]
    return default


def _get_bool(key: str, file_env: Dict[str, str], default: bool = False) -> bool:
    raw = _get_env(key, file_env, "")
    if not raw:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "y", "on")


def _get_int(key: str, file_env: Dict[str, str], default: int = 0) -> int:
    raw = _get_env(key, file_env, "")
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


@dataclass
class Settings:
    # Storage paths
    data_dir: str = "./data"
    db_path: str = "./data/chatanalyser.sqlite"
    sessions_dir: str = "./data/sessions"

    # LLM Provider: auto | openai | ollama | anthropic | gemini | extractive
    llm_provider: str = "auto"
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""
    llm_timeout_sec: int = 90

    # Local Ollama (works out-of-the-box with zero API key!)
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "qwen2.5:7b-instruct"
    ollama_embed_model: str = "nomic-embed-text"

    # Optional cloud embedding (uses OpenAI-compatible /embeddings if configured)
    embed_provider: str = "auto"  # auto | ollama | openai | none
    embed_model: str = ""

    # Optional Telegram Live API (ONLY required for live QR login mode; offline JSON mode needs none!)
    telegram_api_id: int = 0
    telegram_api_hash: str = ""

    # Privacy & UI defaults
    redact_pii: bool = False
    default_lang: str = "en"
    web_host: str = "0.0.0.0"
    web_port: int = 7861

    # Optional Telegram alert for automated evolution PRs
    evolve_tg_bot_token: str = ""
    evolve_tg_chat_id: str = ""

    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def has_telegram_credentials(self) -> bool:
        return self.telegram_api_id > 0 and bool(self.telegram_api_hash.strip())

    def ensure_dirs(self) -> None:
        Path(self.data_dir).mkdir(parents=True, exist_ok=True)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.sessions_dir).mkdir(parents=True, exist_ok=True)


def load_settings(env_path: Optional[str] = None) -> Settings:
    fe = _load_dotenv_file(env_path)
    data_dir = _get_env("DATA_DIR", fe, "./data")
    db_path = _get_env("DB_PATH", fe, str(Path(data_dir) / "chatanalyser.sqlite"))
    sessions_dir = _get_env("SESSIONS_DIR", fe, str(Path(data_dir) / "sessions"))

    # Backward-compatible aliases from v1/v2 (CLOUD_API_KEY / CLOUD_BASE_URL / CLOUD_MODEL)
    api_key = (
        _get_env("LLM_API_KEY", fe)
        or _get_env("OPENAI_API_KEY", fe)
        or _get_env("CLOUD_API_KEY", fe)
    )
    base_url = (
        _get_env("LLM_BASE_URL", fe)
        or _get_env("OPENAI_BASE_URL", fe)
        or _get_env("CLOUD_BASE_URL", fe)
    )
    model = (
        _get_env("LLM_MODEL", fe)
        or _get_env("CLOUD_MODEL", fe)
    )
    provider = _get_env("LLM_PROVIDER", fe) or _get_env("CLOUD_PROVIDER", fe, "auto")

    return Settings(
        data_dir=data_dir,
        db_path=db_path,
        sessions_dir=sessions_dir,
        llm_provider=provider.lower().strip(),
        llm_api_key=api_key.strip(),
        llm_base_url=base_url.strip().rstrip("/"),
        llm_model=model.strip(),
        llm_timeout_sec=max(10, _get_int("LLM_TIMEOUT_SEC", fe, 90)),
        ollama_base_url=_get_env("OLLAMA_BASE_URL", fe, "http://localhost:11434").rstrip("/"),
        ollama_chat_model=_get_env("OLLAMA_CHAT_MODEL", fe, "qwen2.5:7b-instruct"),
        ollama_embed_model=_get_env("OLLAMA_EMBED_MODEL", fe, "nomic-embed-text"),
        embed_provider=_get_env("EMBED_PROVIDER", fe, "auto").lower().strip(),
        embed_model=_get_env("EMBED_MODEL", fe, ""),
        telegram_api_id=_get_int("TELEGRAM_API_ID", fe, 0),
        telegram_api_hash=_get_env("TELEGRAM_API_HASH", fe, ""),
        redact_pii=_get_bool("REDACT_PERSONAL", fe, False) or _get_bool("REDACT_PII", fe, False),
        default_lang=_get_env("DEFAULT_LANG", fe, "en").lower().strip(),
        web_host=_get_env("WEB_HOST", fe, "0.0.0.0"),
        web_port=_get_int("WEB_PORT", fe, 7861),
        evolve_tg_bot_token=_get_env("EVOLVE_TG_BOT_TOKEN", fe, ""),
        evolve_tg_chat_id=_get_env("EVOLVE_TG_CHAT_ID", fe, ""),
    )


def load_tuning(path: Optional[str] = None) -> Dict[str, Any]:
    target = Path(path) if path else TUNING_PATH
    with target.open("r", encoding="utf-8") as f:
        return json.load(f)
