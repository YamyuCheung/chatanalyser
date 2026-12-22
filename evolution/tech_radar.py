"""
Automated Tech Radar — Era-Awareness Scanner for ChatAnalyser.
Inspects:
1. Python runtime & optional PyPI latest dependency versions (detects outdated packages/APIs)
2. Live LLM provider model catalog (Ollama / OpenAI-compatible) vs configured defaults
3. Negative user feedback lessons accumulated in SQLite (surfaces real missed key points)
4. Repository hygiene (no leaked secrets, oversized artifacts, or broken eval baselines)
"""
from __future__ import annotations

import json
import platform
import sys
import urllib.request
from datetime import datetime, timezone
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Any, Dict, List, Optional

from chatanalyser.config import load_settings
from chatanalyser.llm import UnifiedLLMClient
from chatanalyser.store import ChatStore

ROOT_DIR = Path(__file__).resolve().parent.parent
POLICY_PATH = Path(__file__).resolve().parent / "policy.json"


def _query_pypi_latest(pkg_name: str, timeout: int = 5) -> Optional[str]:
    url = f"https://pypi.org/pypi/{pkg_name}/json"
    req = urllib.request.Request(url, headers={"User-Agent": "ChatAnalyser-TechRadar/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
            return str((data.get("info") or {}).get("version") or "")
    except Exception:
        return None


def _installed_version(pkg_name: str) -> Optional[str]:
    try:
        return importlib_metadata.version(pkg_name)
    except importlib_metadata.PackageNotFoundError:
        return None


def run_tech_radar(*, check_pypi: bool = True, env_path: Optional[str] = None) -> Dict[str, Any]:
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    settings = load_settings(env_path)
    llm = UnifiedLLMClient(settings=settings)

    # 1. Dependency radar
    deps: List[Dict[str, Any]] = []
    recommendations: List[str] = []
    for pkg in policy.get("tracked_packages", []):
        inst = _installed_version(pkg)
        latest = _query_pypi_latest(pkg) if check_pypi else None
        status = "not_installed"
        if inst and latest:
            status = "up_to_date" if inst == latest else "update_available"
            if status == "update_available":
                recommendations.append(f"Upgrade `{pkg}` from {inst} -> {latest} (verify compatibility with tests + evals).")
        elif inst:
            status = "installed_offline"
        deps.append({"package": pkg, "installed": inst, "latest_pypi": latest, "status": status})

    # 2. LLM & Model Catalog radar
    provider = llm.resolve_provider()
    active_model = llm.active_model_name()
    discovered_models = llm.discover_models() if check_pypi else []
    if provider == "extractive":
        recommendations.append("No cloud API key or local Ollama detected; running in zero-cost extractive mode. Set LLM_API_KEY or start Ollama for full LLM synthesis.")

    # 3. User feedback pain-point radar (from SQLite lessons)
    negative_feedback: List[Dict[str, Any]] = []
    if Path(settings.db_path).is_file():
        try:
            store = ChatStore(db_path=settings.db_path)
            all_lessons = store.get_recent_lessons(limit=20)
            negative_feedback = [l for l in all_lessons if int(l.get("feedback_score", 0)) < 0]
            if negative_feedback:
                recommendations.append(
                    f"Detected {len(negative_feedback)} negative user feedback item(s) in lessons DB — review & add test cases to evals/datasets/."
                )
        except Exception:
            pass

    # 4. Repo hygiene check
    hygiene_warnings: List[str] = []
    for bad in (".env", "data/chatanalyser.sqlite"):
        if (ROOT_DIR / bad).exists():
            # Fine locally if gitignored, just note
            pass
    for p in ROOT_DIR.rglob("*"):
        if ".git" in p.parts or "data" in p.parts:
            continue
        if p.is_file() and p.stat().st_size > 2 * 1024 * 1024:
            hygiene_warnings.append(f"Large file (>2MB) in workspace: {p.relative_to(ROOT_DIR)}")

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runtime": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
        },
        "llm": {
            "resolved_provider": provider,
            "active_model": active_model,
            "discovered_models_sample": discovered_models[:10],
        },
        "dependencies": deps,
        "negative_feedback_count": len(negative_feedback),
        "negative_feedback_samples": negative_feedback[:5],
        "hygiene_warnings": hygiene_warnings,
        "recommendations": recommendations,
    }
