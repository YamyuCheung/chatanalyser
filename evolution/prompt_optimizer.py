"""
Bounded Evolutionary Optimizer for `chatanalyser/tuning.json`.
Mutates salience & retrieval parameters safely and ONLY accepts candidates that:
1. Strictly improve composite Eval score by >= min_composite_improvement
2. Cause ZERO regression on ANY single sub-metric (key_retention, rag_recall_at_3, etc.)
"""
from __future__ import annotations

import random
from copy import deepcopy
from typing import Any, Dict, List, Optional, Tuple

from chatanalyser.config import load_tuning
from evals.runner import run_benchmark

MUTABLE_FLOAT_BOUNDS: Dict[Tuple[str, str], Tuple[float, float]] = {
    ("salience_weights", "admin_message"): (1.0, 5.0),
    ("salience_weights", "pinned_message"): (2.5, 8.0),
    ("salience_weights", "reaction_log_scale"): (0.5, 3.0),
    ("salience_weights", "decision_cue"): (1.5, 6.0),
    ("salience_weights", "deadline_cue"): (1.0, 5.0),
    ("salience_weights", "action_cue"): (1.0, 5.0),
    ("salience_weights", "noise_ratio_penalty"): (0.5, 5.0),
    ("retrieval", "fts_weight"): (0.5, 2.5),
    ("retrieval", "salience_boost_weight"): (0.05, 0.5),
}


def _has_any_regression(base_avg: Dict[str, float], cand_avg: Dict[str, float], tol: float = 1e-6) -> bool:
    for k, bv in base_avg.items():
        if float(cand_avg.get(k, 0.0)) + tol < float(bv):
            return True
    return False


def optimize_tuning(
    *,
    base_tuning: Optional[Dict[str, Any]] = None,
    max_candidates: int = 24,
    min_improvement: float = 0.15,
    seed: int = 42,
) -> Dict[str, Any]:
    """Run deterministic bounded search over tuning.json against evals/ benchmark."""
    rng = random.Random(seed)
    current_tuning = deepcopy(base_tuning) if base_tuning is not None else load_tuning()
    base_eval = run_benchmark(current_tuning)

    best_tuning = deepcopy(current_tuning)
    best_eval = base_eval
    tested = 0
    improvements: List[Dict[str, Any]] = []

    keys = list(MUTABLE_FLOAT_BOUNDS.keys())
    for i in range(max(1, int(max_candidates))):
        cand = deepcopy(best_tuning)
        # Mutate 1 or 2 parameters per candidate within safe bounds
        pick_n = 1 if i % 2 == 0 else 2
        chosen = rng.sample(keys, k=min(pick_n, len(keys)))
        mut_desc = []
        for section, param in chosen:
            lo, hi = MUTABLE_FLOAT_BOUNDS[(section, param)]
            old_v = float(cand.get(section, {}).get(param, (lo + hi) / 2))
            delta = rng.uniform(-0.35, 0.35) * (hi - lo) * 0.5
            new_v = round(max(lo, min(hi, old_v + delta)), 3)
            cand.setdefault(section, {})[param] = new_v
            mut_desc.append(f"{section}.{param}: {old_v}->{new_v}")

        cand_eval = run_benchmark(cand)
        tested += 1

        if _has_any_regression(base_eval["averages"], cand_eval["averages"]):
            continue
        if cand_eval["composite_score"] > best_eval["composite_score"] + 1e-4:
            best_eval = cand_eval
            best_tuning = cand
            improvements.append(
                {
                    "step": tested,
                    "mutations": mut_desc,
                    "score": cand_eval["composite_score"],
                }
            )

    delta = round(best_eval["composite_score"] - base_eval["composite_score"], 2)
    accepted = delta >= float(min_improvement) and not _has_any_regression(base_eval["averages"], best_eval["averages"])
    if accepted:
        best_tuning["version"] = int(current_tuning.get("version", 1)) + 1

    return {
        "tested_candidates": tested,
        "baseline_score": base_eval["composite_score"],
        "best_score": best_eval["composite_score"],
        "delta": delta,
        "accepted": accepted,
        "improvements": improvements,
        "baseline_eval": base_eval,
        "best_eval": best_eval,
        "best_tuning": best_tuning if accepted else current_tuning,
    }
