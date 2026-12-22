"""
Controlled Self-Evolution PR Engine.
Enforces `evolution/policy.json`:
1. Runs Tech Radar (era awareness: dependencies, models, user feedback, repo hygiene)
2. Runs Bounded Optimizer against `evals/` natural-selection benchmark
3. Enforces Unit Tests + Eval Regression Gate + Policy Protected-Path Guard
4. Optionally applies verified tuning improvement, creates an `evolve/...` sandbox branch,
   opens a GitHub PR with before/after score table (NEVER pushes directly to main!),
   and optionally sends a Telegram approval alert to the repo owner.
"""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from chatanalyser.config import TUNING_PATH, load_settings
from evals.runner import BASELINE_PATH, check_against_baseline
from .prompt_optimizer import optimize_tuning
from .tech_radar import POLICY_PATH, ROOT_DIR, run_tech_radar


def _run_unit_tests() -> bool:
    import os
    env = dict(os.environ, CHATANALYSER_IN_EVOLVE_GATE="1")
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
        cwd=str(ROOT_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode == 0


def _notify_telegram(bot_token: str, chat_id: str, text: str) -> bool:
    if not bot_token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status == 200
    except Exception:
        return False


def format_evolution_pr_body(radar: Dict[str, Any], opt: Dict[str, Any], tests_ok: bool) -> str:
    lines = [
        "## 🧬 Automated Controlled Evolution Report",
        "",
        f"- **Generated At**: `{radar['generated_at']}`",
        f"- **Unit Tests**: {'✅ PASSED' if tests_ok else '❌ FAILED'}",
        f"- **Eval Composite Score**: `{opt['baseline_score']:.2f}` → **`{opt['best_score']:.2f}`** (`{opt['delta']:+.2f}`)",
        f"- **Candidates Evaluated**: `{opt['tested_candidates']}`",
        "",
        "### 📊 Benchmark Comparison",
        "| Metric | Before | After |",
        "| --- | ---: | ---: |",
    ]
    b_avg = opt["baseline_eval"]["averages"]
    a_avg = opt["best_eval"]["averages"]
    for k in b_avg:
        lines.append(f"| `{k}` | {b_avg[k]*100:.2f}% | {a_avg[k]*100:.2f}% |")

    recs = radar.get("recommendations") or []
    lines += ["", "### 📡 Tech Radar Recommendations"]
    if recs:
        for r in recs:
            lines.append(f"- {r}")
    else:
        lines.append("- All tracked packages and signals are healthy.")

    lines += [
        "",
        "> 🛡️ *Safety Policy*: Never pushes directly to `main`. All unit tests + eval regression gates must pass before human review and merge.",
    ]
    return "\n".join(lines)


def run_evolution_cycle(
    *,
    apply_changes: bool = False,
    propose_pr: bool = False,
    offline_radar: bool = False,
    max_candidates: int = 24,
) -> Dict[str, Any]:
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    settings = load_settings()

    radar = run_tech_radar(check_pypi=not offline_radar)
    opt = optimize_tuning(
        max_candidates=max_candidates,
        min_improvement=float(policy.get("min_composite_improvement", 0.15)),
    )
    tests_ok = _run_unit_tests() if policy.get("require_tests_pass", True) else True
    gate = check_against_baseline(opt["best_eval"])
    pr_markdown = format_evolution_pr_body(radar, opt, tests_ok)

    result: Dict[str, Any] = {
        "status": "no_improvement",
        "tests_passed": tests_ok,
        "eval_gate_passed": gate["passed"],
        "baseline_score": opt["baseline_score"],
        "best_score": opt["best_score"],
        "delta": opt["delta"],
        "accepted": bool(opt["accepted"] and tests_ok and gate["passed"]),
        "radar_recommendations": radar.get("recommendations", []),
        "pr_url": "",
    }

    if not tests_ok or not gate["passed"]:
        result["status"] = "gate_failed"
        return result

    if not opt["accepted"]:
        result["status"] = "no_improvement"
        return result

    if apply_changes or propose_pr:
        # Policy check: only mutate allowed_auto_tunable_files
        allowed = set(policy.get("allowed_auto_tunable_files", []))
        assert "chatanalyser/tuning.json" in allowed, "Policy forbids mutating tuning.json"

        branch = ""
        if propose_pr:
            ts_tag = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
            branch = f"evolve/{ts_tag}"
            subprocess.run(["git", "checkout", "-b", branch], cwd=str(ROOT_DIR), check=True)

        TUNING_PATH.write_text(json.dumps(opt["best_tuning"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        BASELINE_PATH.write_text(json.dumps(opt["best_eval"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # Re-verify unit tests after writing!
        if not _run_unit_tests():
            subprocess.run(["git", "checkout", "--", "chatanalyser/tuning.json", "evals/baseline.json"], cwd=str(ROOT_DIR))
            result["status"] = "post_apply_test_failed"
            return result

        result["status"] = "applied"
        if propose_pr and branch:
            subprocess.run(["git", "add", "chatanalyser/tuning.json", "evals/baseline.json"], cwd=str(ROOT_DIR), check=True)
            subprocess.run(
                ["git", "commit", "-m", f"evolve: improve eval score {opt['baseline_score']:.2f} -> {opt['best_score']:.2f}"],
                cwd=str(ROOT_DIR),
                check=True,
            )
            subprocess.run(["git", "push", "-u", "origin", branch], cwd=str(ROOT_DIR), check=True)
            pr_proc = subprocess.run(
                [
                    "gh", "pr", "create",
                    "--title", f"🧬 Evolution: Eval {opt['baseline_score']:.2f} -> {opt['best_score']:.2f} ({opt['delta']:+.2f})",
                    "--body", pr_markdown,
                ],
                cwd=str(ROOT_DIR),
                capture_output=True,
                text=True,
                check=True,
            )
            pr_url = pr_proc.stdout.strip()
            result["pr_url"] = pr_url
            result["status"] = "pr_created"
            _notify_telegram(
                settings.evolve_tg_bot_token,
                settings.evolve_tg_chat_id,
                f"🧬 <b>ChatAnalyser 自动进化 PR 已创建</b>\n"
                f"• Eval 评分：{opt['baseline_score']:.2f} → <b>{opt['best_score']:.2f}</b> ({opt['delta']:+.2f})\n"
                f"• 单元测试：✅ 全部通过\n"
                f"• 审核合并：{pr_url}",
            )

    return result
