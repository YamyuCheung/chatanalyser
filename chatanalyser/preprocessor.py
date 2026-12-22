"""
Signal-Enhancing Chat Preprocessor:
1. Noise Detection & Agreement Folding (+N agrees instead of wasting tokens on '+1'/'收到'/'ok')
2. Reply-Tree + Temporal-Gap Thread Reconstruction (untangles interleaved group discussions!)
3. Entity & Decision Signal Extraction (URLs, dates/times, amounts, decision/deadline/action cues)
4. Tunable Multi-Signal Salience Ranking (puts high-value decisions/announcements at the top!)
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from copy import deepcopy
from typing import Any, Dict, List, Optional, Set, Tuple

from .config import load_tuning
from .models import ChatMessage, ConversationThread, PreprocessStats

# Pure agreement / ack phrases that carry endorsement weight when folded onto the preceding/replied message
AGREEMENT_PATTERNS = re.compile(
    r"^(?:"
    r"\+1|\+\d+|1|ok+|okay|k+|kk|roger|ack|yup|yep|yes|agreed?|sounds good|lgtm|got it|copy that|done|thx|thanks|ty"
    r"|收到|好的+|好哒|好嘞|好呀|可以|行|没问题|同意|赞同|附议|支持|明白|了解|知道了|ok的|好的谢谢|谢谢|感谢|辛苦了"
    r"|ок|окей|да|согласен|согласна|принято|понял|поняла|поддерживаю|спасибо|плюсую|\+"
    r"|[\U0001F44D\U0001F44C\U0001F64F\U00002705\U0001F525\U0001F389\U0001F4AF\U0001F44F\U00002764\uFE0F\s!！。.~～]+)$",
    re.IGNORECASE,
)

# Pure chatter / filler noise that adds zero informational value
NOISE_PATTERNS = re.compile(
    r"^(?:"
    r"ha(?:ha)+|he(?:he)+|lol+|lmao+|rofl+|xd+|omg|wtf|brb|gn|gm|hi+|hey+|hello+|yo+|hmm+|umm+|wow+|oof"
    r"|哈+|呵+|嘻+|嘿+|草+|笑死|6+|牛逼|nb|早+|早安|晚安|冒泡|路过|打卡|签到|吃瓜|蹲|顶|dd|在吗|有人吗|\?+|？+|。+|\.+"
    r"|а?ха(?:ха)+[хaа]*|ахах+а?|хах+а?|лол|кек|привет|ку|доброе утро|спокойной ночи|ок\?|хм+|ого"
    r"|[\U0001F600-\U0001F64F\U0001F900-\U0001F9FF\U0001F300-\U0001F5FF\s!！?？。.~～]+)$",
    re.IGNORECASE,
)

# High-value multilingual decision / deadline / action / question cues
DECISION_CUES = re.compile(
    r"(?:决定|最终|定下来|拍板|确认(?:为|采用|使用|改)|结论|统一|正式|方案[一二三123A-Za-z]?确定|通知|公告|重要"
    r"|decided|decision|confirmed|final(?:ly)?|approved|settled|locked in|agreed to|official|announcement|important|breaking"
    r"|решили|решение|подтверждено|итог|итого|утвердили|официально|важно|объявление)",
    re.IGNORECASE,
)

DEADLINE_CUES = re.compile(
    r"(?:截止|之前|改到|推迟|提前|周[一二三四五六日天]|星期[一二三四五六日天]|明[天早晚]|后天|下周|月底|\d{1,2}月\d{1,2}[日号]|\d{1,2}:\d{2}"
    r"|deadline|due\s+(?:by|on)|before\s+\w+|moved\s+to|rescheduled|postponed|tomorrow|next\s+week|by\s+(?:mon|tue|wed|thu|fri|sat|sun|eod)"
    r"|дедлайн|до\s+\d|перенес(?:ли|ено)|завтра|на\s+следующей\s+неделе|срок)",
    re.IGNORECASE,
)

ACTION_CUES = re.compile(
    r"(?:待办|负责|我来|麻烦|请(?:各位|大家|务必)|记得|需要|修复|上线|部署|提交|安排|跟进|检查|升级|迁移|回滚"
    r"|action\s*item|todo|to-do|assigned\s+to|will\s+handle|please\s+(?:submit|check|update|deploy|fix|bring|note)|remember\s+to|owner:"
    r"|задача|ответственный|нужно|просьба|не\s+забудьте|исправить|задеплоить|сдать|проверить)",
    re.IGNORECASE,
)

QUESTION_CUES = re.compile(r"[?？]|(?:怎么|如何|什么时候|哪里|为什么|有没有|是否|请问|how\s+to|when\s+is|where\s+is|anyone\s+know|кто\s+знает|когда|где)", re.IGNORECASE)

DATE_TIME_ENTITY_RE = re.compile(
    r"(?:\b20\d{2}[-/]\d{1,2}[-/]\d{1,2}\b|\b\d{1,2}[:：]\d{2}(?:\s?(?:AM|PM|UTC|HKT|MSK|EST|PST))?\b"
    r"|\d{1,2}月\d{1,2}[日号]|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b"
    r"|\b\d{1,2}\s+(?:января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\b)",
    re.IGNORECASE,
)

MONEY_VERSION_RE = re.compile(
    r"(?:[$¥€£₽]\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s?(?:元|块|USD|CNY|EUR|RUB|GB|MB|TB|ms|%|人|台)|v\d+\.\d+(?:\.\d+)?|#[A-Z0-9_-]{2,}|\bRoom\s+[A-Z0-9-]+\b|\bауд\.?\s*\d+\b)",
    re.IGNORECASE,
)


def is_agreement_message(msg: ChatMessage, max_chars: int = 16) -> bool:
    if msg.is_pinned or msg.urls or msg.media_type:
        return False
    txt = msg.text.strip()
    if len(txt) > max_chars:
        return False
    return bool(AGREEMENT_PATTERNS.fullmatch(txt))


def is_pure_noise_message(msg: ChatMessage, max_chars: int = 16) -> bool:
    if msg.is_pinned or msg.urls or msg.media_type or msg.reactions_count >= 3:
        return False
    txt = msg.text.strip()
    if not txt:
        return True
    if len(txt) > max_chars:
        return False
    return bool(NOISE_PATTERNS.fullmatch(txt))


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if ra < rb:
                self.parent[rb] = ra
            else:
                self.parent[ra] = rb


class ChatPreprocessor:
    """
    Turns raw noisy Telegram message streams into clean, de-interleaved,
    salience-ranked ConversationThreads ready for high-precision LLM analysis and RAG.
    """

    def __init__(self, tuning: Optional[Dict[str, Any]] = None):
        self.tuning = deepcopy(tuning) if tuning is not None else load_tuning()

    def process(self, messages: List[ChatMessage]) -> Tuple[List[ConversationThread], PreprocessStats]:
        if not messages:
            empty_stats = PreprocessStats(0, 0, 0, 0, 0, 0, 0)
            return [], empty_stats

        prep_cfg = self.tuning.get("preprocessing", {})
        noise_max_chars = int(prep_cfg.get("noise_max_chars", 16))
        fold_agreements = bool(prep_cfg.get("fold_agreements", True))
        drop_pure_noise = bool(prep_cfg.get("drop_pure_noise", True))
        gap_minutes = max(5, int(prep_cfg.get("thread_gap_minutes", 35)))
        max_thread_msgs = max(5, int(prep_cfg.get("max_thread_messages", 40)))

        # Work on shallow copies so input objects are never mutated unexpectedly
        ordered = sorted((deepcopy(m) for m in messages), key=lambda m: (m.timestamp, m.msg_id))
        raw_chars = sum(len(m.text) for m in ordered)

        # Track which messages are referenced by later replies (NEVER drop a message that someone replied to!)
        replied_targets: Set[int] = {m.reply_to_msg_id for m in ordered if m.reply_to_msg_id is not None}

        # Step 1: Agreement folding & pure noise filtering
        kept: List[ChatMessage] = []
        id_to_kept: Dict[int, ChatMessage] = {}
        noise_dropped = 0
        agreements_folded = 0

        for m in ordered:
            is_referenced = m.msg_id in replied_targets
            if fold_agreements and not is_referenced and is_agreement_message(m, max_chars=noise_max_chars):
                target: Optional[ChatMessage] = None
                if m.reply_to_msg_id and m.reply_to_msg_id in id_to_kept:
                    target = id_to_kept[m.reply_to_msg_id]
                elif kept:
                    # Attach to the closest preceding substantive message within 15 minutes
                    prev = kept[-1]
                    if (m.timestamp - prev.timestamp).total_seconds() <= 900:
                        target = prev
                if target is not None:
                    target.agreements_folded += 1
                    agreements_folded += 1
                    continue

            if drop_pure_noise and not is_referenced and is_pure_noise_message(m, max_chars=noise_max_chars):
                noise_dropped += 1
                continue

            kept.append(m)
            id_to_kept[m.msg_id] = m

        # If every single message was short noise, keep original so downstream still has content
        if not kept:
            kept = ordered
            noise_dropped = 0
            agreements_folded = 0

        # Step 2: Thread Reconstruction via Reply-Tree + Temporal Proximity
        threads = self._build_threads(kept, gap_minutes=gap_minutes, max_thread_msgs=max_thread_msgs)

        # Step 3: Score every thread with multi-signal salience ranker
        for t in threads:
            self._score_thread(t)

        kept_chars = sum(len(m.text) for m in kept)
        stats = PreprocessStats(
            raw_messages=len(ordered),
            kept_messages=len(kept),
            noise_dropped=noise_dropped,
            agreements_folded=agreements_folded,
            threads_count=len(threads),
            raw_chars=raw_chars,
            kept_chars=kept_chars,
        )
        return threads, stats

    def _build_threads(
        self,
        msgs: List[ChatMessage],
        *,
        gap_minutes: int,
        max_thread_msgs: int,
    ) -> List[ConversationThread]:
        n = len(msgs)
        uf = _UnionFind(n)
        id_to_idx = {m.msg_id: i for i, m in enumerate(msgs)}

        # Pass A: Strong structural links via explicit reply_to_msg_id (even across hours!)
        has_reply_link: Set[int] = set()
        for i, m in enumerate(msgs):
            if m.reply_to_msg_id is not None and m.reply_to_msg_id in id_to_idx:
                p_idx = id_to_idx[m.reply_to_msg_id]
                uf.union(p_idx, i)
                has_reply_link.add(i)
                has_reply_link.add(p_idx)

        # Pass B: Temporal grouping ONLY for messages not explicitly anchored to a different reply thread
        # This keeps interleaved reply threads clean while grouping consecutive non-reply dialogue!
        gap_sec = gap_minutes * 60
        for i in range(1, n):
            cur = msgs[i]
            # If current message explicitly replies to an earlier message, OR is the root of its own reply thread,
            # never glue it onto an unrelated preceding thread!
            if cur.reply_to_msg_id is not None and cur.reply_to_msg_id in id_to_idx:
                continue
            if i in has_reply_link:
                continue
            # Pinned standalone announcements start their own clean thread unless replied to
            if cur.is_pinned:
                continue
            prev = msgs[i - 1]
            dt_sec = (cur.timestamp - prev.timestamp).total_seconds()
            if dt_sec <= gap_sec and not prev.is_pinned:
                prev_root = uf.find(i - 1)
                if (i - 1) not in has_reply_link or cur.sender == prev.sender:
                    uf.union(prev_root, i)

        # Group indices by union-find root, preserving chronological order
        groups: Dict[int, List[ChatMessage]] = defaultdict(list)
        for i, m in enumerate(msgs):
            groups[uf.find(i)].append(m)

        # Split overly long threads cleanly on internal time gaps or max_thread_msgs
        raw_clusters = sorted(groups.values(), key=lambda g: (g[0].timestamp, g[0].msg_id))
        threads: List[ConversationThread] = []
        tid = 1
        for cluster in raw_clusters:
            for start in range(0, len(cluster), max_thread_msgs):
                sub = cluster[start : start + max_thread_msgs]
                threads.append(
                    ConversationThread(
                        thread_id=tid,
                        chat_id=sub[0].chat_id,
                        messages=sub,
                        folded_agreements=sum(m.agreements_folded for m in sub),
                    )
                )
                tid += 1
        return threads

    def _score_thread(self, thread: ConversationThread) -> None:
        w = self.tuning.get("salience_weights", {})
        msgs = thread.messages

        admin_hits = sum(1 for m in msgs if m.sender_role in ("owner", "admin"))
        pinned_hits = sum(1 for m in msgs if m.is_pinned)
        total_reactions = sum(max(0, m.reactions_count) for m in msgs)
        reply_links = sum(1 for m in msgs if m.reply_to_msg_id is not None)
        unique_users = len(thread.participants)
        agreements = sum(m.agreements_folded for m in msgs)

        combined_text = "\n".join(m.text for m in msgs)
        decision_hits = len(DECISION_CUES.findall(combined_text))
        deadline_hits = len(DEADLINE_CUES.findall(combined_text))
        action_hits = len(ACTION_CUES.findall(combined_text))
        question_hits = len(QUESTION_CUES.findall(combined_text))

        urls: List[str] = []
        for m in msgs:
            for u in m.urls:
                if u not in urls:
                    urls.append(u)
        dates = list(dict.fromkeys(DATE_TIME_ENTITY_RE.findall(combined_text)))
        numbers = list(dict.fromkeys(MONEY_VERSION_RE.findall(combined_text)))

        # Mild noise ratio inside thread (short uninformative messages)
        short_msgs = sum(1 for m in msgs if len(m.text.strip()) <= 12 and not m.urls and not m.is_pinned)
        noise_ratio = short_msgs / max(1, len(msgs))
        avg_len = sum(len(m.text) for m in msgs) / max(1, len(msgs))
        length_bonus = min(float(w.get("length_bonus_cap", 1.5)), avg_len / 120.0)

        score = 0.0
        score += min(3, admin_hits) * float(w.get("admin_message", 2.4))
        score += min(2, pinned_hits) * float(w.get("pinned_message", 4.5))
        score += math.log1p(total_reactions) * float(w.get("reaction_log_scale", 1.35))
        score += math.log1p(reply_links) * float(w.get("reply_chain_depth", 0.9))
        score += math.log1p(max(0, unique_users - 1)) * float(w.get("unique_participants", 0.75))
        score += min(4, decision_hits) * float(w.get("decision_cue", 3.2))
        score += min(4, deadline_hits) * float(w.get("deadline_cue", 2.8))
        score += min(4, action_hits) * float(w.get("action_cue", 2.5))
        score += min(2, question_hits) * float(w.get("question_cue", 1.1))
        score += min(3, len(urls)) * float(w.get("entity_url", 1.6))
        score += min(4, len(dates)) * float(w.get("entity_date_time", 1.5))
        score += min(3, len(numbers)) * float(w.get("entity_number_money", 1.1))
        score += math.log1p(agreements) * float(w.get("agreement_boost", 0.85))
        score += length_bonus
        score -= noise_ratio * float(w.get("noise_ratio_penalty", 2.4))

        thread.salience_score = round(max(0.0, score), 3)
        thread.signals = {
            "admin_hits": admin_hits,
            "pinned_hits": pinned_hits,
            "reactions": total_reactions,
            "reply_links": reply_links,
            "unique_users": unique_users,
            "agreements": agreements,
            "decision_hits": decision_hits,
            "deadline_hits": deadline_hits,
            "action_hits": action_hits,
            "question_hits": question_hits,
        }
        thread.entities = {
            "urls": urls[:10],
            "dates": dates[:10],
            "numbers": numbers[:10],
        }
