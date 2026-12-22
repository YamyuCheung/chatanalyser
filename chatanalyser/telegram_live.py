"""
Optional Live Telegram Integration (Telethon QR Login & Rich Message Fetcher).
Lazily imports `telethon` so offline JSON mode, CLI, evals, and evolution work with zero Telethon dependency.
"""
from __future__ import annotations

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .config import Settings, load_settings
from .models import ChatMessage
from .parsers import _extract_urls, redact_pii_text


class TelegramLiveUnavailable(RuntimeError):
    pass


class TelegramLiveManager:
    """Manages per-session Telethon clients with rich metadata extraction (id, date, reply_to, reactions, pinned, admin)."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or load_settings()
        self.active_clients: Dict[str, Any] = {}
        self.qr_states: Dict[str, Any] = {}

    def _require_telethon(self):
        try:
            from telethon import TelegramClient  # noqa: F401
        except ImportError as e:
            raise TelegramLiveUnavailable(
                "Live Telegram mode requires `telethon` (`pip install telethon qrcode[pil]`). "
                "You can also upload Telegram Desktop `result.json` with zero login!"
            ) from e
        if not self.settings.has_telegram_credentials:
            raise TelegramLiveUnavailable(
                "TELEGRAM_API_ID and TELEGRAM_API_HASH are not configured in `.env`. "
                "Apply free at https://my.telegram.org or use offline `result.json` upload mode."
            )

    def get_client(self, session_id: str):
        self._require_telethon()
        if session_id in self.active_clients:
            return self.active_clients[session_id]

        from telethon import TelegramClient

        self.settings.ensure_dirs()
        session_base = str(Path(self.settings.sessions_dir) / f"tg_{session_id}")
        client = TelegramClient(
            session_base,
            self.settings.telegram_api_id,
            self.settings.telegram_api_hash,
            device_model="ChatAnalyser v2",
            system_version="Linux",
            app_version="2.0.0",
        )
        self.active_clients[session_id] = client
        return client

    async def cleanup_session(self, session_id: str) -> None:
        client = self.active_clients.pop(session_id, None)
        self.qr_states.pop(session_id, None)
        if client is not None and client.is_connected():
            await client.disconnect()

    async def fetch_rich_messages(
        self,
        session_id: str,
        chat_id: int,
        *,
        limit: int = 300,
        start_dt: Optional[datetime] = None,
        end_dt: Optional[datetime] = None,
        redact_pii: bool = False,
    ) -> Tuple[str, List[ChatMessage]]:
        """Fetch messages preserving ALL structural signals needed for high-precision summarization."""
        from telethon.tl.types import ChannelParticipantsAdmins

        client = self.get_client(session_id)
        if not client.is_connected():
            await client.connect()
        if not await client.is_user_authorized():
            raise TelegramLiveUnavailable("Telegram session is not logged in.")

        entity = await client.get_entity(chat_id)
        chat_name = getattr(entity, "title", None) or getattr(entity, "first_name", None) or f"Chat {chat_id}"

        admin_ids: Set[int] = set()
        try:
            async for user in client.iter_participants(entity, filter=ChannelParticipantsAdmins):
                if getattr(user, "id", None):
                    admin_ids.add(int(user.id))
        except Exception:
            pass

        collected: List[ChatMessage] = []
        iter_kwargs: Dict[str, Any] = {}
        if start_dt and end_dt:
            iter_kwargs["offset_date"] = end_dt
        else:
            iter_kwargs["limit"] = max(1, int(limit))

        async for msg in client.iter_messages(entity, **iter_kwargs):
            ts = msg.date.replace(tzinfo=None) if getattr(msg, "date", None) else datetime.now()
            if start_dt and ts < start_dt:
                break

            text = (getattr(msg, "message", None) or getattr(msg, "text", None) or "").strip()
            media_type = ""
            if getattr(msg, "photo", None):
                media_type = "photo"
            elif getattr(msg, "voice", None):
                media_type = "voice"
            elif getattr(msg, "video", None):
                media_type = "video"
            elif getattr(msg, "poll", None):
                media_type = "poll"
            elif getattr(msg, "document", None):
                media_type = "document"

            file_name = ""
            if getattr(msg, "file", None) is not None:
                file_name = str(getattr(msg.file, "name", None) or "").strip()

            if not text and not media_type:
                continue
            if not text and media_type:
                text = f"[{media_type}: {file_name}]" if file_name else f"[{media_type}]"
            if redact_pii:
                text = redact_pii_text(text)

            sender_name = "Unknown"
            sender_id = getattr(msg, "sender_id", None)
            sender_role = "member"
            sender_obj = getattr(msg, "sender", None)
            if sender_obj is not None:
                fn = getattr(sender_obj, "first_name", "") or ""
                ln = getattr(sender_obj, "last_name", "") or ""
                sender_name = (" ".join(x for x in (fn, ln) if x).strip()
                               or getattr(sender_obj, "title", "")
                               or getattr(sender_obj, "username", "")
                               or "Unknown")
                if getattr(sender_obj, "bot", False):
                    sender_role = "bot"
            if sender_id and int(sender_id) in admin_ids:
                sender_role = "admin"

            reply_to = getattr(msg, "reply_to_msg_id", None)
            reactions_count = 0
            rx_obj = getattr(msg, "reactions", None)
            if rx_obj and getattr(rx_obj, "results", None):
                reactions_count = sum(int(getattr(r, "count", 0) or 0) for r in rx_obj.results)

            fwd_from = ""
            if getattr(msg, "forward", None):
                fwd_from = str(getattr(msg.forward, "from_name", "") or "forwarded")

            collected.append(
                ChatMessage(
                    msg_id=int(msg.id),
                    chat_id=int(chat_id),
                    timestamp=ts,
                    sender=sender_name,
                    text=text,
                    sender_id=str(sender_id) if sender_id else None,
                    sender_role=sender_role,
                    reply_to_msg_id=int(reply_to) if reply_to else None,
                    reactions_count=reactions_count,
                    is_pinned=bool(getattr(msg, "pinned", False)),
                    forward_from=fwd_from,
                    media_type=media_type,
                    file_name=file_name,
                    urls=_extract_urls(text),
                )
            )

        collected.sort(key=lambda m: (m.timestamp, m.msg_id))
        return chat_name, collected
