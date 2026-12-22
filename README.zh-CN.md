# 💬 ChatAnalyser v2 — 证据优先的 Telegram 群聊智能分析与自进化 RAG 引擎

> **回复树话题重组 · 水聊折叠降噪 · 重点预打分 · FTS5+向量混合 RAG · 核验 `[#msg_id]` 原文引用 · 受控自动进化**
> 核心引擎纯 Python 3 标准库零依赖 · 支持零封号风险 `result.json` 离线导入 & Telegram 扫码实时抓取 · 兼容 Ollama 本地离线 / OpenAI / DeepSeek / Claude / Gemini

[🇺🇸 English](README.md) | **🇨🇳 简体中文** | [🇷🇺 Русский](README.ru.md)

[![在线演示](https://img.shields.io/badge/🚀%20在线交互演示-浏览器直接体验-6366F1?style=flat)](https://yamyucheung.github.io/chatanalyser/)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Core](https://img.shields.io/badge/核心-零pip依赖标准库-2EA44F)
![Storage](https://img.shields.io/badge/检索引擎-SQLite%20FTS5%20%2B%20向量-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-一键部署-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-请我喝杯咖啡-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/yamyucheung)

> **🚀 [点击进入交互式在线演示站 → https://yamyucheung.github.io/chatanalyser/](https://yamyucheung.github.io/chatanalyser/)**
> 100% 浏览器纯前端实时演算（文件与凭证绝不上传服务器）：内置中/英/俄 4 套真实噪声群聊样例，支持上传 `result.json`，或**直接在浏览器内通过 Telegram 扫码/手机号+2FA 登录**，选群拉取实时聊天记录并体验回复树重组、+1 折叠降噪、点击 `[#msg_id]` 高亮溯源原文及混合 RAG 问答。
>
> **🐣 零基础小白推荐先看手把手教程：**
> - 🇨🇳 **[《新手小白零基础保姆级部署与使用教程》](docs/小白保姆级部署教程.md)**
> - 🇺🇸 **[Step-by-Step Beginner Guide (English)](docs/BEGINNER_GUIDE.md)**
> - 🧠 **[架构与自动进化设计原理](docs/ARCHITECTURE.md)**

---

## 为什么 v2 抓重点比普通群聊总结准一个量级？

普通聊天总结工具直接把原始聊天灌给模型或粗暴截断最后 2 万字，60%~80% 的“+1/收到/哈哈”水消息直接把核心决策稀释掉。**ChatAnalyser v2** 用 5 层结构化流水线根治“抓不到重点”：

1. **完整保留 Telegram 富信号**：保留 `msg_id`、时间戳、`reply_to_msg_id` 回复链、管理员/群主身份、置顶标记、点赞/Reactions 数量与链接。
2. **水聊降噪 + 附议折叠**：连续的“收到 / +1 / ok / 👌”自动折叠成父消息的 `(+4 agrees)` 权重标记，既省 Token 又保留群众认可度；纯水词自动降噪过滤。
3. **回复树对话重组（Thread Reconstruction）**：按回复关系和时间间隔把穿插讨论的多个话题彻底拆开，绝不把 A 话题的结论张冠李戴到 B 话题。
4. **多信号重点预打分（Salience Ranking）**：按管理员发言、置顶、Reactions、回复深度、中英俄决策/截止/待办信号词、日期/链接密度打分，按重要度分配上下文预算并按时间顺序还原，**早期定下的关键决定绝不会被截断丢弃**。
5. **对话簇级混合 RAG + 程序化引用核验**：内置支持中文二元分词的 SQLite FTS5（人名/日期/报错码/房间号/链接 100% 精准命中）+ 可选 Ollama/OpenAI 向量 RRF 融合检索；所有输出的 `[#msg_id]` 均经程序严格核验，杜绝胡编引用。

---

## 3 分钟快速上手

### 方式 A：零依赖命令行（不用装任何 pip 包，30 秒试跑！）

```bash
git clone https://github.com/YamyuCheung/chatanalyser.git
cd chatanalyser

# 1. 零 API Key 离线极速模式（直接分析 Telegram Desktop 导出的 result.json）
python3 -m chatanalyser.cli analyze /path/to/result.json --lang zh --offline

# 2. 接入 DeepSeek / OpenAI / 本地 Ollama 跑完整大模型深度总结
cp env.example .env
# 编辑 .env 填入 LLM_API_KEY（或本机启动 Ollama 即可自动识别）
python3 -m chatanalyser.cli analyze /path/to/result.json --lang zh --scene auto -o report.md

# 3. 混合 RAG 带原文引用问答
python3 -m chatanalyser.cli ask "上线时间改到什么时候了？谁负责迁移？" --file /path/to/result.json --lang zh
```

### 方式 B：Docker Compose 一键启动网页版（推荐）

```bash
git clone https://github.com/YamyuCheung/chatanalyser.git
cd chatanalyser
cp env.example .env    # 可选：填 API Key 或直接连宿主机 Ollama
docker compose up -d --build
# 浏览器打开 http://localhost:7861 即可上传 result.json 或扫码分析！
```

### 方式 C：本机 Python 启动网页版

```bash
pip install -r requirements.txt
python3 -m chatanalyser.cli web
# 浏览器打开 http://localhost:7861
```

---

## 评测基准（`evals/`）与受控自动进化（`evolution/`）

为了让项目能够**随时代变化持续优化、同时绝不把自己改坏**，v2 内置了双层进化体系：

- **运行时软进化**：支持动态拉取 Ollama / Provider 最新模型列表（告别写死过时模型名），网页端点击 👍/👎 反馈会自动写入本群 SQLite `lessons` 经验库，越用越懂你的关注点。
- **仓库级受控自动进化流水线**：
  ```bash
  # 1. 运行 4 套中/英/俄模拟噪声群聊基准评测（回归门禁）
  python3 -m chatanalyser.cli eval --check-baseline

  # 2. 运行时代感知技术雷达（扫描依赖新版本、在线模型目录、用户负反馈痛点与仓库卫生）
  python3 -m chatanalyser.cli radar

  # 3. 运行受控自动进化周期（沙盒调优 -> 跑全部单测 + Eval 零回归门禁）
  python3 -m chatanalyser.cli evolve --max-candidates 24
  # 加上 --propose-pr 会在通过全部门禁后自动建 evolve/* 分支开 GitHub PR 并推送 Telegram 审批（绝不直推 main）
  ```

> 如需在 GitHub Actions 开启每周自动进化与 PR 回归门禁，将 [docs/workflows/ci.yml](docs/workflows/ci.yml) 与 [docs/workflows/evolve.yml](docs/workflows/evolve.yml) 复制到 `.github/workflows/` 即可。

---

## 支持本项目

如果 ChatAnalyser 帮你省下了大量爬楼看群的时间，欢迎请作者喝杯咖啡！

[![在 Ko-fi 支持作者](https://img.shields.io/badge/Ko--fi-请作者喝杯咖啡-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/yamyucheung)

---

## License

基于 [MIT License](LICENSE) 开源（原始 v1 课程归档已保留在 Git Tag `v1-archive` 中）。
