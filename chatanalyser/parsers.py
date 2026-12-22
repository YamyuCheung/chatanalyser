"""Multi-source chat ingestion: Telegram Desktop result.json, plain logs, and Telethon messages."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .models import ChatMessage

URL_RE = re.compile(r"https?://[^\s<>\"'\)\]]+", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s\-]?)?\(?\d{3}\)?[\s\-]?\d{3,4}[\s\-]?\d{4}(?!\d)")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def _extract_urls(text: str) -> List[str]:
    seen: List[str] = []
    for u in URL_RE.findall(text or ""):
        u_clean = u.rstrip(".,;:!?)")
        if u_clean not in seen:
            seen.append(u_clean)
    return seen


def redact_pii_text(text: str) -> str:
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = PHONE_RE.sub("[PHONE]", text)
    return text


def _flatten_tg_text(raw_text: Any) -> Tuple[str, List[str]]:
    """Telegram Desktop JSON `text` can be a string or a list of mixed str/dict entities."""
    urls: List[str] = []
    if isinstance(raw_text, str):
        return raw_text, _extract_urls(raw_text)
    if isinstance(raw_text, list):
        parts: List[str] = []
        for item in raw_text:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                txt = str(item.get("text") or "")
                parts.append(txt)
                if item.get("type") in ("link", "text_link"):
                    href = item.get("href") or txt
                    if href and href.startswith(("http://", "https://")) and href not in urls:
                        urls.append(href)
        full = "".join(parts)
        for u in _extract_urls(full):
            if u not in urls:
                urls.append(u)
        return full, urls
    return "", []


def _parse_iso_dt(raw: Any, fallback_unix: Any = None) -> datetime:
    if isinstance(raw, datetime):
        return raw.replace(tzinfo=None)
    if isinstance(raw, str) and raw.strip():
        s = raw.strip().replace("Z", "")
        for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(s[:19], fmt)
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(s).replace(tzinfo=None)
        except ValueError:
            pass
    if fallback_unix:
        try:
            return datetime.fromtimestamp(int(fallback_unix))
        except Exception:
            pass
    return datetime(2026, 1, 1, 0, 0, 0)


def parse_telegram_json(
    data: Dict[str, Any],
    *,
    redact_pii: bool = False,
    admin_names: Optional[Iterable[str]] = None,
) -> Tuple[int, str, List[ChatMessage]]:
    """
    Parse official Telegram Desktop Export (`result.json`) or ChatAnalyser benchmark JSON.
    Preserves msg_id, timestamp, reply_to_msg_id, reactions, pinned flags, roles, and URLs.
    """
    chat_id = int(data.get("id") or 0)
    chat_name = str(data.get("name") or data.get("title") or f"Chat {chat_id or 'Unknown'}")
    admin_set = {a.strip().lower() for a in (admin_names or []) if a and a.strip()}
    for a in data.get("admins") or []:
        if isinstance(a, str) and a.strip():
            admin_set.add(a.strip().lower())

    # Some exports include pinned message IDs at chat level or service messages with action="pin_message"
    pinned_ids = {int(x) for x in (data.get("pinned_message_ids") or []) if str(x).isdigit()}
    raw_msgs = data.get("messages") or []
    for rm in raw_msgs:
        if isinstance(rm, dict) and rm.get("type") == "service" and rm.get("action") == "pin_message":
            mid = rm.get("message_id")
            if mid is not None and str(mid).isdigit():
                pinned_ids.add(int(mid))

    out: List[ChatMessage] = []
    for idx, rm in enumerate(raw_msgs, start=1):
        if not isinstance(rm, dict):
            continue
        mtype = rm.get("type", "message")
        if mtype != "message":
            continue

        text, urls = _flatten_tg_text(rm.get("text", ""))
        media_type = ""
        if rm.get("photo"):
            media_type = "photo"
        elif rm.get("media_type"):
            media_type = str(rm.get("media_type"))
        elif rm.get("file"):
            media_type = "document"
        elif rm.get("poll"):
            media_type = "poll"
            poll_q = (rm["poll"] or {}).get("question")
            if isinstance(poll_q, dict):
                poll_q = poll_q.get("text", "")
            if poll_q:
                text = f"[Poll] {poll_q}" + (f" {text}" if text else "")

        file_name = str(rm.get("file_name") or "").strip()
        if not file_name and isinstance(rm.get("file"), str) and not rm["file"].startswith("("):
            file_name = Path(rm["file"]).name

        text = text.strip()
        if not text and not media_type:
            continue
        if not text and media_type:
            text = f"[{media_type}: {file_name}]" if file_name else f"[{media_type}]"

        if redact_pii:
            text = redact_pii_text(text)

        msg_id = int(rm.get("id") or idx)
        sender = str(rm.get("from") or rm.get("sender") or rm.get("actor") or "Unknown").strip()
        sender_id = str(rm.get("from_id") or rm.get("sender_id") or "")
        role = str(rm.get("sender_role") or "").strip().lower()
        if role not in ("owner", "admin", "bot", "member"):
            if sender.lower() in admin_set or sender_id.lower() in admin_set:
                role = "admin"
            elif sender.lower().endswith("bot"):
                role = "bot"
            else:
                role = "member"

        reply_raw = rm.get("reply_to_message_id") or rm.get("reply_to_msg_id")
        reply_to = int(reply_raw) if (reply_raw is not None and str(reply_raw).isdigit()) else None

        reactions_count = 0
        if isinstance(rm.get("reactions_count"), int):
            reactions_count = rm["reactions_count"]
        elif isinstance(rm.get("reactions"), list):
            for rx in rm["reactions"]:
                if isinstance(rx, dict):
                    reactions_count += int(rx.get("count") or 0)

        is_pinned = bool(rm.get("is_pinned") or (msg_id in pinned_ids))
        ts = _parse_iso_dt(rm.get("date"), rm.get("date_unixtime"))

        out.append(
            ChatMessage(
                msg_id=msg_id,
                chat_id=chat_id,
                timestamp=ts,
                sender=sender,
                text=text,
                sender_id=sender_id or None,
                sender_role=role,
                reply_to_msg_id=reply_to,
                reactions_count=reactions_count,
                is_pinned=is_pinned,
                forward_from=str(rm.get("forwarded_from") or rm.get("forward_from") or ""),
                media_type=media_type,
                file_name=file_name,
                urls=urls,
            )
        )

    out.sort(key=lambda m: (m.timestamp, m.msg_id))
    return chat_id, chat_name, out


PLAIN_LINE_RE = re.compile(
    r"^(?:\[(?:#?(\d+)\s*\|\s*)?(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}(?::\d{2})?)\]\s*)?([^:：]{1,40})[:：]\s*(.+)$"
)


def parse_plain_text(
    raw_text: str,
    *,
    chat_id: int = 1,
    chat_name: str = "Imported Chat",
    redact_pii: bool = False,
) -> Tuple[int, str, List[ChatMessage]]:
    """Parse plain text chat logs like `[2026-03-01 10:00] Alice: hello` or `Alice: hello`."""
    msgs: List[ChatMessage] = []
    base_ts = datetime(2026, 1, 1, 9, 0, 0)
    seq = 1
    for line in (raw_text or "").splitlines():
        s = line.strip()
        if not s:
            continue
        m = PLAIN_LINE_RE.match(s)
        if m:
            mid_raw, dt_raw, sender, body = m.groups()
            msg_id = int(mid_raw) if mid_raw else seq
            ts = _parse_iso_dt(dt_raw) if dt_raw else base_ts
            body_clean = redact_pii_text(body.strip()) if redact_pii else body.strip()
            msgs.append(
                ChatMessage(
                    msg_id=msg_id,
                    chat_id=chat_id,
                    timestamp=ts,
                    sender=sender.strip(),
                    text=body_clean,
                    urls=_extract_urls(body_clean),
                )
            )
            seq += 1
        elif msgs:
            # Multi-line continuation of previous message
            extra = redact_pii_text(s) if redact_pii else s
            msgs[-1].text += "\n" + extra
            for u in _extract_urls(extra):
                if u not in msgs[-1].urls:
                    msgs[-1].urls.append(u)
    return chat_id, chat_name, msgs


def parse_chat_file(
    path: str | Path,
    *,
    redact_pii: bool = False,
) -> Tuple[int, str, List[ChatMessage]]:
    p = Path(path)
    raw = p.read_text(encoding="utf-8", errors="replace")
    if p.suffix.lower() == ".json":
        data = json.loads(raw)
        if isinstance(data, dict) and "messages" in data:
            return parse_telegram_json(data, redact_pii=redact_pii)
        if isinstance(data, list):
            return parse_telegram_json({"id": 1, "name": p.stem, "messages": data}, redact_pii=redact_pii)
    return parse_plain_text(raw, chat_id=1, chat_name=p.stem, redact_pii=redact_pii)
