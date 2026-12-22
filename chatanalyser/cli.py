"""Command-line interface for ChatAnalyser v2 (analyze, ask, eval, evolve, radar, web)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analyzer import ChatAnalyzer
from .config import load_settings
from .parsers import parse_chat_file


def cmd_analyze(args: argparse.Namespace) -> int:
    settings = load_settings(args.env)
    chat_id, chat_name, msgs = parse_chat_file(args.file, redact_pii=args.redact or settings.redact_pii)
    analyzer = ChatAnalyzer(settings=settings)
    report = analyzer.summarize(
        chat_id,
        chat_name,
        msgs,
        language=args.lang,
        scene=args.scene,
        focus=args.focus or "",
        force_extractive=args.offline,
        build_embeddings=not args.no_embed,
    )
    if args.output:
        Path(args.output).write_text(report.markdown, encoding="utf-8")
        print(f"Report written to {args.output} ({len(report.citations)} verified citations, {report.latency_ms}ms)")
    else:
        print(report.markdown)
    if args.json_out:
        payload = {
            "chat_id": report.chat_id,
            "chat_name": report.chat_name,
            "scene": report.scene,
            "model_used": report.model_used,
            "latency_ms": report.latency_ms,
            "valid_citations": len(report.citations),
            "invalid_citations": report.invalid_citations,
            "structured": report.structured,
        }
        Path(args.json_out).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    settings = load_settings(args.env)
    analyzer = ChatAnalyzer(settings=settings)
    if args.file:
        chat_id, chat_name, msgs = parse_chat_file(args.file, redact_pii=args.redact or settings.redact_pii)
        analyzer.ingest(chat_id, chat_name, msgs, build_embeddings=not args.no_embed)
    else:
        chat_id = int(args.chat_id)
        chat_name = f"Chat {chat_id}"
    report = analyzer.ask(
        chat_id,
        chat_name,
        args.question,
        language=args.lang,
        top_k=args.top_k,
        force_extractive=args.offline,
    )
    print(report.markdown)
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    from evals.runner import run_benchmark_cli

    return run_benchmark_cli(check_baseline=args.check_baseline, update_baseline=args.update_baseline, json_out=args.json_out)


def cmd_radar(args: argparse.Namespace) -> int:
    from evolution.tech_radar import run_tech_radar

    report = run_tech_radar(check_pypi=not args.offline, env_path=args.env)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_evolve(args: argparse.Namespace) -> int:
    from evolution.pr_engine import run_evolution_cycle

    res = run_evolution_cycle(
        apply_changes=args.apply,
        propose_pr=args.propose_pr,
        offline_radar=args.offline,
        max_candidates=args.max_candidates,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("status") in ("ok", "no_improvement", "pr_created", "applied") else 1


def cmd_web(args: argparse.Namespace) -> int:
    from .web import launch_web

    launch_web(host=args.host, port=args.port, env_path=args.env)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="chatanalyser", description="ChatAnalyser v2 — Evidence-First Telegram Chat Intelligence")
    p.add_argument("--env", default=None, help="Optional path to .env file")
    sub = p.add_subparsers(dest="command", required=True)

    p_an = sub.add_parser("analyze", help="Analyze a Telegram result.json or chat log into an evidence-backed report")
    p_an.add_argument("file", help="Path to Telegram result.json or plain chat .txt")
    p_an.add_argument("--lang", default="en", choices=["en", "zh", "ru"])
    p_an.add_argument("--scene", default="auto", choices=["auto", "work", "study", "ops", "community"])
    p_an.add_argument("--focus", default="", help="Optional topic focus")
    p_an.add_argument("--offline", action="store_true", help="Force deterministic extractive mode (zero LLM calls)")
    p_an.add_argument("--no-embed", action="store_true", help="Skip dense embedding generation (use FTS5 lexical + salience)")
    p_an.add_argument("--redact", action="store_true", help="Redact phone numbers and emails")
    p_an.add_argument("-o", "--output", default="", help="Write Markdown report to file")
    p_an.add_argument("--json-out", default="", help="Write structured JSON metrics/output to file")
    p_an.set_defaults(func=cmd_analyze)

    p_ask = sub.add_parser("ask", help="Ask a grounded Q&A question over a chat using Hybrid RAG")
    p_ask.add_argument("question", help="Question to answer")
    p_ask.add_argument("--file", default="", help="Chat export file to index and query")
    p_ask.add_argument("--chat-id", default="1", help="Already-indexed chat_id in SQLite")
    p_ask.add_argument("--lang", default="en", choices=["en", "zh", "ru"])
    p_ask.add_argument("--top-k", type=int, default=6)
    p_ask.add_argument("--offline", action="store_true")
    p_ask.add_argument("--no-embed", action="store_true")
    p_ask.add_argument("--redact", action="store_true")
    p_ask.set_defaults(func=cmd_ask)

    p_ev = sub.add_parser("eval", help="Run the multi-lingual evals benchmark suite")
    p_ev.add_argument("--check-baseline", action="store_true", help="Fail with exit code 1 if any metric regresses below baseline.json")
    p_ev.add_argument("--update-baseline", action="store_true", help="Write current scores to evals/baseline.json")
    p_ev.add_argument("--json-out", default="")
    p_ev.set_defaults(func=cmd_eval)

    p_rad = sub.add_parser("radar", help="Run the Automated Tech Radar (dependency, model, and repo health scan)")
    p_rad.add_argument("--offline", action="store_true", help="Skip PyPI network queries")
    p_rad.add_argument("--json-out", default="")
    p_rad.set_defaults(func=cmd_radar)

    p_evo = sub.add_parser("evolve", help="Run a controlled self-evolution cycle (Tech Radar + Salience Optimizer + Eval Gate + PR)")
    p_evo.add_argument("--apply", action="store_true", help="Persist improved tuning.json if eval gate passes")
    p_evo.add_argument("--propose-pr", action="store_true", help="Create sandbox branch and open GitHub PR via gh CLI")
    p_evo.add_argument("--offline", action="store_true", help="Skip network calls in Tech Radar")
    p_evo.add_argument("--max-candidates", type=int, default=24)
    p_evo.set_defaults(func=cmd_evolve)

    p_web = sub.add_parser("web", help="Launch Gradio Web UI")
    p_web.add_argument("--host", default=None)
    p_web.add_argument("--port", type=int, default=None)
    p_web.set_defaults(func=cmd_web)

    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
