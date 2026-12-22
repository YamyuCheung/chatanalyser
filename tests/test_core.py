"""Comprehensive offline unit & integration test suite for ChatAnalyser v2."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from chatanalyser.analyzer import ChatAnalyzer, detect_scene, verify_citations
from chatanalyser.config import Settings, load_settings, load_tuning
from chatanalyser.llm import UnifiedLLMClient
from chatanalyser.models import ChatMessage
from chatanalyser.parsers import parse_plain_text, parse_telegram_json
from chatanalyser.preprocessor import ChatPreprocessor
from chatanalyser.store import ChatStore, build_cjk_fts_tokens, build_fts_query
from evals.runner import check_against_baseline, run_benchmark
from evolution.prompt_optimizer import optimize_tuning
from evolution.tech_radar import run_tech_radar


class TestParsersAndConfig(unittest.TestCase):
    def test_zero_crash_settings_without_env(self):
        # Regression test: v1/v2 crashed with NameError when TELEGRAM_API_ID was unset
        s = load_settings(env_path="/nonexistent/.env")
        self.assertEqual(s.telegram_api_id, 0)
        self.assertFalse(s.has_telegram_credentials)

    def test_telegram_json_mixed_text_entities_and_pii_redaction(self):
        sample = {
            "id": 77,
            "name": "Dev Chat",
            "admins": ["Lead"],
            "messages": [
                {"id": 1, "type": "service", "action": "pin_message", "message_id": 2},
                {
                    "id": 2,
                    "type": "message",
                    "date": "2026-04-01T10:00:00",
                    "from": "Lead",
                    "reactions": [{"emoji": "👍", "count": 5}],
                    "text": [
                        "Contact alice@example.com or +1 415-555-0199. Spec: ",
                        {"type": "text_link", "text": "Design Doc", "href": "https://docs.example.org/spec"},
                    ],
                },
            ],
        }
        cid, name, msgs = parse_telegram_json(sample, redact_pii=True)
        self.assertEqual(cid, 77)
        self.assertEqual(name, "Dev Chat")
        self.assertEqual(len(msgs), 1)
        m = msgs[0]
        self.assertTrue(m.is_pinned)
        self.assertEqual(m.sender_role, "admin")
        self.assertEqual(m.reactions_count, 5)
        self.assertIn("[EMAIL]", m.text)
        self.assertIn("[PHONE]", m.text)
        self.assertIn("https://docs.example.org/spec", m.urls)

    def test_plain_text_parser(self):
        raw = "[2026-04-01 09:00] Alice: Deadline moved to Friday.\nSecond line detail.\n[2026-04-01 09:01] Bob: +1"
        cid, _, msgs = parse_plain_text(raw, chat_id=5)
        self.assertEqual(cid, 5)
        self.assertEqual(len(msgs), 2)
        self.assertIn("Second line detail.", msgs[0].text)


class TestPreprocessorAndSalience(unittest.TestCase):
    def test_agreement_folding_and_interleaved_thread_separation(self):
        msgs = [
            ChatMessage(1, 1, datetime(2026, 4, 1, 9, 0), "Admin", "Decision: deploy v3.0 on Friday 20:00.", sender_role="admin", is_pinned=True),
            ChatMessage(2, 1, datetime(2026, 4, 1, 9, 1), "Bob", "+1", reply_to_msg_id=1),
            ChatMessage(3, 1, datetime(2026, 4, 1, 9, 2), "Carol", "收到", reply_to_msg_id=1),
            ChatMessage(4, 1, datetime(2026, 4, 1, 10, 0), "Bob", "PR #99 fixes memory leak in worker."),
            ChatMessage(5, 1, datetime(2026, 4, 1, 10, 1), "Dave", "Anyone wants pizza for lunch?"),
            ChatMessage(6, 1, datetime(2026, 4, 1, 10, 2), "Alice", "Reviewed PR #99, approved!", reply_to_msg_id=4),
            ChatMessage(7, 1, datetime(2026, 4, 1, 10, 3), "Eve", "哈哈哈"),
        ]
        threads, stats = ChatPreprocessor().process(msgs)
        self.assertEqual(stats.agreements_folded, 2)
        self.assertEqual(stats.noise_dropped, 1)
        # Msg 1 should carry +2 folded agreements
        m1 = next(m for t in threads for m in t.messages if m.msg_id == 1)
        self.assertEqual(m1.agreements_folded, 2)
        # Msg 4 and 6 must be in the same thread; Msg 5 (lunch) must NOT be merged into PR #99 thread!
        m2t = {m.msg_id: t.thread_id for t in threads for m in t.messages}
        self.assertEqual(m2t[4], m2t[6])
        self.assertNotEqual(m2t[4], m2t[5])
        # Admin pinned decision thread must outrank lunch thread
        t_dec = next(t for t in threads if t.thread_id == m2t[1])
        t_lunch = next(t for t in threads if t.thread_id == m2t[5])
        self.assertGreater(t_dec.salience_score, t_lunch.salience_score)


class TestHybridRAGAndCitations(unittest.TestCase):
    def test_cjk_fts5_and_dense_vector_rrf(self):
        self.assertIn("数据", build_cjk_fts_tokens("数据库迁移"))
        self.assertIn('"数据"', build_fts_query("数据库迁移时间"))

        store = ChatStore(db_path=":memory:")
        msgs = [
            ChatMessage(10, 42, datetime(2026, 4, 1, 9, 0), "Alice", "数据库迁移定在周四晚上 22:00，负责人 Alice"),
            ChatMessage(20, 42, datetime(2026, 4, 1, 12, 0), "Bob", "午饭吃拉面还是寿司？"),
        ]
        threads, _ = ChatPreprocessor().process(msgs)

        # Provide deterministic fake embedder to verify hybrid RRF vector path
        def fake_embed(texts):
            return [[1.0, 0.0] if ("迁移" in t or "database" in t.lower()) else [0.0, 1.0] for t in texts]

        store.index_chat(42, "Test", msgs, threads, embed_fn=fake_embed)
        # Chinese exact query
        hits_zh = store.search_threads(42, "数据库迁移", top_k=2, embed_fn=fake_embed)
        self.assertEqual(hits_zh[0].msg_ids, [10])
        # Cross-lingual semantic vector query (only matches via vector!)
        hits_vec = store.search_threads(42, "database schedule", top_k=2, embed_fn=fake_embed)
        self.assertEqual(hits_vec[0].msg_ids, [10])
        self.assertGreater(hits_vec[0].vector_score, 0.9)

    def test_citation_verifier_blocks_fabricated_ids(self):
        lookup = {101: {"msg_id": 101, "ts": "2026-04-01T10:00:00", "sender": "Alice", "text": "Confirmed release."}}
        valid, invalid = verify_citations([101, 9999, 101], lookup)
        self.assertEqual([c.msg_id for c in valid], [101])
        self.assertEqual(invalid, [9999])

    def test_analyzer_extractive_summarize_ask_and_feedback(self):
        settings = Settings(db_path=":memory:", llm_provider="extractive", embed_provider="none")
        store = ChatStore(db_path=":memory:")
        analyzer = ChatAnalyzer(settings=settings, store=store)
        msgs = [
            ChatMessage(1, 88, datetime(2026, 4, 1, 9, 0), "Lead", "Final decision: API v2 launches May 10. https://api.example.org", sender_role="admin", is_pinned=True),
            ChatMessage(2, 88, datetime(2026, 4, 1, 9, 5), "Dev", "Action item: Bob will run load tests before May 8.", reply_to_msg_id=1),
        ]
        rep = analyzer.summarize(88, "API Team", msgs, language="en", force_extractive=True)
        self.assertEqual(rep.invalid_citations, [])
        self.assertGreaterEqual(len(rep.citations), 1)
        self.assertIn("API v2", rep.markdown)

        qa = analyzer.ask(88, "API Team", "When does API v2 launch?", language="en", force_extractive=True)
        self.assertIn("#1", qa.markdown)

        lid = analyzer.record_feedback(88, "work", "summarize", "Great citation accuracy", helpful=True)
        self.assertGreater(lid, 0)
        lessons = store.get_recent_lessons(chat_id=88)
        self.assertEqual(len(lessons), 1)


class TestEvalsAndEvolution(unittest.TestCase):
    def test_benchmark_passes_baseline_gate(self):
        res = run_benchmark()
        self.assertGreaterEqual(res["datasets_count"], 4)
        self.assertGreaterEqual(res["composite_score"], 95.0)
        self.assertEqual(res["averages"]["key_retention"], 1.0)
        self.assertEqual(res["averages"]["citation_faithfulness"], 1.0)
        gate = check_against_baseline(res)
        self.assertTrue(gate["passed"], f"Baseline regression: {gate}")

    def test_tech_radar_offline_and_optimizer_zero_regression(self):
        radar = run_tech_radar(check_pypi=False)
        self.assertIn("python", radar["runtime"])
        self.assertIn("dependencies", radar)

        opt = optimize_tuning(max_candidates=6, min_improvement=0.15, seed=7)
        self.assertEqual(opt["tested_candidates"], 6)
        self.assertGreaterEqual(opt["best_score"], opt["baseline_score"])


if __name__ == "__main__":
    unittest.main()
