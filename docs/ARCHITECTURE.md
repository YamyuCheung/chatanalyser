# Architecture & Controlled Self-Evolution Design

## 1. Why Naive Chat Summarizers Miss Key Points

Typical Telegram chat summarizers fail in five predictable ways:
1. **Structural blindness**: Dropping `msg_id`, timestamps, `reply_to_msg_id`, admin roles, pins, and reactions destroys the very signals humans use to spot importance.
2. **Noise dilution**: 60–80% of active group chats are `+1`, `ok`, `haha`, greetings, and stickers — triggering *Lost-in-the-Middle* degradation.
3. **Blind tail truncation / fixed-char slicing**: Slicing `messages[-20000:]` throws away early decisions, while fixed 6,000-char chunks split active debates in half.
4. **Isolated single-message embeddings**: Short replies like `"Agreed, moved to Thursday 22:00"` cannot be retrieved when embedded without their reply chain.
5. **Unchecked hallucinations**: Without programmatic `[#msg_id]` verification, LLMs produce plausible-sounding filler or fabricated references.

## 2. ChatAnalyser v2 Signal Pipeline

```mermaid
flowchart LR
    IN["Telegram result.json /<br/>Live Telethon / Plain Text"] --> PARSE["Rich Parser<br/>id · ts · reply_to · role · pin · reactions · URLs"]
    PARSE --> FOLD["Noise Filter & Agreement Folding<br/>'+1 / ok / 收到' -> (+N agrees)"]
    FOLD --> THREAD["Thread Reconstructor<br/>Union-Find Reply-Tree + Time Gap"]
    THREAD --> RANK["Multi-Signal Salience Ranker<br/>(tunable via tuning.json)"]
    RANK --> STORE[("SQLite3 + CJK-Aware FTS5<br/>+ Optional Dense Vectors")]
    RANK --> PACK["Salience-Budgeted<br/>Chronological Packing"]
    PACK --> SUM["Evidence-First JSON Synthesis<br/>(OpenAI / Ollama / Claude / Gemini / Extractive)"]
    STORE --> RAG["Hybrid RRF Retrieval<br/>(FTS5 BM25 + Cosine + Salience)"]
    SUM & RAG --> VERIFY["Programmatic Citation Verifier<br/>100% Grounded [#msg_id]"]
    VERIFY --> OUT["Markdown Report + Q&A<br/>+ 👍/👎 Adaptive Lessons"]
```

## 3. Two-Layer Controlled Self-Evolution

True era-adaptive evolution requires **objective natural selection** (`evals/`) and **hard safety guardrails** (`evolution/policy.json`) — never unsupervised edits straight to `main`.

### Layer 1: Runtime Soft-Evolution (Zero Code Mutation)
- **Dynamic Model Discovery**: Queries Ollama `/api/tags` or OpenAI-compatible `/models` instead of hardcoding stale model IDs.
- **Adaptive Reflection & User Feedback**: 👍/👎 feedback notes are persisted per `chat_id` in SQLite `lessons` and injected into future analysis prompts.

### Layer 2: Repository-Level Controlled Evolution (`evolution/`)
1. **Era-Awareness Tech Radar (`evolution/tech_radar.py`)**: Scans Python/PyPI dependency updates, live model catalogs, negative user feedback trends, and repo hygiene.
2. **Natural Selection Benchmark (`evals/runner.py`)**: Evaluates 8 concrete metrics across multilingual noisy group chats (`key_retention`, `noise_compression`, `thread_cohesion`, `salience_top3_recall`, `rag_recall_at_3`, `citation_faithfulness`, `report_key_coverage`, `scene_accuracy`).
3. **Bounded Tuning Optimizer (`evolution/prompt_optimizer.py`)**: Explores `chatanalyser/tuning.json` parameter mutations and rejects any candidate with even a 0.01% regression on any sub-metric.
4. **Eval-Gated PR Engine (`evolution/pr_engine.py`)**: Enforces `evolution/policy.json` (immutable protected paths, mandatory `unittest` + `evals --check-baseline`), creates an `evolve/YYYYMMDD-HHMM` branch, opens a GitHub PR with a before/after benchmark table, and optionally alerts the maintainer on Telegram for 1-click human review.
