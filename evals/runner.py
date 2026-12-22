"""
Objective Eval Benchmark Runner (The 'Natural Selection' Gate for ChatAnalyser).

Measures 7 concrete quality dimensions across multilingual noisy group chats:
1. key_retention:         0% key messages mistakenly dropped by noise filter
2. noise_compression:     fraction of chatter/ack noise folded or filtered
3. thread_cohesion:       reply-tree accuracy (same-topic pairs together, interleaved pairs separated)
4. salience_top3_recall:  fraction of key messages ranked into top-3 high-salience threads
5. rag_recall_at_3:       Hybrid FTS5+Salience Q&A retrieval recall@3
6. citation_faithfulness: fraction of cited msg_ids verified against ground-truth chat
7. scene_accuracy:        auto scene detection accuracy (work / study / ops / community)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from chatanalyser.analyzer import ChatAnalyzer, detect_scene
from chatanalyser.config import Settings, load_tuning
from chatanalyser.parsers import parse_telegram_json
from chatanalyser.preprocessor import ChatPreprocessor
from chatanalyser.store import ChatStore

EVALS_DIR = Path(__file__).resolve().parent
DATASETS_DIR = EVALS_DIR / "datasets"
BASELINE_PATH = EVALS_DIR / "baseline.json"


def evaluate_dataset(dataset_path: Path, tuning: Dict[str, Any]) -> Dict[str, Any]:
    raw = json.loads(dataset_path.read_text(encoding="utf-8"))
    gt = raw["ground_truth"]
    lang = raw.get("language", "en")

    chat_id, chat_name, msgs = parse_telegram_json(raw["chat"])
    t0 = time.perf_counter()

    # Run full in-memory pipeline
    settings = Settings(db_path=":memory:", llm_provider="extractive", embed_provider="none")
    store = ChatStore(db_path=":memory:", tuning=tuning)
    analyzer = ChatAnalyzer(settings=settings, store=store, tuning=tuning)

    threads, stats = analyzer.ingest(chat_id, chat_name, msgs, build_embeddings=False)
    report = analyzer.summarize(chat_id, chat_name, msgs, language=lang, scene="auto", force_extractive=True, build_embeddings=False)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    kept_ids = {m.msg_id for t in threads for m in t.messages}
    msg_to_tid = {m.msg_id: t.thread_id for t in threads for m in t.messages}

    # 1. Key message retention (must preserve ground-truth decisions/facts!)
    key_ids = list(gt.get("key_msg_ids") or [])
    key_retention = (sum(1 for k in key_ids if k in kept_ids) / len(key_ids)) if key_ids else 1.0

    # 2. Noise compression (fraction of known noise messages filtered/folded)
    noise_ids = list(gt.get("noise_msg_ids") or [])
    noise_comp = (sum(1 for n in noise_ids if n not in kept_ids) / len(noise_ids)) if noise_ids else 1.0

    # 3. Thread cohesion (same_thread_pairs together + diff_thread_pairs separated)
    same_pairs = gt.get("same_thread_pairs") or []
    diff_pairs = gt.get("diff_thread_pairs") or []
    pair_ok = 0
    pair_total = len(same_pairs) + len(diff_pairs)
    for a, b in same_pairs:
        if a in msg_to_tid and b in msg_to_tid and msg_to_tid[a] == msg_to_tid[b]:
            pair_ok += 1
    for a, b in diff_pairs:
        if a not in msg_to_tid or b not in msg_to_tid or msg_to_tid[a] != msg_to_tid[b]:
            pair_ok += 1
    thread_cohesion = (pair_ok / pair_total) if pair_total else 1.0

    # 4. Salience Top-3 Recall (do top-3 ranked threads capture all key messages?)
    ranked_threads = sorted(threads, key=lambda t: t.salience_score, reverse=True)
    top3_ids = {m.msg_id for t in ranked_threads[:3] for m in t.messages}
    salience_top3_recall = (sum(1 for k in key_ids if k in top3_ids) / len(key_ids)) if key_ids else 1.0

    # 5. Hybrid RAG Recall@3 on Q&A cases
    qa_cases = gt.get("qa_cases") or []
    qa_hits = 0
    for qc in qa_cases:
        chunks = store.search_threads(chat_id, qc["query"], top_k=3)
        retrieved_msg_ids = {mid for ch in chunks for mid in ch.msg_ids}
        expected = set(qc.get("expected_msg_ids") or [])
        if expected and expected.issubset(retrieved_msg_ids):
            qa_hits += 1
    rag_recall_at_3 = (qa_hits / len(qa_cases)) if qa_cases else 1.0

    # 6. Citation faithfulness & key coverage in report
    total_cites = len(report.citations) + len(report.invalid_citations)
    citation_faithfulness = (len(report.citations) / total_cites) if total_cites > 0 else 0.0
    cited_set = {c.msg_id for c in report.citations}
    report_key_coverage = (sum(1 for k in key_ids if k in cited_set) / len(key_ids)) if key_ids else 1.0

    # 7. Entity recall (names, dates, times, versions, room numbers, URLs preserved in final report!)
    exp_entities = list(gt.get("expected_entities") or [])
    md_lower = report.markdown.lower()
    entity_recall = (
        sum(1 for ent in exp_entities if ent.lower() in md_lower) / len(exp_entities)
        if exp_entities
        else 1.0
    )

    # 8. Scene auto-detection
    scene_detected = detect_scene(threads, requested="auto")
    scene_ok = 1.0 if scene_detected == gt.get("expected_scene") else 0.0

    return {
        "dataset_id": raw["dataset_id"],
        "language": lang,
        "raw_messages": stats.raw_messages,
        "kept_messages": stats.kept_messages,
        "threads": stats.threads_count,
        "scene_detected": scene_detected,
        "metrics": {
            "key_retention": round(key_retention, 4),
            "noise_compression": round(noise_comp, 4),
            "thread_cohesion": round(thread_cohesion, 4),
            "salience_top3_recall": round(salience_top3_recall, 4),
            "rag_recall_at_3": round(rag_recall_at_3, 4),
            "citation_faithfulness": round(citation_faithfulness, 4),
            "report_key_coverage": round(report_key_coverage, 4),
            "entity_recall": round(entity_recall, 4),
            "scene_accuracy": round(scene_ok, 4),
        },
        "latency_ms": elapsed_ms,
    }


def run_benchmark(tuning: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    t_cfg = tuning if tuning is not None else load_tuning()
    ds_files = sorted(DATASETS_DIR.glob("*.json"))
    results = [evaluate_dataset(p, t_cfg) for p in ds_files]

    metric_keys = [
        "key_retention",
        "noise_compression",
        "thread_cohesion",
        "salience_top3_recall",
        "rag_recall_at_3",
        "citation_faithfulness",
        "report_key_coverage",
        "entity_recall",
        "scene_accuracy",
    ]
    avg: Dict[str, float] = {}
    for k in metric_keys:
        avg[k] = round(sum(r["metrics"][k] for r in results) / max(1, len(results)), 4)

    # Composite score (0..100) weighted toward zero-miss key extraction, entity preservation & faithful grounding
    weights = {
        "key_retention": 16.0,
        "salience_top3_recall": 16.0,
        "rag_recall_at_3": 16.0,
        "report_key_coverage": 12.0,
        "entity_recall": 12.0,
        "citation_faithfulness": 10.0,
        "thread_cohesion": 8.0,
        "noise_compression": 6.0,
        "scene_accuracy": 4.0,
    }
    composite = round(sum(avg[k] * w for k, w in weights.items()), 2)

    return {
        "datasets_count": len(results),
        "composite_score": composite,
        "averages": avg,
        "datasets": results,
    }


def check_against_baseline(current: Dict[str, Any], baseline_path: Path = BASELINE_PATH, tolerance: float = 0.005) -> Dict[str, Any]:
    if not baseline_path.is_file():
        return {"passed": True, "reason": "no_baseline_yet", "regressions": []}
    base = json.loads(baseline_path.read_text(encoding="utf-8"))
    regressions = []
    if current["composite_score"] + 0.1 < float(base.get("composite_score", 0.0)):
        regressions.append(
            f"composite_score dropped: {base.get('composite_score')} -> {current['composite_score']}"
        )
    for k, bval in (base.get("averages") or {}).items():
        cval = float(current["averages"].get(k, 0.0))
        if cval + tolerance < float(bval):
            regressions.append(f"{k} regressed: {bval} -> {cval}")
    return {
        "passed": len(regressions) == 0,
        "baseline_score": base.get("composite_score"),
        "current_score": current["composite_score"],
        "delta": round(current["composite_score"] - float(base.get("composite_score", 0.0)), 2),
        "regressions": regressions,
    }


def run_benchmark_cli(*, check_baseline: bool = False, update_baseline: bool = False, json_out: str = "") -> int:
    res = run_benchmark()
    print(f"=== ChatAnalyser Eval Benchmark ({res['datasets_count']} datasets) ===")
    print(f"Composite Score: {res['composite_score']:.2f} / 100.00")
    for k, v in res["averages"].items():
        print(f"  - {k:22s}: {v * 100:6.2f}%")
    if json_out:
        Path(json_out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    if update_baseline:
        BASELINE_PATH.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Updated baseline: {BASELINE_PATH}")
    if check_baseline:
        chk = check_against_baseline(res)
        if not chk["passed"]:
            print("REGRESSION GATE FAILED:")
            for r in chk["regressions"]:
                print("  !", r)
            return 1
        print(f"REGRESSION GATE PASSED (baseline={chk['baseline_score']}, current={chk['current_score']}, delta={chk['delta']:+.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(run_benchmark_cli(check_baseline="--check-baseline" in sys.argv, update_baseline="--update-baseline" in sys.argv))
