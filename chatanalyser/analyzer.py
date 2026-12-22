"""
Evidence-First Chat Analyzer:
- Scene-adaptive structured extraction (auto / work / study / ops / community)
- Salience-budgeted chronological thread packing (never blindly truncates early decisions!)
- Strict programmatic Citation Verifier (anti-hallucination `[#msg_id]` grounding)
- Hybrid-RAG Q&A (FTS5 CJK + optional dense vectors + salience prior)
- Deterministic zero-LLM extractive mode (runs offline in milliseconds)
- Adaptive reflection & user feedback lessons stored in SQLite
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from .config import Settings, load_settings, load_tuning
from .llm import LLMError, UnifiedLLMClient
from .models import (
    AnalysisReport,
    ChatMessage,
    Citation,
    ConversationThread,
    PreprocessStats,
    RetrievedChunk,
)
from .preprocessor import (
    ACTION_CUES,
    DEADLINE_CUES,
    DECISION_CUES,
    QUESTION_CUES,
    ChatPreprocessor,
)
from .store import ChatStore

CITE_ID_RE = re.compile(r"#(\d+)")

SCENE_KEYWORDS = {
    "study": re.compile(r"(?:\b(?:exam|midterm|final|homework|assignment|professor|lecture|syllabus|gradescope)\b|\broom\s+[a-z0-9]|考试|作业|老师|教室|答辩|论文|экзамен|зачёт|преподаватель|ауд\.?|семинар)", re.IGNORECASE),
    "ops": re.compile(r"(?:\b(?:outage|incident|502|503|latency|rollback|nginx|xray|k8s|alert|cpu|oom)\b|故障|报警|宕机|回滚|监控|инцидент|упал|откат|деплой|сервер)", re.IGNORECASE),
    "work": re.compile(r"(?:\b(?:sprint|pr|release|roadmap|milestone|design doc|api|frontend|backend|ticket|bug)\b|需求|排期|上线|评审|接口|发版|спринт|релиз|задача|бэкенд|фронтенд)", re.IGNORECASE),
    "community": re.compile(r"(?:\b(?:community|group rules|channel update)\b|群主|免费订阅|订阅源|重要公告|交流群|群规|合租|活动通知|сообщество)", re.IGNORECASE),
}

SCENE_DIRECTIVES = {
    "work": {
        "en": "Prioritize product/engineering decisions, owners, deadlines, blockers, releases, and shared PR/doc URLs.",
        "zh": "优先抓取：产品/研发拍板结论、负责人、明确截止时间、阻塞风险、发版安排与文档/PR 链接，忽略日常寒暄。",
        "ru": "Приоритет: принятые решения, ответственные, дедлайны, блокеры, релизы и ссылки на PR/документы.",
    },
    "study": {
        "en": "Prioritize exam dates/times, room changes, assignment deadlines, grading rules, professor announcements, and study links.",
        "zh": "优先抓取：考试时间与地点变动、作业截止时间、评分规则、老师/助教通知与课件资料链接。",
        "ru": "Приоритет: даты экзаменов, смена аудиторий, дедлайны заданий, правила оценивания и объявления преподавателей.",
    },
    "ops": {
        "en": "Prioritize incident timelines, root causes, affected services/nodes, mitigation/rollback actions, owners, and dashboard links.",
        "zh": "优先抓取：故障时间线、根因定位、受影响服务/节点、止损/回滚操作、负责人与监控链接。",
        "ru": "Приоритет: хронология инцидента, первопричина, затронутые сервисы, меры/откат, ответственные и ссылки.",
    },
    "community": {
        "en": "Prioritize admin announcements, rule/price changes, shared tools/links, consensus conclusions, and unresolved member questions.",
        "zh": "优先抓取：管理员/群主通知、规则或价格变动、高赞共享资源与链接、讨论共识与尚未解答的问题。",
        "ru": "Приоритет: объявления админов, изменения правил/цен, полезные ссылки, общие выводы и открытые вопросы.",
    },
}

LABELS = {
    "en": {
        "title": "Chat Intelligence Report",
        "meta": "Scene: `{scene}` | Model: `{model}` | Messages: {raw} raw → {kept} signal ({comp}% noise folded/filtered) across {threads} threads",
        "tldr": "## TL;DR",
        "decisions": "## Key Decisions & Announcements",
        "actions": "## Action Items",
        "topics": "## Core Topics",
        "facts": "## Key Links, Dates & Facts",
        "questions": "## Open Questions",
        "evidence": "## Verified Evidence",
        "qa_title": "## Answer",
        "none": "- None identified.",
        "owner": "Owner",
        "deadline": "Deadline",
    },
    "zh": {
        "title": "群聊重点分析报告",
        "meta": "场景：`{scene}` ｜ 模型：`{model}` ｜ 消息：{raw} 条原始 → {kept} 条有效信号（降噪折叠 {comp}%），重组为 {threads} 个话题簇",
        "tldr": "## 📋 核心速览（TL;DR）",
        "decisions": "## ✅ 关键结论与重要通知",
        "actions": "## 📝 待办事项（含负责人/截止时间）",
        "topics": "## 🎯 核心讨论话题",
        "facts": "## 🔗 关键链接、时间与数据",
        "questions": "## ❓ 待确认 / 未决问题",
        "evidence": "## 📎 原文证据索引（已核验）",
        "qa_title": "## 💬 问答结论",
        "none": "- 暂无明确项。",
        "owner": "负责人",
        "deadline": "截止",
    },
    "ru": {
        "title": "Аналитический отчёт по чату",
        "meta": "Сценарий: `{scene}` | Модель: `{model}` | Сообщения: {raw} → {kept} значимых (сжатие шума {comp}%), тредов: {threads}",
        "tldr": "## 📋 Краткое резюме (TL;DR)",
        "decisions": "## ✅ Ключевые решения и объявления",
        "actions": "## 📝 Задачи и ответственные",
        "topics": "## 🎯 Основные темы",
        "facts": "## 🔗 Важные ссылки, даты и факты",
        "questions": "## ❓ Открытые вопросы",
        "evidence": "## 📎 Подтверждённые цитаты",
        "qa_title": "## 💬 Ответ",
        "none": "- Не выявлено.",
        "owner": "Ответственный",
        "deadline": "Срок",
    },
}


def detect_scene(threads: List[ConversationThread], requested: str = "auto") -> str:
    req = (requested or "auto").strip().lower()
    if req in SCENE_DIRECTIVES:
        return req
    corpus = "\n".join(m.text for t in threads[:25] for m in t.messages)
    scores = {scene: len(pat.findall(corpus)) for scene, pat in SCENE_KEYWORDS.items()}
    best_scene, best_cnt = max(scores.items(), key=lambda x: x[1])
    return best_scene if best_cnt >= 2 else "community"


def _strip_json_fences(raw: str) -> str:
    s = (raw or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        return s[start : end + 1]
    return s


def verify_citations(
    msg_ids: List[int],
    msg_lookup: Dict[int, Dict[str, Any]],
) -> Tuple[List[Citation], List[int]]:
    """Verify every cited msg_id exists in the indexed source chat (anti-hallucination guard)."""
    valid: List[Citation] = []
    invalid: List[int] = []
    seen: Set[int] = set()
    for raw_id in msg_ids:
        try:
            mid = int(raw_id)
        except Exception:
            continue
        if mid in seen:
            continue
        seen.add(mid)
        rec = msg_lookup.get(mid)
        if rec:
            excerpt = " ".join(str(rec["text"]).split())[:140]
            valid.append(
                Citation(
                    msg_id=mid,
                    sender=str(rec["sender"]),
                    timestamp=str(rec["ts"])[:16].replace("T", " "),
                    excerpt=excerpt,
                    verified=True,
                )
            )
        else:
            invalid.append(mid)
    return valid, invalid


def _format_cite_tags(ids: List[int], valid_set: Set[int]) -> str:
    kept = [f"`#{int(i)}`" for i in ids if str(i).isdigit() and int(i) in valid_set]
    return (" " + " ".join(kept[:4])) if kept else ""


class ChatAnalyzer:
    """High-precision, evidence-grounded Telegram chat analyzer."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        store: Optional[ChatStore] = None,
        llm: Optional[UnifiedLLMClient] = None,
        tuning: Optional[Dict[str, Any]] = None,
    ):
        self.settings = settings or load_settings()
        self.tuning = tuning if tuning is not None else load_tuning()
        self.preprocessor = ChatPreprocessor(tuning=self.tuning)
        self.store = store or ChatStore(db_path=self.settings.db_path, tuning=self.tuning)
        self.llm = llm or UnifiedLLMClient(settings=self.settings)

    def ingest(
        self,
        chat_id: int,
        chat_name: str,
        messages: List[ChatMessage],
        *,
        build_embeddings: bool = True,
    ) -> Tuple[List[ConversationThread], PreprocessStats]:
        """Preprocess (noise-fold, thread-reconstruct, salience-rank) and index into SQLite FTS5 + optional vectors."""
        threads, stats = self.preprocessor.process(messages)
        embed_fn = self.llm.embed if (build_embeddings and self.settings.embed_provider not in ("none", "off")) else None
        self.store.index_chat(chat_id, chat_name, messages, threads, embed_fn=embed_fn)
        return threads, stats

    def _pack_threads_for_prompt(self, threads: List[ConversationThread]) -> Tuple[str, List[ConversationThread]]:
        """
        Salience-budgeted chronological packing:
        Selects the highest-salience threads first until character budget is reached,
        then presents them in chronological order so causality is preserved.
        """
        scfg = self.tuning.get("summarizer", {})
        max_chars = int(scfg.get("max_prompt_chars", 28000))
        max_threads = int(scfg.get("max_threads_in_prompt", 25))

        ranked = sorted(threads, key=lambda t: (t.salience_score, len(t.messages)), reverse=True)
        chosen: List[ConversationThread] = []
        used_chars = 0

        for t in ranked:
            if len(chosen) >= max_threads:
                break
            rendered = t.render_text(max_chars=4500)
            if used_chars + len(rendered) > max_chars and chosen:
                continue
            chosen.append(t)
            used_chars += len(rendered) + 2

        # Restore chronological order for coherent timeline synthesis
        chosen.sort(key=lambda t: (t.start_time, t.thread_id))
        packed = "\n\n".join(t.render_text(max_chars=4500) for t in chosen)
        return packed, chosen

    def summarize(
        self,
        chat_id: int,
        chat_name: str,
        messages: List[ChatMessage],
        *,
        language: str = "en",
        scene: str = "auto",
        focus: str = "",
        force_extractive: bool = False,
        build_embeddings: bool = False,
    ) -> AnalysisReport:
        t0 = time.perf_counter()
        lang = language if language in LABELS else "en"
        threads, stats = self.ingest(chat_id, chat_name, messages, build_embeddings=build_embeddings)
        msg_lookup = self.store.get_message_lookup(chat_id)
        resolved_scene = detect_scene(threads, requested=scene)

        if not threads:
            empty_md = f"# {LABELS[lang]['title']}: {chat_name}\n\n{LABELS[lang]['none']}"
            return AnalysisReport(
                chat_id=chat_id,
                chat_name=chat_name,
                scene=resolved_scene,
                language=lang,
                mode="summarize",
                markdown=empty_md,
                stats=stats,
                model_used="extractive-local",
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )

        structured: Dict[str, Any] = {}
        model_used = "extractive-local"

        if not force_extractive and self.llm.is_llm_available:
            packed, _ = self._pack_threads_for_prompt(threads)
            lessons = self.store.get_recent_lessons(chat_id=chat_id, limit=3)
            lessons_block = ""
            if lessons:
                lessons_block = "\nPast lessons for this chat:\n" + "\n".join(
                    f"- {l['insight']}" + (f" (Improve: {l['improvement']})" if l.get("improvement") else "")
                    for l in lessons
                )
            directive = SCENE_DIRECTIVES.get(resolved_scene, SCENE_DIRECTIVES["community"]).get(lang, "")
            focus_line = f"\nUser special focus: {focus}" if focus.strip() else ""

            lang_name = {"en": "English", "zh": "Simplified Chinese", "ru": "Russian"}[lang]
            system_prompt = (
                f"You are an expert Telegram chat intelligence analyst. Reply strictly in {lang_name} as valid JSON.\n"
                "Anti-hallucination rules:\n"
                "1. Preserve concrete entities: names, dates, times, numbers, room numbers, versions, URLs.\n"
                "2. Ignore small talk. Do NOT write vague filler like 'everyone discussed several topics'.\n"
                "3. Every item MUST include `msg_ids` (list of integer message IDs copied verbatim from `[#ID | ...]`).\n"
                "4. Never invent facts or message IDs not present in the transcript."
            )
            user_prompt = (
                f"Chat: {chat_name} | Scene: {resolved_scene}\n"
                f"Scene guidance: {directive}{focus_line}{lessons_block}\n\n"
                "Return JSON with exact keys:\n"
                '{\n'
                '  "tldr": ["2-4 crisp bullet takeaways"],\n'
                '  "decisions": [{"summary": "...", "owner": "...", "msg_ids": [101]}],\n'
                '  "action_items": [{"task": "...", "owner": "...", "deadline": "...", "msg_ids": [102]}],\n'
                '  "topics": [{"title": "...", "summary": "...", "msg_ids": [101, 102]}],\n'
                '  "key_facts": [{"fact": "...", "msg_ids": [103]}],\n'
                '  "open_questions": [{"question": "...", "msg_ids": [104]}]\n'
                '}\n\n'
                f"Reconstructed High-Salience Threads:\n{packed}"
            )
            try:
                raw_out = self.llm.generate(user_prompt, system_prompt=system_prompt, json_mode=True, temperature=0.15)
                parsed = json.loads(_strip_json_fences(raw_out))
                if isinstance(parsed, dict):
                    structured = parsed
                    model_used = self.llm.active_model_name()
            except (LLMError, json.JSONDecodeError, Exception):
                structured = {}

        if not structured:
            structured = self._extractive_summarize(threads, focus=focus)
            model_used = "extractive-local"

        # Collect and verify EVERY cited msg_id against ground-truth message table
        all_cited_ids: List[int] = []
        for sec_key in ("decisions", "action_items", "topics", "key_facts", "open_questions"):
            for item in structured.get(sec_key) or []:
                if isinstance(item, dict):
                    for mid in item.get("msg_ids") or []:
                        if str(mid).isdigit():
                            all_cited_ids.append(int(mid))

        citations, invalid_ids = verify_citations(all_cited_ids, msg_lookup)
        valid_set = {c.msg_id for c in citations}

        md = self._render_markdown_report(
            chat_name=chat_name,
            scene=resolved_scene,
            lang=lang,
            model_used=model_used,
            stats=stats,
            structured=structured,
            citations=citations,
            valid_set=valid_set,
        )

        return AnalysisReport(
            chat_id=chat_id,
            chat_name=chat_name,
            scene=resolved_scene,
            language=lang,
            mode="summarize",
            markdown=md,
            structured=structured,
            citations=citations,
            invalid_citations=invalid_ids,
            stats=stats,
            model_used=model_used,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )

    def _extractive_summarize(self, threads: List[ConversationThread], focus: str = "") -> Dict[str, Any]:
        """
        Deterministic zero-LLM extractive engine using salience ranking + structural cue matching.
        Guarantees 100% real citations and fast offline execution.
        """
        ranked = sorted(threads, key=lambda t: t.salience_score, reverse=True)
        focus_l = (focus or "").strip().lower()
        if focus_l:
            ranked.sort(
                key=lambda t: (
                    1 if any(focus_l in m.text.lower() for m in t.messages) else 0,
                    t.salience_score,
                ),
                reverse=True,
            )

        tldr: List[str] = []
        decisions: List[Dict[str, Any]] = []
        action_items: List[Dict[str, Any]] = []
        topics: List[Dict[str, Any]] = []
        key_facts: List[Dict[str, Any]] = []
        open_questions: List[Dict[str, Any]] = []

        for t in ranked[:8]:
            # Pick highest-signal anchor message in thread
            best_msg = max(
                t.messages,
                key=lambda m: (
                    (3 if m.is_pinned else 0)
                    + (2 if m.sender_role in ("owner", "admin") else 0)
                    + (2 if DECISION_CUES.search(m.text) else 0)
                    + (1 if DEADLINE_CUES.search(m.text) or ACTION_CUES.search(m.text) else 0)
                    + min(3, m.reactions_count)
                    + min(2, m.agreements_folded)
                    + min(1.5, len(m.text) / 100.0)
                ),
            )
            snippet = " ".join(best_msg.text.split())[:150]
            if len(tldr) < 4:
                tldr.append(f"[{best_msg.sender}] {snippet} (#{best_msg.msg_id})")

            topics.append(
                {
                    "title": f"Thread #{t.thread_id} ({t.start_time.strftime('%m-%d %H:%M')}, salience {t.salience_score:.1f})",
                    "summary": f"{best_msg.sender}: {snippet}",
                    "msg_ids": [best_msg.msg_id] + [m.msg_id for m in t.messages[:2] if m.msg_id != best_msg.msg_id],
                }
            )

            for m in t.messages:
                clean = " ".join(m.text.split())
                if m.is_pinned or DECISION_CUES.search(clean):
                    decisions.append({"summary": clean[:180], "owner": m.sender, "msg_ids": [m.msg_id]})
                if ACTION_CUES.search(clean) or DEADLINE_CUES.search(clean):
                    dl = ", ".join(t.entities.get("dates", [])[:2])
                    action_items.append({"task": clean[:180], "owner": m.sender, "deadline": dl, "msg_ids": [m.msg_id]})
                if m.urls:
                    for u in m.urls[:2]:
                        key_facts.append({"fact": f"{u} ({clean[:90]})", "msg_ids": [m.msg_id]})
                if QUESTION_CUES.search(clean) and not DECISION_CUES.search(clean) and len(open_questions) < 5:
                    # Only treat as open if not followed by an admin reply in the same thread
                    idx_m = t.messages.index(m)
                    answered = any(x.reply_to_msg_id == m.msg_id for x in t.messages[idx_m + 1 :])
                    if not answered:
                        open_questions.append({"question": clean[:160], "msg_ids": [m.msg_id]})

        return {
            "tldr": tldr[:4],
            "decisions": decisions[:8],
            "action_items": action_items[:8],
            "topics": topics[:6],
            "key_facts": key_facts[:8],
            "open_questions": open_questions[:5],
        }

    def _render_markdown_report(
        self,
        *,
        chat_name: str,
        scene: str,
        lang: str,
        model_used: str,
        stats: PreprocessStats,
        structured: Dict[str, Any],
        citations: List[Citation],
        valid_set: Set[int],
    ) -> str:
        L = LABELS[lang]
        lines = [
            f"# {L['title']}: {chat_name}",
            "",
            f"> {L['meta'].format(scene=scene, model=model_used, raw=stats.raw_messages, kept=stats.kept_messages, comp=round(stats.compression_ratio * 100, 1), threads=stats.threads_count)}",
            "",
            L["tldr"],
        ]
        tldr = structured.get("tldr") or []
        if tldr:
            for item in tldr:
                lines.append(f"- {item}")
        else:
            lines.append(L["none"])

        lines += ["", L["decisions"]]
        decs = structured.get("decisions") or []
        if decs:
            for d in decs:
                if isinstance(d, dict):
                    owner_s = f" ({L['owner']}: {d['owner']})" if d.get("owner") else ""
                    cites = _format_cite_tags(d.get("msg_ids") or [], valid_set)
                    lines.append(f"- {d.get('summary', '')}{owner_s}{cites}")
        else:
            lines.append(L["none"])

        lines += ["", L["actions"]]
        acts = structured.get("action_items") or []
        if acts:
            for a in acts:
                if isinstance(a, dict):
                    meta_bits = []
                    if a.get("owner"):
                        meta_bits.append(f"{L['owner']}: {a['owner']}")
                    if a.get("deadline"):
                        meta_bits.append(f"{L['deadline']}: {a['deadline']}")
                    meta_s = f" — *{' | '.join(meta_bits)}*" if meta_bits else ""
                    cites = _format_cite_tags(a.get("msg_ids") or [], valid_set)
                    lines.append(f"- [ ] {a.get('task', '')}{meta_s}{cites}")
        else:
            lines.append(L["none"])

        lines += ["", L["topics"]]
        tops = structured.get("topics") or []
        if tops:
            for tp in tops:
                if isinstance(tp, dict):
                    cites = _format_cite_tags(tp.get("msg_ids") or [], valid_set)
                    lines.append(f"- **{tp.get('title', 'Topic')}**: {tp.get('summary', '')}{cites}")
        else:
            lines.append(L["none"])

        facts = structured.get("key_facts") or []
        if facts:
            lines += ["", L["facts"]]
            for f in facts:
                if isinstance(f, dict):
                    cites = _format_cite_tags(f.get("msg_ids") or [], valid_set)
                    lines.append(f"- {f.get('fact', '')}{cites}")

        oqs = structured.get("open_questions") or []
        if oqs:
            lines += ["", L["questions"]]
            for q in oqs:
                if isinstance(q, dict):
                    cites = _format_cite_tags(q.get("msg_ids") or [], valid_set)
                    lines.append(f"- {q.get('question', '')}{cites}")

        if citations:
            lines += ["", L["evidence"]]
            for c in citations[:15]:
                lines.append(f"- `#{c.msg_id}` [{c.timestamp}] **{c.sender}**: {c.excerpt}")

        return "\n".join(lines)

    def ask(
        self,
        chat_id: int,
        chat_name: str,
        question: str,
        *,
        language: str = "en",
        top_k: int = 6,
        dt_from: Optional[str] = None,
        dt_to: Optional[str] = None,
        force_extractive: bool = False,
    ) -> AnalysisReport:
        """Hybrid-RAG grounded Q&A with verified `[#msg_id]` citations."""
        t0 = time.perf_counter()
        lang = language if language in LABELS else "en"
        embed_fn = self.llm.embed if self.settings.embed_provider not in ("none", "off") else None
        chunks = self.store.search_threads(
            chat_id,
            question,
            top_k=top_k,
            embed_fn=embed_fn,
            dt_from=dt_from,
            dt_to=dt_to,
        )
        msg_lookup = self.store.get_message_lookup(chat_id)

        if not chunks:
            return AnalysisReport(
                chat_id=chat_id,
                chat_name=chat_name,
                scene="qa",
                language=lang,
                mode="ask",
                markdown="No indexed messages found for this chat.",
                model_used="extractive-local",
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )

        context_text = "\n\n".join(c.text for c in chunks)
        answer_md = ""
        model_used = "extractive-local"

        if not force_extractive and self.llm.is_llm_available:
            lang_name = {"en": "English", "zh": "Simplified Chinese", "ru": "Russian"}[lang]
            sys_p = (
                f"Answer strictly in {lang_name} using ONLY the provided Telegram conversation threads. "
                "Cite supporting message IDs inline as `[#ID]`. If the answer is not in the chat, say so clearly."
            )
            usr_p = f"Question: {question}\n\nRelevant Conversation Threads:\n{context_text}"
            try:
                answer_md = self.llm.generate(usr_p, system_prompt=sys_p, temperature=0.1)
                model_used = self.llm.active_model_name()
            except LLMError:
                answer_md = ""

        if not answer_md:
            # Deterministic grounded answer from top retrieved threads
            top_lines = [f"{LABELS[lang]['qa_title']}", ""]
            for c in chunks[:3]:
                top_lines.append(f"- **Thread #{c.thread_id}** (RRF={c.rrf_score:.4f}, salience={c.salience_score:.1f}):")
                for ln in c.text.splitlines()[1:5]:
                    top_lines.append(f"  > {ln}")
            answer_md = "\n".join(top_lines)

        cited_ids = [int(m) for m in CITE_ID_RE.findall(answer_md)]
        if not cited_ids:
            for c in chunks[:3]:
                cited_ids.extend(c.msg_ids[:2])
        citations, invalid_ids = verify_citations(cited_ids, msg_lookup)

        if citations and LABELS[lang]["evidence"] not in answer_md:
            ev_lines = ["", LABELS[lang]["evidence"]]
            for c in citations[:8]:
                ev_lines.append(f"- `#{c.msg_id}` [{c.timestamp}] **{c.sender}**: {c.excerpt}")
            answer_md = answer_md + "\n" + "\n".join(ev_lines)

        return AnalysisReport(
            chat_id=chat_id,
            chat_name=chat_name,
            scene="qa",
            language=lang,
            mode="ask",
            markdown=answer_md,
            structured={"retrieved_thread_ids": [c.thread_id for c in chunks], "retrieved_msg_ids": [m for c in chunks for m in c.msg_ids]},
            citations=citations,
            invalid_citations=invalid_ids,
            model_used=model_used,
            latency_ms=int((time.perf_counter() - t0) * 1000),
        )

    def record_feedback(
        self,
        chat_id: int,
        scene: str,
        user_request: str,
        insight: str,
        *,
        improvement: str = "",
        helpful: bool = True,
    ) -> int:
        """Persist user 👍/👎 reflection lesson for runtime soft-evolution."""
        return self.store.add_lesson(
            chat_id=chat_id,
            scene=scene,
            user_request=user_request,
            insight=insight,
            improvement=improvement,
            feedback_score=1 if helpful else -1,
        )
