# 🐣 Beginner Step-by-Step Guide (ChatAnalyser v2)

**🇺🇸 English** | [🇨🇳 中文小白保姆级教程](小白保姆级部署教程.md)

> Want to summarize a 2,000-message Telegram group and ask questions about it **without risking your Telegram account** and **without complex setup**? Follow these 3 steps!

---

## Step 1: Export a Chat from Telegram Desktop (Safest, Zero-Risk!)

1. Open **Telegram Desktop** on macOS, Windows, or Linux.
2. Open the group chat you want to analyze.
3. Click the **`⋮` (three dots)** in the top-right corner -> **`Export chat history`**.
4. Uncheck media (Photos/Videos/Files) so the export finishes in 2 seconds.
5. Under **Format**, select **`Machine-readable JSON`** -> click **`Export`**.
6. You will get a clean file named **`result.json`**.

---

## Step 2: Run ChatAnalyser (Pick Your Favorite Method)

### Easiest (No Install Needed — Just Python 3.10+)
```bash
git clone https://github.com/YamyuCheung/chatanalyser.git
cd chatanalyser

# Run instant offline extractive summary (zero API key needed!):
python3 -m chatanalyser.cli analyze /path/to/result.json --lang en --offline -o summary.md
```

### Best Experience (Web UI with Docker Compose)
```bash
git clone https://github.com/YamyuCheung/chatanalyser.git
cd chatanalyser
cp env.example .env
```
Open `.env` and choose ONE AI backend:
- **100% Free Local Privacy (Ollama)**: Install [Ollama](https://ollama.com), run `ollama pull qwen2.5:7b-instruct && ollama pull nomic-embed-text`, leave `LLM_API_KEY` blank!
- **Cloud API (OpenAI / DeepSeek / OpenRouter / Gemini / Claude)**: Set `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` in `.env`.

Then start the Web UI:
```bash
docker compose up -d --build
```
Open **http://localhost:7861**, upload your `result.json`, pick your perspective (`Auto` / `Work` / `Study` / `Ops` / `Community`), and click **🚀 Analyze Key Points**!

---

## Step 3: Ask Follow-Up Questions & Improve Over Time

- Use the **Grounded Hybrid-RAG Q&A** box at the bottom to ask specific questions (e.g., *"What room is the exam in?"* or *"Who owns PR #412?"*) — every answer cites exact verified `[#msg_id]` messages.
- Click **👍 Helpful** or **👎 Missed Key Point** with a short note — ChatAnalyser saves your preference in SQLite and automatically adapts future summaries for that group!
