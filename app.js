/* ChatAnalyser v2 — 100% Client-Side Interactive Browser Demo Engine */

const I18N = {
  en: {
    nav_demo: "Live Demo", nav_features: "Why v2", nav_evals: "Evals & Evolution", nav_deploy: "Quick Start",
    hero_pill: "⚡ 100% Client-Side Interactive Demo · Your Files Never Leave Your Browser",
    hero_title: "Turn Noisy Telegram Groups into Grounded, Citation-Verified Intelligence",
    hero_sub: "Reply-tree thread reconstruction, automatic +1/chatter folding, multi-signal salience ranking, hybrid FTS5 + vector RAG, and controlled self-evolution — powered by a zero-dependency Python 3 core.",
    cta_try: "🚀 Try Interactive Demo Below", cta_github: "⭐ View on GitHub", cta_release: "📦 Download v2.0.0",
    pg_title: "Interactive Pipeline Playground",
    pg_sub: "Select a realistic noisy multilingual group chat — or drop your own Telegram Desktop result.json (processed 100% locally in your browser).",
    lbl_dataset: "Sample Chat Dataset", lbl_upload: "Or Upload Your Own File (Local Only)",
    btn_upload: "📁 Choose result.json or .txt", lbl_focus: "Focus Keyword (Optional)",
    btn_run: "⚡ Re-Run Pipeline", btn_export: "⬇ Export .md",
    tab_threads: "🧵 Reconstructed Threads", tab_raw: "📜 Raw Noisy Stream",
    tab_report: "📋 Evidence-First Report", tab_qa: "🔍 Hybrid-RAG Q&A",
    hint_click_cite: "Click any [#ID] citation on the right to highlight its source",
    btn_ask: "Search",
    feat_title: "Why ChatAnalyser v2 Catches What Naive Summarizers Miss",
    feat_sub: "Real structural engineering before the LLM ever sees a token.",
    cmp_bad_title: "❌ Naive Chat Summarizers", cmp_good_title: "✅ ChatAnalyser v2 Engine",
    cmp_b1: "Truncates messages[-20000:] — silently drops critical early announcements.",
    cmp_b2: "Strips reply_to, timestamps, admin badges, pins & reactions.",
    cmp_b3: "Feeds 70% +1 / ok / haha noise straight into context.",
    cmp_b4: "Embeds isolated single messages — misses context-dependent replies.",
    cmp_b5: "Unverified citations — prone to vague filler and hallucinated facts.",
    cmp_g1: "Salience-Budgeted Packing: ranks threads by importance, restores chronological order.",
    cmp_g2: "Rich Telegram Parsing: preserves msg_id, reply_to, pins, roles, reactions, URLs & filenames.",
    cmp_g3: "Agreement Folding: collapses +1 / 收到 / ok into (+N agrees) endorsement signals.",
    cmp_g4: "Thread-Level Hybrid RAG: CJK-bigram SQLite FTS5 + dense vector RRF fusion.",
    cmp_g5: "Citation Verifier: programmatically checks 100% of [#msg_id] against ground truth.",
    eval_title: "Measurable Quality & Controlled Self-Evolution",
    eval_sub: "Every optimization is gated by a 9-metric multilingual benchmark and strict safety policy — never blind edits to main.",
    eval_card1: "📊 Locked Eval Baseline (4 Multilingual Datasets)",
    eval_card2: "🧬 Controlled Self-Evolution Loop",
    evo1_t: "1. Era-Awareness Tech Radar",
    evo1_d: "Scans PyPI dependencies, live Ollama/OpenAI model catalogs, and negative 👍/👎 user feedback stored in SQLite.",
    evo2_t: "2. Bounded Sandbox Optimization",
    evo2_d: "Explores tuning parameter mutations inside an isolated evolve/* branch under evolution/policy.json.",
    evo3_t: "3. Zero-Regression Eval Gate",
    evo3_d: "Requires 100% unit test pass + strict improvement without dropping a single sub-metric.",
    evo4_t: "4. Human-Reviewed PR + Telegram Alert",
    evo4_d: "Opens a clean GitHub PR with before/after benchmark tables and notifies the maintainer for 1-click merge.",
    qs_title: "Deploy in 3 Minutes",
    qs_sub: "Zero pip dependencies for CLI & evals; Docker Compose for the full Gradio Web UI + local Ollama.",
    btn_copy: "📋 Copy Commands", copied: "✅ Copied!",
    sec_tldr: "📋 TL;DR", sec_dec: "✅ Key Decisions & Announcements", sec_act: "📝 Action Items",
    sec_facts: "🔗 Key Links, Dates & Entities", sec_oq: "❓ Open Questions", sec_ev: "📎 Verified Citations",
    none_item: "None detected in this chat.",
    stat_raw: "Raw Messages", stat_kept: "Signal Kept", stat_comp: "Noise Compressed",
    stat_folded: "Agreements Folded", stat_threads: "Reconstructed Threads", stat_cites: "Verified Citations",
    nav_tg_login: "📱 Telegram Login", cta_tg_login: "📱 Login with Telegram", btn_open_tg: "📱 Connect TG",
    tg_panel_title: "📱 Telegram Live Login (100% Browser-Direct)",
    tg_privacy_note: "🔒 Zero-server privacy: your browser connects directly to Telegram via WebSocket (WSS). Your API ID/Hash, login session, and group messages stay ONLY in your browser and never pass through any third-party server.",
    tg_lbl_api_id: "Telegram API ID", tg_lbl_api_hash: "Telegram API Hash",
    tg_remember: "Remember in this browser", tg_clear_saved: "🗑 Clear Saved",
    tg_help_summary: "❓ How to get your free API ID & API Hash in 60 seconds (my.telegram.org)",
    tg_help_s1: "Open my.telegram.org and sign in with your Telegram phone number.",
    tg_help_s2: "Click API development tools, enter any app title & short name (e.g. chatanalyser), and submit.",
    tg_help_s3: "Copy App api_id and App api_hash above. Never share them publicly — here they stay strictly inside your browser.",
    tg_open_my_tg: "🔗 Open my.telegram.org ↗",
    tg_tab_qr: "📷 QR Code Login (Recommended)", tg_tab_phone: "📞 Phone + Code Login",
    tg_btn_qr_start: "📷 Generate QR Code", tg_btn_cancel: "Cancel", tg_btn_resume: "⚡ Restore Saved Session",
    tg_qr_instr: "Open Telegram App on your phone → Settings → Devices → Link Desktop Device → scan this QR code.",
    tg_qr_deeplink: "📱 Open in Telegram App",
    tg_btn_send_code: "📩 Send Login Code", tg_btn_verify_code: "✅ Verify Code", tg_btn_2fa: "🔓 Unlock 2FA",
    tg_btn_refresh: "🔄 Refresh Chats", tg_btn_logout: "🚪 Logout & Wipe Session",
    tg_lbl_pick_chat: "Select Group / Channel / Chat", tg_lbl_limit: "Max Messages", tg_lbl_days: "Time Range",
    tg_days_all: "All recent messages", tg_days_1: "Last 24 hours", tg_days_3: "Last 3 days", tg_days_7: "Last 7 days", tg_days_30: "Last 30 days",
    tg_btn_fetch: "⚡ Fetch & Analyze Chat", tg_btn_dl_json: "⬇ Download Raw result.json",
    tg_status_disconnected: "Disconnected", tg_status_connected: "Connected",
    tg_loading_sdk: "⏳ Loading browser MTProto engine (first time only)...",
    tg_connecting: "⏳ Connecting directly to Telegram servers via WSS...",
    tg_qr_ready: "📷 QR code ready — auto-refreshes before expiry.",
    tg_code_sent_app: "📩 Login code sent to your Telegram app. Enter it below.",
    tg_code_sent_sms: "📩 Login code sent via SMS. Enter it below.",
    tg_2fa_needed: "🔐 2FA Cloud Password required",
    tg_err_creds: "Please enter a valid numeric API ID and 32-char API Hash from my.telegram.org.",
    tg_err_phone: "Please enter your phone number in international format (e.g. +86... or +1...).",
    tg_err_net: "Tip: Make sure your browser can reach Telegram (enable VPN/proxy if Telegram is blocked in your region).",
    tg_loading_chats: "⏳ Loading your Telegram chats...",
    tg_chats_loaded: "✅ Loaded {n} chats. Pick one and click Fetch & Analyze!",
    tg_fetching: "⏳ Fetching messages from Telegram... ({cur}/{max})",
    tg_fetch_done: "✅ Fetched {n} messages from \"{name}\" and ran ChatAnalyser v2!",
    tg_fetch_empty: "No text messages found in the selected time range.",
    tg_cleared: "🗑 Cleared all saved Telegram credentials and session from this browser.",
    tg_logged_out: "🚪 Logged out and wiped browser session.",
  },
  zh: {
    nav_demo: "在线演示", nav_features: "核心对比", nav_evals: "评测与进化", nav_deploy: "快速部署",
    hero_pill: "⚡ 100% 浏览器本地实时演算 · 聊天文件绝不上传任何服务器",
    hero_title: "把吵杂的 Telegram 群聊，提炼成带原文核验的重点情报",
    hero_sub: "回复树话题重组、自动折叠 +1/收到/水聊、多信号重点预打分、中文友好 FTS5+向量混合 RAG 与受控自动进化 —— 核心引擎零 pip 依赖纯 Python 3 驱动。",
    cta_try: "🚀 立即在下方交互体验", cta_github: "⭐ 前往 GitHub 仓库", cta_release: "📦 下载 v2.0.0",
    pg_title: "交互式分析流水线演示台",
    pg_sub: "切换 4 套真实多语种噪声群聊样例 —— 或直接拖入你自己的 Telegram Desktop 导出文件 result.json（完全在浏览器本地运行）。",
    lbl_dataset: "内置群聊演示样例", lbl_upload: "或上传自己的文件（纯本地解析）",
    btn_upload: "📁 选择 result.json 或 .txt", lbl_focus: "关注焦点关键词（可选）",
    btn_run: "⚡ 重新运行分析", btn_export: "⬇ 导出 Markdown",
    tab_threads: "🧵 重组后的话题簇", tab_raw: "📜 原始噪声消息流",
    tab_report: "📋 证据优先重点报告", tab_qa: "🔍 混合 RAG 溯源问答",
    hint_click_cite: "点击右侧任意 [#ID] 引用标签，即可在左侧高亮原话",
    btn_ask: "搜索问答",
    feat_title: "为什么 ChatAnalyser v2 能抓到别人漏掉的重点？",
    feat_sub: "在消息进入大模型之前，先做扎实的结构化信号工程。",
    cmp_bad_title: "❌ 普通群聊总结工具", cmp_good_title: "✅ ChatAnalyser v2 引擎",
    cmp_b1: "暴力截断最后 2 万字 —— 前面发的关键公告和拍板直接丢失。",
    cmp_b2: "扔掉 reply_to 回复关系、时间戳、管理员身份、置顶与点赞数。",
    cmp_b3: "把 70% 的 +1 / 收到 / 哈哈 水聊原样灌给模型，稀释信噪比。",
    cmp_b4: "单条孤立做向量 —— 脱离上下文的回复根本搜不到。",
    cmp_b5: "缺少引用核验 —— 容易写出空话套话甚至编造消息编号。",
    cmp_g1: "按重要度分配预算：优先保留高分话题簇，再按时间顺序还原因果。",
    cmp_g2: "完整保留富元数据：msg_id、回复链、置顶、管理员、点赞、链接与文件名。",
    cmp_g3: "附议折叠降噪：把连续的 +1/收到/ok 折成 (+N agrees) 权重信号。",
    cmp_g4: "对话簇级混合 RAG：内置中文二元分词 FTS5 + 向量 RRF 融合检索。",
    cmp_g5: "程序化引用核验：100% 校验 [#msg_id] 真实存在，零幻觉引用。",
    eval_title: "可量化的质量评测 & 受控自动进化",
    eval_sub: "每一次优化都必须通过 9 项多语种基准门禁和严格安全策略 —— 绝不无监督直改主分支。",
    eval_card1: "📊 锁定基准得分（4 套多语种群聊）",
    eval_card2: "🧬 受控自动进化闭环",
    evo1_t: "1. 时代感知技术雷达",
    evo1_d: "自动巡检 PyPI 依赖更新、Ollama/OpenAI 在线模型目录与 SQLite 中的用户 👎 负反馈痛点。",
    evo2_t: "2. 沙盒有界参数调优",
    evo2_d: "在独立 evolve/* 分支受 policy.json 约束下探索权重与策略改进。",
    evo3_t: "3. 零回归 Eval 硬门禁",
    evo3_d: "必须通过 100% 单元测试且任意单项指标零退化才允许放行。",
    evo4_t: "4. 人工审核 PR + Telegram 推送",
    evo4_d: "自动开附带前后对比表的 GitHub PR 并推送给维护者一键审批合并。",
    qs_title: "3 分钟部署上线",
    qs_sub: "命令行与评测纯标准库零依赖；Docker Compose 一键启动完整网页版 + 本地 Ollama。",
    btn_copy: "📋 复制命令", copied: "✅ 已复制！",
    sec_tldr: "📋 核心速览（TL;DR）", sec_dec: "✅ 关键结论与重要通知", sec_act: "📝 待办事项",
    sec_facts: "🔗 关键链接、时间与实体", sec_oq: "❓ 未决问题", sec_ev: "📎 已核验原文证据",
    none_item: "当前聊天中未识别到明确项。",
    stat_raw: "原始消息", stat_kept: "有效信号", stat_comp: "噪声压缩率",
    stat_folded: "折叠附议", stat_threads: "重组话题簇", stat_cites: "核验引用数",
    nav_tg_login: "📱 TG 登录", cta_tg_login: "📱 用 Telegram 登录拉群", btn_open_tg: "📱 连接 TG",
    tg_panel_title: "📱 Telegram 实时登录（100% 浏览器直连）",
    tg_privacy_note: "🔒 零服务器隐私保护：你的浏览器通过 WebSocket (WSS) 直连 Telegram 官方服务器，API 凭证、登录会话与拉取的群消息仅存在本地浏览器，绝不经过任何第三方中转。",
    tg_lbl_api_id: "Telegram API ID", tg_lbl_api_hash: "Telegram API Hash",
    tg_remember: "在当前浏览器记住凭证与会话", tg_clear_saved: "🗑 清除本地保存",
    tg_help_summary: "❓ 60 秒免费获取自己的 API ID 和 API Hash 教程（my.telegram.org）",
    tg_help_s1: "打开 my.telegram.org，用你的 Telegram 手机号登录并输入 TG App 收到的验证码。",
    tg_help_s2: "点进 API development tools，随便填一个应用名和短名称（如 chatanalyser）提交。",
    tg_help_s3: "把页面显示的 App api_id 和 App api_hash 复制填到上面即可（仅保存在你的浏览器里）。",
    tg_open_my_tg: "🔗 打开 my.telegram.org ↗",
    tg_tab_qr: "📷 扫码登录（推荐）", tg_tab_phone: "📞 手机号验证码登录",
    tg_btn_qr_start: "📷 生成登录二维码", tg_btn_cancel: "取消", tg_btn_resume: "⚡ 恢复上次登录会话",
    tg_qr_instr: "打开手机 Telegram → 设置（Settings）→ 设备（Devices）→ 连接桌面设备（Link Desktop Device）→ 扫描此二维码。",
    tg_qr_deeplink: "📱 直接唤起本机 Telegram",
    tg_btn_send_code: "📩 发送验证码", tg_btn_verify_code: "✅ 验证登录码", tg_btn_2fa: "🔓 验证两步密码",
    tg_btn_refresh: "🔄 刷新群聊列表", tg_btn_logout: "🚪 退出并清空会话",
    tg_lbl_pick_chat: "选择要分析的群聊 / 频道 / 对话", tg_lbl_limit: "拉取消息条数", tg_lbl_days: "时间范围",
    tg_days_all: "最近全部消息", tg_days_1: "最近 24 小时", tg_days_3: "最近 3 天", tg_days_7: "最近 7 天", tg_days_30: "最近 30 天",
    tg_btn_fetch: "⚡ 拉取并立即分析该群", tg_btn_dl_json: "⬇ 下载原始 result.json",
    tg_status_disconnected: "未连接", tg_status_connected: "已连接",
    tg_loading_sdk: "⏳ 首次加载浏览器 MTProto 引擎中（约 380KB gzip）...",
    tg_connecting: "⏳ 正在通过 WSS 直连 Telegram 服务器...",
    tg_qr_ready: "📷 二维码已生成（过期前会自动刷新）。",
    tg_code_sent_app: "📩 验证码已发送到你的 Telegram 客户端，请在下方输入。",
    tg_code_sent_sms: "📩 验证码已通过短信发送，请在下方输入。",
    tg_2fa_needed: "🔐 该账号开启了两步验证（2FA），请输入云密码",
    tg_err_creds: "请先填写有效的数字 API ID 和 32 位 API Hash（从 my.telegram.org 获取）。",
    tg_err_phone: "请输入带国际区号的手机号（例如 +8613800138000 或 +1...）。",
    tg_err_net: "提示：若所在网络无法直连 Telegram，请先开启代理/梯子后再试。",
    tg_loading_chats: "⏳ 正在拉取你的群聊列表...",
    tg_chats_loaded: "✅ 已加载 {n} 个对话，选一个群点「拉取并立即分析」即可！",
    tg_fetching: "⏳ 正在从 Telegram 拉取消息... ({cur}/{max})",
    tg_fetch_done: "✅ 已拉取「{name}」的 {n} 条消息并完成 v2 重点分析！",
    tg_fetch_empty: "所选时间范围内未拉取到文字消息。",
    tg_cleared: "🗑 已清空本浏览器保存的 Telegram 凭证与会话。",
    tg_logged_out: "🚪 已安全退出登录并清除浏览器会话。",
  },
  ru: {
    nav_demo: "Демо", nav_features: "Почему v2", nav_evals: "Бенчмарк и Эволюция", nav_deploy: "Быстрый старт",
    hero_pill: "⚡ 100% локально в браузере · Файлы никуда не отправляются",
    hero_title: "Превратите шумные чаты Telegram в точные отчёты с проверкой цитат",
    hero_sub: "Реконструкция веток ответов, сворачивание +1/ок, ранжирование важности, гибридный FTS5+Vector RAG и контролируемая эволюция — на чистом Python 3 без зависимостей.",
    cta_try: "🚀 Попробовать демо ниже", cta_github: "⭐ Открыть GitHub", cta_release: "📦 Скачать v2.0.0",
    pg_title: "Интерактивная песочница пайплайна",
    pg_sub: "Выберите пример многоязычного чата или загрузите свой экспорт Telegram Desktop result.json (обрабатывается локально в браузере).",
    lbl_dataset: "Примеры чатов", lbl_upload: "Или загрузите свой файл (локально)",
    btn_upload: "📁 Выбрать result.json / .txt", lbl_focus: "Ключевое слово (опционально)",
    btn_run: "⚡ Запустить анализ", btn_export: "⬇ Экспорт .md",
    tab_threads: "🧵 Реконструированные треды", tab_raw: "📜 Исходный поток",
    tab_report: "📋 Отчёт с цитатами", tab_qa: "🔍 Гибридный RAG Q&A",
    hint_click_cite: "Нажмите на любой [#ID] справа, чтобы подсветить оригинал слева",
    btn_ask: "Найти",
    feat_title: "Почему ChatAnalyser v2 не пропускает главное",
    feat_sub: "Структурная предобработка сигналов до вызова LLM.",
    cmp_bad_title: "❌ Обычные суммаризаторы", cmp_good_title: "✅ Движок ChatAnalyser v2",
    cmp_b1: "Обрезают хвост messages[-20000:] — теряют важные ранние решения.",
    cmp_b2: "Удаляют reply_to, время, роли админов, закрепы и реакции.",
    cmp_b3: "Скармливают модели 70% шума (+1, ок, ахаха).",
    cmp_b4: "Индексируют отдельные реплики без контекста ветки.",
    cmp_b5: "Не проверяют цитаты — возможны выдуманные ссылки.",
    cmp_g1: "Бюджетирование по важности + восстановление хронологии.",
    cmp_g2: "Полный парсинг метаданных: msg_id, reply_to, закрепы, роли, реакции, URL.",
    cmp_g3: "Сворачивание согласий (+1/ок/принято) в счётчик (+N agrees).",
    cmp_g4: "Гибридный поиск по тредам: FTS5 + векторное слияние RRF.",
    cmp_g5: "Программная проверка 100% цитат [#msg_id].",
    eval_title: "Измеримое качество и контролируемая эволюция",
    eval_sub: "Любая оптимизация проходит 9-метричный бенчмарк и политику безопасности без прямых правок в main.",
    eval_card1: "📊 Базовый бенчмарк (4 датасета)", eval_card2: "🧬 Цикл самоэволюции",
    evo1_t: "1. Tech Radar", evo1_d: "Проверяет версии PyPI, каталоги моделей Ollama/OpenAI и обратную связь пользователей.",
    evo2_t: "2. Оптимизация в песочнице", evo2_d: "Тестирует параметры в ветке evolve/* по правилам evolution/policy.json.",
    evo3_t: "3. Гейт без регрессий", evo3_d: "Требует 100% прохождения тестов и отсутствия падения метрик.",
    evo4_t: "4. Pull Request + Telegram", evo4_d: "Создаёт PR с таблицей метрик до/после для одобрения человеком.",
    qs_title: "Запуск за 3 минуты", qs_sub: "CLI без зависимостей или Docker Compose с веб-интерфейсом.",
    btn_copy: "📋 Скопировать", copied: "✅ Скопировано!",
    sec_tldr: "📋 Краткое резюме", sec_dec: "✅ Ключевые решения", sec_act: "📝 Задачи",
    sec_facts: "🔗 Ссылки, даты и сущности", sec_oq: "❓ Открытые вопросы", sec_ev: "📎 Подтверждённые цитаты",
    none_item: "Не обнаружено.",
    stat_raw: "Всего сообщений", stat_kept: "Значимых", stat_comp: "Сжатие шума",
    stat_folded: "Свёрнуто +1", stat_threads: "Тредов", stat_cites: "Проверено цитат",
    nav_tg_login: "📱 Войти в TG", cta_tg_login: "📱 Войти через Telegram", btn_open_tg: "📱 Войти в TG",
    tg_panel_title: "📱 Вход в Telegram (100% напрямую из браузера)",
    tg_privacy_note: "🔒 Без сервера: браузер подключается напрямую к Telegram по WebSocket (WSS). Ваши API ID/Hash, сессия и сообщения остаются только в браузере.",
    tg_lbl_api_id: "Telegram API ID", tg_lbl_api_hash: "Telegram API Hash",
    tg_remember: "Запомнить в этом браузере", tg_clear_saved: "🗑 Очистить",
    tg_help_summary: "❓ Как получить бесплатные API ID и API Hash за 60 секунд (my.telegram.org)",
    tg_help_s1: "Откройте my.telegram.org и войдите по номеру телефона Telegram.",
    tg_help_s2: "Перейдите в API development tools, укажите любое название приложения и создайте ключ.",
    tg_help_s3: "Скопируйте App api_id и App api_hash выше — они сохраняются только локально.",
    tg_open_my_tg: "🔗 Открыть my.telegram.org ↗",
    tg_tab_qr: "📷 Вход по QR-коду (рекомендуется)", tg_tab_phone: "📞 Вход по номеру телефона",
    tg_btn_qr_start: "📷 Показать QR-код", tg_btn_cancel: "Отмена", tg_btn_resume: "⚡ Восстановить сессию",
    tg_qr_instr: "Откройте Telegram на телефоне → Настройки → Устройства → Подключить устройство → отсканируйте QR-код.",
    tg_qr_deeplink: "📱 Открыть в Telegram",
    tg_btn_send_code: "📩 Отправить код", tg_btn_verify_code: "✅ Подтвердить код", tg_btn_2fa: "🔓 Подтвердить 2FA",
    tg_btn_refresh: "🔄 Обновить чаты", tg_btn_logout: "🚪 Выйти и очистить сессию",
    tg_lbl_pick_chat: "Выберите группу / канал / чат", tg_lbl_limit: "Макс. сообщений", tg_lbl_days: "Период",
    tg_days_all: "Все последние", tg_days_1: "За 24 часа", tg_days_3: "За 3 дня", tg_days_7: "За 7 дней", tg_days_30: "За 30 дней",
    tg_btn_fetch: "⚡ Загрузить и проанализировать", tg_btn_dl_json: "⬇ Скачать result.json",
    tg_status_disconnected: "Не подключено", tg_status_connected: "Подключено",
    tg_loading_sdk: "⏳ Загрузка MTProto-движка браузера...",
    tg_connecting: "⏳ Прямое подключение к серверам Telegram (WSS)...",
    tg_qr_ready: "📷 QR-код готов (обновляется автоматически).",
    tg_code_sent_app: "📩 Код отправлен в приложение Telegram. Введите его ниже.",
    tg_code_sent_sms: "📩 Код отправлен по SMS. Введите его ниже.",
    tg_2fa_needed: "🔐 Требуется облачный пароль (2FA)",
    tg_err_creds: "Укажите корректный числовой API ID и 32-символьный API Hash с my.telegram.org.",
    tg_err_phone: "Введите номер телефона в международном формате (+7..., +1...).",
    tg_err_net: "Подсказка: убедитесь, что у браузера есть доступ к серверам Telegram.",
    tg_loading_chats: "⏳ Загружаем список ваших чатов...",
    tg_chats_loaded: "✅ Загружено {n} чатов. Выберите чат и нажмите «Загрузить и проанализировать»!",
    tg_fetching: "⏳ Загружаем сообщения из Telegram... ({cur}/{max})",
    tg_fetch_done: "✅ Загружено {n} сообщений из «{name}» — отчёт готов!",
    tg_fetch_empty: "За выбранный период текстовых сообщений не найдено.",
    tg_cleared: "🗑 Сохранённые данные Telegram удалены из браузера.",
    tg_logged_out: "🚪 Выход выполнен, сессия браузера очищена.",
  }
};

const QS_SNIPPETS = {
  cli: `git clone https://github.com/YamyuCheung/chatanalyser.git
cd chatanalyser

# Instant offline extractive report (zero pip packages, zero API key!)
python3 -m chatanalyser.cli analyze /path/to/result.json --lang en --offline -o report.md

# Or with OpenAI / DeepSeek / local Ollama + Hybrid RAG Q&A:
cp env.example .env
python3 -m chatanalyser.cli analyze /path/to/result.json --scene auto -o report.md
python3 -m chatanalyser.cli ask "When is the release deadline?" --file /path/to/result.json`,
  docker: `git clone https://github.com/YamyuCheung/chatanalyser.git
cd chatanalyser
cp env.example .env   # Optional: set LLM_API_KEY or connect local Ollama
docker compose up -d --build
# Open http://localhost:7861 in your browser!`,
  evolve: `# Run 9-metric multilingual eval benchmark & regression gate
python3 -m chatanalyser.cli eval --check-baseline

# Run Automated Tech Radar (PyPI deps, live model catalog, user feedback)
python3 -m chatanalyser.cli radar

# Run Controlled Self-Evolution Cycle (sandbox + eval gate + PR)
python3 -m chatanalyser.cli evolve --propose-pr --max-candidates 24`
};

const DS_LABELS = {
  study_exam_en: "🎓 CS-401 Exam (EN)",
  work_sprint_zh: "💻 研发发版群 (ZH)",
  ops_incident_ru: "🚨 SRE Incident (RU)",
  community_long_noise_zh_en: "📡 社群长水聊 (ZH/EN)",
};

/* --- Core Engine Port (mirrors chatanalyser/preprocessor.py & analyzer.py) --- */
const AGREE_RE = /^(?:\+1|\+\d+|1|ok+|okay|k+|kk|roger|ack|yup|yep|yes|agreed?|sounds good|lgtm|got it|copy that|done|thx|thanks|ty|收到|好的+|好哒|好嘞|可以|行|没问题|同意|赞同|附议|支持|明白|了解|知道了|好的谢谢|谢谢|感谢|辛苦了|ок|окей|да|согласен|согласна|принято|понял|поняла|поддерживаю|спасибо|плюсую|\+|[\u{1F44D}\u{1F44C}\u{1F64F}\u{2705}\u{1F525}\u{1F389}\u{1F4AF}\u{1F44F}\u{2764}\uFE0F\s!！。.~～]+)$/iu;
const NOISE_RE = /^(?:ha(?:ha)+|he(?:he)+|lol+|lmao+|rofl+|xd+|omg|wtf|brb|gn|gm|hi+|hey+|hello+|yo+|hmm+|wow+|哈+|呵+|嘻+|草+|笑死|6+|牛逼|nb|早+|早安|晚安|冒泡|路过|打卡|签到|吃瓜|蹲|顶|dd|在吗|\?+|？+|。+|\.+|а?ха(?:ха)+[хaа]*|ахах+а?|хах+а?|лол|кек|привет|ку|хм+|ого|[\u{1F600}-\u{1F64F}\u{1F900}-\u{1F9FF}\u{1F300}-\u{1F5FF}\s!！?？。.~～]+)$/iu;
const DECISION_RE = /(?:决定|最终|定下来|拍板|确认(?:为|采用|使用|改)|结论|统一|正式|通知|公告|重要|decided|decision|confirmed|final(?:ly)?|approved|settled|official|announcement|important|решили|решение|подтверждено|итог|утвердили|официально|важно)/gi;
const DEADLINE_RE = /(?:截止|之前|改到|推迟|提前|周[一二三四五六日天]|明[天早晚]|后天|下周|\d{1,2}月\d{1,2}[日号]|\d{1,2}:\d{2}|deadline|due\s+(?:by|on)|moved\s+to|extended|postponed|tomorrow|дедлайн|до\s+\d|перенес|завтра|срок)/gi;
const ACTION_RE = /(?:待办|负责|我来|麻烦|请(?:各位|大家|务必)|记得|需要|修复|上线|部署|提交|安排|跟进|检查|升级|迁移|回滚|action\s*item|todo|assigned|please\s+(?:submit|check|update|deploy|fix)|remember\s+to|задача|ответственный|нужно|исправить|сдать)/gi;
const QUESTION_RE = /[?？]|(?:怎么|如何|什么时候|哪里|为什么|有没有|是否|请问|how\s+to|when\s+is|where\s+is|anyone\s+know|кто\s+знает|когда|где)/i;
const URL_RE = /https?:\/\/[^\s<>"')\]）]+/gi;
const DATE_RE = /(?:\b20\d{2}[-\/]\d{1,2}[-\/]\d{1,2}\b|\b\d{1,2}[:：]\d{2}\b|\d{1,2}月\d{1,2}[日号]|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b)/gi;
const NUM_RE = /(?:[$¥€£₽]\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s?(?:元|USD|CNY|ms|%)|v\d+\.\d+(?:\.\d+)?|#[A-Z0-9_-]{2,}|\bRoom\s+[A-Z0-9-]+\b)/gi;

const SCENE_RES = {
  study: /(?:\b(?:exam|midterm|final|homework|assignment|professor|lecture|syllabus|gradescope)\b|\broom\s+[a-z0-9]|考试|作业|老师|教室|答辩|论文|экзамен|зачёт|преподаватель)/gi,
  ops: /(?:\b(?:outage|incident|502|503|latency|rollback|nginx|xray|k8s|alert|cpu|oom)\b|故障|报警|宕机|回滚|监控|инцидент|упал|откат|деплой|сервер)/gi,
  work: /(?:\b(?:sprint|pr|release|roadmap|milestone|design doc|api|frontend|backend|ticket|bug)\b|需求|排期|上线|评审|接口|发版|спринт|релиз|задача)/gi,
  community: /(?:\b(?:community|group rules|channel update)\b|群主|免费订阅|订阅源|重要公告|交流群|群规|合租|活动通知|сообщество)/gi,
};

function escHtml(s) {
  return String(s || "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function hasMatch(re, text) {
  re.lastIndex = 0;
  return re.test(text || "");
}

function flattenTgText(rawText) {
  let urls = [];
  let text = "";
  if (typeof rawText === "string") {
    text = rawText;
  } else if (Array.isArray(rawText)) {
    for (const part of rawText) {
      if (typeof part === "string") text += part;
      else if (part && typeof part === "object") {
        text += part.text || "";
        if ((part.type === "link" || part.type === "text_link") && part.href && /^https?:\/\//i.test(part.href)) {
          urls.push(part.href);
        }
      }
    }
  }
  const found = text.match(URL_RE) || [];
  for (const u of found) {
    const clean = u.replace(/[.,;:!?)]+$/, "");
    if (!urls.includes(clean)) urls.push(clean);
  }
  return { text: text.trim(), urls };
}

function parseTelegramJson(data) {
  const admins = new Set((data.admins || []).map(a => String(a).toLowerCase()));
  const pinnedIds = new Set((data.pinned_message_ids || []).map(Number));
  const rawMsgs = data.messages || [];
  for (const rm of rawMsgs) {
    if (rm && rm.type === "service" && rm.action === "pin_message" && rm.message_id) {
      pinnedIds.add(Number(rm.message_id));
    }
  }
  const out = [];
  rawMsgs.forEach((rm, idx) => {
    if (!rm || (rm.type && rm.type !== "message")) return;
    const { text, urls } = flattenTgText(rm.text || "");
    const fileName = rm.file_name || (typeof rm.file === "string" && !rm.file.startsWith("(") ? rm.file.split("/").pop() : "");
    const finalText = text || (fileName ? `[file: ${fileName}]` : "");
    if (!finalText) return;
    const id = Number(rm.id || idx + 1);
    const sender = String(rm.from || rm.sender || "Unknown").trim();
    let role = String(rm.sender_role || "").toLowerCase();
    if (!["owner", "admin", "bot", "member"].includes(role)) {
      role = admins.has(sender.toLowerCase()) ? "admin" : "member";
    }
    let rx = typeof rm.reactions_count === "number" ? rm.reactions_count : 0;
    if (Array.isArray(rm.reactions)) {
      rx = rm.reactions.reduce((acc, r) => acc + (Number(r.count) || 0), 0);
    }
    const ts = rm.date ? new Date(rm.date) : new Date(2026, 0, 1, 9, idx);
    out.push({
      msg_id: id,
      timestamp: isNaN(ts.getTime()) ? new Date(2026, 0, 1, 9, idx) : ts,
      ts_str: (rm.date || "").replace("T", " ").slice(0, 16) || "2026-01-01 09:00",
      sender,
      sender_role: role,
      reply_to: rm.reply_to_message_id ? Number(rm.reply_to_message_id) : null,
      reactions: rx,
      is_pinned: Boolean(rm.is_pinned || pinnedIds.has(id)),
      forward_from: rm.forwarded_from || "",
      file_name: fileName,
      text: finalText,
      urls,
      agreements_folded: 0,
      status: "kept",
    });
  });
  out.sort((a, b) => a.timestamp - b.timestamp || a.msg_id - b.msg_id);
  return { name: data.name || data.title || "Imported Chat", messages: out };
}

function parsePlainText(raw, name) {
  const lines = raw.split(/\r?\n/);
  const out = [];
  let seq = 1;
  for (const ln of lines) {
    const s = ln.trim();
    if (!s) continue;
    const m = s.match(/^(?:\[(?:#?(\d+)\s*\|\s*)?(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}(?::\d{2})?)\]\s*)?([^:：]{1,40})[:：]\s*(.+)$/);
    if (m) {
      const id = m[1] ? Number(m[1]) : seq++;
      const dtStr = m[2] || "2026-01-01 09:00";
      const body = m[4].trim();
      out.push({
        msg_id: id,
        timestamp: new Date(dtStr.replace(" ", "T")),
        ts_str: dtStr.slice(0, 16),
        sender: m[3].trim(),
        sender_role: "member",
        reply_to: null, reactions: 0, is_pinned: false, forward_from: "", file_name: "",
        text: body, urls: body.match(URL_RE) || [], agreements_folded: 0, status: "kept",
      });
    } else if (out.length) {
      out[out.length - 1].text += "\n" + s;
    }
  }
  return { name: name || "Uploaded Log", messages: out };
}

function runPipeline(rawMessages, focus = "") {
  const msgs = rawMessages.map(m => ({ ...m, agreements_folded: 0, status: "kept" }));
  const repliedTargets = new Set(msgs.filter(m => m.reply_to).map(m => m.reply_to));
  const kept = [];
  const byId = new Map();
  let noiseDropped = 0;
  let agreementsFolded = 0;

  for (const m of msgs) {
    const isRef = repliedTargets.has(m.msg_id);
    if (!isRef && !m.is_pinned && !m.urls.length && m.text.length <= 16 && AGREE_RE.test(m.text)) {
      let target = (m.reply_to && byId.get(m.reply_to)) || null;
      if (!target && kept.length && (m.timestamp - kept[kept.length - 1].timestamp) <= 900000) {
        target = kept[kept.length - 1];
      }
      if (target) {
        target.agreements_folded += 1;
        agreementsFolded += 1;
        m.status = "folded";
        continue;
      }
    }
    if (!isRef && !m.is_pinned && !m.urls.length && m.reactions < 3 && m.text.length <= 16 && NOISE_RE.test(m.text)) {
      noiseDropped += 1;
      m.status = "noise";
      continue;
    }
    kept.push(m);
    byId.set(m.msg_id, m);
  }

  // Union-Find thread reconstruction
  const n = kept.length;
  const parent = Array.from({ length: n }, (_, i) => i);
  const find = x => { while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; } return x; };
  const union = (a, b) => { const ra = find(a), rb = find(b); if (ra !== rb) parent[Math.max(ra, rb)] = Math.min(ra, rb); };

  const idToIdx = new Map(kept.map((m, i) => [m.msg_id, i]));
  const hasReply = new Set();
  kept.forEach((m, i) => {
    if (m.reply_to && idToIdx.has(m.reply_to)) {
      const pi = idToIdx.get(m.reply_to);
      union(pi, i);
      hasReply.add(i);
      hasReply.add(pi);
    }
  });

  const gapMs = 35 * 60 * 1000;
  for (let i = 1; i < n; i++) {
    const cur = kept[i];
    if ((cur.reply_to && idToIdx.has(cur.reply_to)) || hasReply.has(i) || cur.is_pinned) continue;
    const prev = kept[i - 1];
    if ((cur.timestamp - prev.timestamp) <= gapMs && !prev.is_pinned) {
      if (!hasReply.has(i - 1) || cur.sender === prev.sender) union(find(i - 1), i);
    }
  }

  const groups = new Map();
  kept.forEach((m, i) => {
    const r = find(i);
    if (!groups.has(r)) groups.set(r, []);
    groups.get(r).push(m);
  });

  const threads = Array.from(groups.values())
    .sort((a, b) => a[0].timestamp - b[0].timestamp)
    .map((cluster, idx) => {
      const textAll = cluster.map(m => m.text).join("\n");
      const admins = cluster.filter(m => m.sender_role === "admin" || m.sender_role === "owner").length;
      const pins = cluster.filter(m => m.is_pinned).length;
      const rx = cluster.reduce((s, m) => s + m.reactions, 0);
      const replies = cluster.filter(m => m.reply_to).length;
      const agrees = cluster.reduce((s, m) => s + m.agreements_folded, 0);
      const users = new Set(cluster.map(m => m.sender)).size;
      const decHits = (textAll.match(DECISION_RE) || []).length;
      const dlHits = (textAll.match(DEADLINE_RE) || []).length;
      const actHits = (textAll.match(ACTION_RE) || []).length;
      const urls = [...new Set(cluster.flatMap(m => m.urls))];
      const dates = [...new Set(textAll.match(DATE_RE) || [])];
      const nums = [...new Set(textAll.match(NUM_RE) || [])];
      const shortRatio = cluster.filter(m => m.text.length <= 12 && !m.urls.length && !m.is_pinned).length / cluster.length;
      const avgLen = cluster.reduce((s, m) => s + m.text.length, 0) / cluster.length;

      let score =
        Math.min(3, admins) * 2.4 +
        Math.min(2, pins) * 4.5 +
        Math.log1p(rx) * 1.35 +
        Math.log1p(replies) * 0.9 +
        Math.log1p(Math.max(0, users - 1)) * 0.75 +
        Math.min(4, decHits) * 3.2 +
        Math.min(4, dlHits) * 2.8 +
        Math.min(4, actHits) * 2.5 +
        Math.min(3, urls.length) * 1.6 +
        Math.min(4, dates.length) * 1.5 +
        Math.min(3, nums.length) * 1.1 +
        Math.log1p(agrees) * 0.85 +
        Math.min(1.5, avgLen / 120) -
        shortRatio * 2.4;
      score = Math.max(0, Math.round(score * 100) / 100);

      return { thread_id: idx + 1, messages: cluster, salience: score, urls, dates, nums, agrees, rx };
    });

  // Auto-detect scene
  const corpus = kept.map(m => m.text).join("\n");
  let scene = "community", bestSceneHits = 1;
  for (const [sc, re] of Object.entries(SCENE_RES)) {
    const cnt = (corpus.match(re) || []).length;
    if (cnt > bestSceneHits) { bestSceneHits = cnt; scene = sc; }
  }

  // Build structured report
  const focusL = focus.trim().toLowerCase();
  const ranked = [...threads].sort((a, b) => {
    const fa = focusL && a.messages.some(m => m.text.toLowerCase().includes(focusL)) ? 1 : 0;
    const fb = focusL && b.messages.some(m => m.text.toLowerCase().includes(focusL)) ? 1 : 0;
    return (fb - fa) || (b.salience - a.salience);
  });

  const tldr = [], decisions = [], actions = [], facts = [], openQuestions = [];
  const citedSet = new Set();

  for (const t of ranked.slice(0, 8)) {
    const bestMsg = [...t.messages].sort((a, b) => {
      const sa = (a.is_pinned ? 3 : 0) + (a.sender_role === "admin" ? 2 : 0) + (hasMatch(DECISION_RE, a.text) ? 2 : 0) + a.reactions + a.agreements_folded;
      const sb = (b.is_pinned ? 3 : 0) + (b.sender_role === "admin" ? 2 : 0) + (hasMatch(DECISION_RE, b.text) ? 2 : 0) + b.reactions + b.agreements_folded;
      return sb - sa;
    })[0];
    if (tldr.length < 4 && bestMsg) {
      tldr.push({ text: `[${bestMsg.sender}] ${bestMsg.text.slice(0, 150)}`, ids: [bestMsg.msg_id] });
      citedSet.add(bestMsg.msg_id);
    }
    t.messages.forEach((m, mi) => {
      const isDec = hasMatch(DECISION_RE, m.text);
      if (m.is_pinned || isDec) {
        decisions.push({ text: m.text, owner: m.sender, ids: [m.msg_id] });
        citedSet.add(m.msg_id);
      }
      if (hasMatch(ACTION_RE, m.text) || hasMatch(DEADLINE_RE, m.text)) {
        actions.push({ text: m.text, owner: m.sender, deadline: t.dates.slice(0, 2).join(", "), ids: [m.msg_id] });
        citedSet.add(m.msg_id);
      }
      for (const u of m.urls) {
        facts.push({ text: `${u} — ${m.text.slice(0, 90)}`, ids: [m.msg_id] });
        citedSet.add(m.msg_id);
      }
      if (QUESTION_RE.test(m.text) && !isDec) {
        const answered = t.messages.slice(mi + 1).some(x => x.reply_to === m.msg_id);
        if (!answered && openQuestions.length < 5) {
          openQuestions.push({ text: m.text, ids: [m.msg_id] });
          citedSet.add(m.msg_id);
        }
      }
    });
  }

  return {
    rawMessages: msgs,
    threads,
    rankedThreads: ranked,
    scene,
    stats: {
      raw: msgs.length,
      kept: kept.length,
      noiseDropped,
      agreementsFolded,
      compressionPct: msgs.length ? Math.round((1 - kept.length / msgs.length) * 1000) / 10 : 0,
      threads: threads.length,
      citations: citedSet.size,
    },
    report: { tldr, decisions, actions, facts, openQuestions, citedIds: [...citedSet] },
    msgById: new Map(msgs.map(m => [m.msg_id, m])),
  };
}

function tokenizeBigrams(text) {
  const tokens = new Set();
  const lower = (text || "").toLowerCase();
  for (const w of lower.match(/[a-z0-9_\u0400-\u04ff]{2,}/g) || []) tokens.add(w);
  for (const run of (text || "").match(/[\u4e00-\u9fff]+/g) || []) {
    if (run.length === 1) tokens.add(run);
    else for (let i = 0; i < run.length - 1; i++) tokens.add(run.slice(i, i + 2));
  }
  return tokens;
}

function searchThreadsClient(threads, query) {
  const qToks = [...tokenizeBigrams(query)];
  const qLower = (query || "").toLowerCase().trim();
  if (!qLower) return [];
  const maxSal = Math.max(...threads.map(t => t.salience), 1);

  return threads
    .map(t => {
      const fullText = t.messages.map(m => `${m.sender} ${m.text} ${m.urls.join(" ")}`).join("\n");
      const tToks = tokenizeBigrams(fullText);
      let lexHits = 0;
      for (const qt of qToks) if (tToks.has(qt)) lexHits += 1;
      const exactBonus = fullText.toLowerCase().includes(qLower) ? 1.5 : 0;
      const lexScore = qToks.length ? lexHits / qToks.length : 0;
      const total = lexScore * 2.0 + exactBonus + (t.salience / maxSal) * 0.25;
      return { thread: t, score: Math.round(total * 1000) / 1000, lexHits };
    })
    .filter(x => x.lexHits > 0 || x.score > 0.35)
    .sort((a, b) => b.score - a.score)
    .slice(0, 4);
}

/* --- UI State & Rendering --- */
let DATASETS = [];
let currentLang = "en";
let currentChat = null;
let currentSampleQs = [];
let currentAnalysis = null;
let leftTab = "threads";
let rightTab = "report";
let qsTab = "cli";

function tr(k) { return (I18N[currentLang] && I18N[currentLang][k]) || I18N.en[k] || k; }

function applyI18n() {
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.getAttribute("data-i18n");
    if (I18N[currentLang] && I18N[currentLang][key]) {
      el.textContent = I18N[currentLang][key];
    }
  });
  document.querySelectorAll(".lang-btn").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.lang === currentLang);
  });
  if (typeof updateTgNavBadge === "function") updateTgNavBadge();
  if (currentAnalysis) renderAll();
}

function citeBadgesHtml(ids) {
  return (ids || []).slice(0, 4).map(id => `<button class="cite-btn" data-cite="${id}">#${id}</button>`).join("");
}

function renderStats(st) {
  document.getElementById("statsBar").innerHTML = `
    <span class="stat-pill">${tr("stat_raw")}: <strong>${st.raw}</strong></span>
    <span class="stat-pill">${tr("stat_kept")}: <strong>${st.kept}</strong></span>
    <span class="stat-pill good">${tr("stat_comp")}: <strong>${st.compressionPct}%</strong></span>
    <span class="stat-pill">${tr("stat_folded")}: <strong>+${st.agreementsFolded}</strong></span>
    <span class="stat-pill">${tr("stat_threads")}: <strong>${st.threads}</strong></span>
    <span class="stat-pill good">${tr("stat_cites")}: <strong>${st.citations} (100% verified)</strong></span>
  `;
}

function renderMsgRow(m) {
  const chips = [];
  if (m.is_pinned) chips.push(`<span class="chip chip-amber">📌 PINNED</span>`);
  if (m.sender_role === "admin" || m.sender_role === "owner") chips.push(`<span class="chip chip-indigo">Admin</span>`);
  if (m.reply_to) chips.push(`<span class="chip">↩ #${m.reply_to}</span>`);
  if (m.reactions > 0) chips.push(`<span class="chip chip-emerald">🔥 ${m.reactions}</span>`);
  if (m.agreements_folded > 0) chips.push(`<span class="chip chip-emerald">+${m.agreements_folded} agrees</span>`);
  if (m.status === "folded") chips.push(`<span class="chip">folded</span>`);
  if (m.status === "noise") chips.push(`<span class="chip chip-rose">noise filtered</span>`);
  return `
    <div class="msg-row ${m.status !== "kept" ? "noise" : ""}" data-msg-id="${m.msg_id}">
      <div class="msg-meta">
        <span class="msg-id">#${m.msg_id}</span>
        <span class="msg-sender">${escHtml(m.sender)}</span>
        <span>${escHtml(m.ts_str)}</span>
        ${chips.join(" ")}
      </div>
      <div>${escHtml(m.text)}</div>
    </div>
  `;
}

function renderLeftPane() {
  const pane = document.getElementById("leftPane");
  if (!currentAnalysis) return;
  if (leftTab === "raw") {
    pane.innerHTML = `<div class="thread-box">${currentAnalysis.rawMessages.map(renderMsgRow).join("")}</div>`;
    return;
  }
  pane.innerHTML = currentAnalysis.rankedThreads.map(t => `
    <div class="thread-box ${t.salience >= 5 ? "high" : ""}">
      <div class="thread-head">
        <span><strong>Thread #${t.thread_id}</strong> · ${t.messages.length} msg(s) · ${escHtml(t.messages[0].ts_str)}</span>
        <span class="salience-badge ${t.salience < 3 ? "low" : ""}">salience ${t.salience.toFixed(2)}</span>
      </div>
      ${t.messages.map(renderMsgRow).join("")}
    </div>
  `).join("");
}

function renderReportPane() {
  const pane = document.getElementById("reportPane");
  const r = currentAnalysis.report;
  const listOrNone = (items, renderFn) =>
    items.length ? `<ul class="report-list">${items.map(renderFn).join("")}</ul>` : `<p style="color:var(--muted);font-size:0.86rem">${tr("none_item")}</p>`;

  const evRows = r.citedIds.map(id => {
    const m = currentAnalysis.msgById.get(id);
    if (!m) return "";
    return `<li>${citeBadgesHtml([id])} <strong>${escHtml(m.sender)}</strong> (${escHtml(m.ts_str)}): ${escHtml(m.text.slice(0, 120))}</li>`;
  }).join("");

  pane.innerHTML = `
    <div class="report-sec"><h3>${tr("sec_tldr")}</h3>${listOrNone(r.tldr, x => `<li>${escHtml(x.text)}${citeBadgesHtml(x.ids)}</li>`)}</div>
    <div class="report-sec"><h3>${tr("sec_dec")}</h3>${listOrNone(r.decisions, x => `<li><strong>${escHtml(x.owner)}</strong>: ${escHtml(x.text)}${citeBadgesHtml(x.ids)}</li>`)}</div>
    <div class="report-sec"><h3>${tr("sec_act")}</h3>${listOrNone(r.actions, x => `<li>☐ <strong>${escHtml(x.owner)}</strong>${x.deadline ? ` <span class="chip chip-amber">${escHtml(x.deadline)}</span>` : ""}: ${escHtml(x.text)}${citeBadgesHtml(x.ids)}</li>`)}</div>
    <div class="report-sec"><h3>${tr("sec_facts")}</h3>${listOrNone(r.facts, x => `<li>${escHtml(x.text)}${citeBadgesHtml(x.ids)}</li>`)}</div>
    <div class="report-sec"><h3>${tr("sec_oq")}</h3>${listOrNone(r.openQuestions, x => `<li>${escHtml(x.text)}${citeBadgesHtml(x.ids)}</li>`)}</div>
    <div class="report-sec"><h3>${tr("sec_ev")}</h3><ul class="report-list">${evRows}</ul></div>
  `;
}

function renderSampleQuestions() {
  const box = document.getElementById("sampleQuestions");
  box.innerHTML = (currentSampleQs || []).map(q => `<button class="sample-q-btn">${escHtml(q)}</button>`).join("");
  box.querySelectorAll(".sample-q-btn").forEach(b => {
    b.addEventListener("click", () => {
      document.getElementById("qaInput").value = b.textContent;
      runQA();
    });
  });
}

function runQA() {
  const q = document.getElementById("qaInput").value.trim();
  const out = document.getElementById("qaResults");
  if (!q || !currentAnalysis) return;
  const hits = searchThreadsClient(currentAnalysis.threads, q);
  if (!hits.length) {
    out.innerHTML = `<p style="color:var(--muted)">No matching threads found for "${escHtml(q)}".</p>`;
    return;
  }
  out.innerHTML = hits.map(h => `
    <div class="qa-hit">
      <div class="qa-hit-head">
        <span><strong>Thread #${h.thread.thread_id}</strong> · score ${h.score} · salience ${h.thread.salience.toFixed(2)}</span>
        <span>${citeBadgesHtml(h.thread.messages.map(m => m.msg_id))}</span>
      </div>
      ${h.thread.messages.slice(0, 4).map(m => `<div style="font-size:0.86rem;margin-top:4px"><strong>${escHtml(m.sender)}</strong>: ${escHtml(m.text)} ${citeBadgesHtml([m.msg_id])}</div>`).join("")}
    </div>
  `).join("");
}

function highlightSourceMsg(msgId) {
  const pane = document.getElementById("leftPane");
  pane.querySelectorAll(".msg-row.highlight").forEach(el => el.classList.remove("highlight"));
  let target = pane.querySelector(`.msg-row[data-msg-id="${msgId}"]`);
  if (!target && leftTab !== "raw") {
    leftTab = "raw";
    document.querySelectorAll("[data-left-tab]").forEach(b => b.classList.toggle("active", b.dataset.leftTab === "raw"));
    renderLeftPane();
    target = pane.querySelector(`.msg-row[data-msg-id="${msgId}"]`);
  }
  if (target) {
    target.classList.add("highlight");
    target.scrollIntoView({ behavior: "smooth", block: "center" });
  }
}

function renderAll() {
  document.getElementById("sceneBadge").textContent = `scene: ${currentAnalysis.scene}`;
  renderStats(currentAnalysis.stats);
  renderLeftPane();
  renderReportPane();
  renderSampleQuestions();
}

function runCurrent() {
  if (!currentChat) return;
  const focus = document.getElementById("focusInput").value || "";
  currentAnalysis = runPipeline(currentChat.messages, focus);
  renderAll();
  if (currentSampleQs.length) {
    document.getElementById("qaInput").value = currentSampleQs[0];
    runQA();
  }
}

function exportMarkdown() {
  if (!currentAnalysis || !currentChat) return;
  const r = currentAnalysis.report;
  const lines = [
    `# ChatAnalyser Report: ${currentChat.name}`,
    "",
    `> Scene: ${currentAnalysis.scene} | Raw: ${currentAnalysis.stats.raw} -> Signal: ${currentAnalysis.stats.kept} (${currentAnalysis.stats.compressionPct}% noise compressed)`,
    "",
    "## TL;DR",
    ...r.tldr.map(x => `- ${x.text} (#${x.ids.join(", #")})`),
    "",
    "## Key Decisions",
    ...r.decisions.map(x => `- **${x.owner}**: ${x.text} (#${x.ids.join(", #")})`),
    "",
    "## Action Items",
    ...r.actions.map(x => `- [ ] **${x.owner}**${x.deadline ? ` (${x.deadline})` : ""}: ${x.text} (#${x.ids.join(", #")})`),
  ];
  const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "chatanalyser-report.md";
  a.click();
}

async function init() {
  // Wire quick-start tabs
  document.getElementById("qsCode").textContent = QS_SNIPPETS[qsTab];
  document.querySelectorAll("[data-qs]").forEach(btn => {
    btn.addEventListener("click", () => {
      qsTab = btn.dataset.qs;
      document.querySelectorAll("[data-qs]").forEach(b => b.classList.toggle("active", b === btn));
      document.getElementById("qsCode").textContent = QS_SNIPPETS[qsTab];
    });
  });
  document.getElementById("btnCopyCode").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(QS_SNIPPETS[qsTab]);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = QS_SNIPPETS[qsTab];
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    const b = document.getElementById("btnCopyCode");
    b.textContent = tr("copied");
    setTimeout(() => (b.textContent = tr("btn_copy")), 1500);
  });

  // Language switcher
  document.querySelectorAll(".lang-btn").forEach(btn => {
    btn.addEventListener("click", () => { currentLang = btn.dataset.lang; applyI18n(); });
  });

  // Panel tabs
  document.querySelectorAll("[data-left-tab]").forEach(btn => {
    btn.addEventListener("click", () => {
      leftTab = btn.dataset.leftTab;
      document.querySelectorAll("[data-left-tab]").forEach(b => b.classList.toggle("active", b === btn));
      renderLeftPane();
    });
  });
  document.querySelectorAll("[data-right-tab]").forEach(btn => {
    btn.addEventListener("click", () => {
      rightTab = btn.dataset.rightTab;
      document.querySelectorAll("[data-right-tab]").forEach(b => b.classList.toggle("active", b === btn));
      document.getElementById("reportPane").classList.toggle("hidden", rightTab !== "report");
      document.getElementById("qaPane").classList.toggle("hidden", rightTab !== "qa");
    });
  });

  // Citation click delegation
  document.body.addEventListener("click", e => {
    const btn = e.target.closest(".cite-btn");
    if (btn) highlightSourceMsg(btn.dataset.cite);
  });

  document.getElementById("btnRun").addEventListener("click", runCurrent);
  document.getElementById("btnExportMd").addEventListener("click", exportMarkdown);
  document.getElementById("btnAsk").addEventListener("click", runQA);
  document.getElementById("qaInput").addEventListener("keydown", e => { if (e.key === "Enter") runQA(); });

  // Local file upload
  document.getElementById("fileInput").addEventListener("change", async e => {
    const file = e.target.files[0];
    if (!file) return;
    const raw = await file.text();
    document.getElementById("fileLabel").textContent = `📄 ${file.name}`;
    try {
      if (file.name.toLowerCase().endsWith(".json")) {
        currentChat = parseTelegramJson(JSON.parse(raw));
      } else {
        currentChat = parsePlainText(raw, file.name);
      }
      currentSampleQs = [];
      document.querySelectorAll(".ds-btn").forEach(b => b.classList.remove("active"));
      runCurrent();
    } catch (err) {
      alert("Failed to parse file: " + err.message);
    }
  });

  // Load demo bundle
  const resp = await fetch("demo-data.json");
  DATASETS = await resp.json();
  const tabsEl = document.getElementById("datasetTabs");
  DATASETS.forEach((ds, idx) => {
    const b = document.createElement("button");
    b.className = "ds-btn" + (idx === 0 ? " active" : "");
    b.textContent = DS_LABELS[ds.id] || ds.chat.name;
    b.addEventListener("click", () => {
      tabsEl.querySelectorAll(".ds-btn").forEach(x => x.classList.remove("active"));
      b.classList.add("active");
      currentChat = parseTelegramJson(ds.chat);
      currentSampleQs = ds.sample_questions || [];
      document.getElementById("fileLabel").textContent = tr("btn_upload");
      runCurrent();
    });
    tabsEl.appendChild(b);
  });

  if (DATASETS.length) {
    currentChat = parseTelegramJson(DATASETS[0].chat);
    currentSampleQs = DATASETS[0].sample_questions || [];
    runCurrent();
  }

  initTelegramUI();
}

/* --- Browser-Native Telegram Live Login & Group Fetch Controller --- */
const TG_STORE_KEYS = {
  apiId: "ca_tg_api_id",
  apiHash: "ca_tg_api_hash",
  session: "ca_tg_session",
};

let tgBridgePromise = null;
let tgDialogs = [];
let tgCurrentUser = null;
let lastFetchedTgJson = null;
let pendingCodeResolver = null;
let pending2faResolver = null;

function loadTgBridge() {
  if (typeof window !== "undefined" && window.ChatAnalyserTG) {
    return Promise.resolve(window.ChatAnalyserTG);
  }
  if (tgBridgePromise) return tgBridgePromise;
  tgBridgePromise = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "tg-bridge.js";
    s.async = true;
    s.onload = () => {
      if (window.ChatAnalyserTG) resolve(window.ChatAnalyserTG);
      else {
        tgBridgePromise = null;
        reject(new Error("Telegram browser SDK failed to initialize."));
      }
    };
    s.onerror = () => {
      tgBridgePromise = null;
      reject(new Error("Failed to load tg-bridge.js."));
    };
    document.head.appendChild(s);
  });
  return tgBridgePromise;
}

function setTgStatus(elId, msg, type = "") {
  const el = document.getElementById(elId);
  if (!el) return;
  if (!msg) {
    el.classList.add("hidden");
    el.textContent = "";
    return;
  }
  el.textContent = msg;
  el.className = "tg-status-msg" + (type ? ` ${type}` : "");
}

function updateTgNavBadge() {
  const navBtn = document.getElementById("navTgBtn");
  const badge = document.getElementById("tgConnBadge");
  if (tgCurrentUser) {
    const label = tgCurrentUser.username ? `@${tgCurrentUser.username}` : tgCurrentUser.name;
    navBtn.textContent = `🟢 ${label}`;
    navBtn.classList.add("connected");
    badge.textContent = `${tr("tg_status_connected")}: ${label}`;
    badge.className = "chip chip-emerald";
  } else {
    navBtn.textContent = tr("nav_tg_login");
    navBtn.classList.remove("connected");
    badge.textContent = tr("tg_status_disconnected");
    badge.className = "chip";
  }
}

function saveTgPrefs(apiId, apiHash, sessionString) {
  const remember = document.getElementById("tgRemember").checked;
  if (!remember) return;
  try {
    if (apiId) localStorage.setItem(TG_STORE_KEYS.apiId, String(apiId));
    if (apiHash) localStorage.setItem(TG_STORE_KEYS.apiHash, String(apiHash));
    if (sessionString != null) localStorage.setItem(TG_STORE_KEYS.session, String(sessionString));
  } catch {}
}

function clearTgStorage() {
  try {
    localStorage.removeItem(TG_STORE_KEYS.apiId);
    localStorage.removeItem(TG_STORE_KEYS.apiHash);
    localStorage.removeItem(TG_STORE_KEYS.session);
  } catch {}
}

function cancelPendingResolvers() {
  if (pendingCodeResolver) {
    pendingCodeResolver.reject(new Error("AUTH_USER_CANCEL"));
    pendingCodeResolver = null;
  }
  if (pending2faResolver) {
    pending2faResolver.reject(new Error("AUTH_USER_CANCEL"));
    pending2faResolver = null;
  }
  document.getElementById("tgCodeRow").classList.add("hidden");
  document.getElementById("tg2faRow").classList.add("hidden");
}

function readTgCreds() {
  const apiId = Number((document.getElementById("tgApiId").value || "").trim());
  const apiHash = (document.getElementById("tgApiHash").value || "").trim();
  if (!Number.isInteger(apiId) || apiId <= 0 || apiHash.length < 16) {
    setTgStatus("tgAuthStatus", tr("tg_err_creds"), "err");
    return null;
  }
  return { apiId, apiHash };
}

function waitForInlineCode(isViaApp) {
  setTgStatus("tgAuthStatus", isViaApp ? tr("tg_code_sent_app") : tr("tg_code_sent_sms"), "ok");
  const row = document.getElementById("tgCodeRow");
  const inp = document.getElementById("tgCodeInput");
  row.classList.remove("hidden");
  inp.value = "";
  inp.focus();
  return new Promise((resolve, reject) => {
    pendingCodeResolver = { resolve, reject };
  });
}

function waitForInline2FA(hint) {
  const row = document.getElementById("tg2faRow");
  const hintEl = document.getElementById("tg2faHint");
  const inp = document.getElementById("tg2faInput");
  hintEl.textContent = hint ? `${tr("tg_2fa_needed")} (hint: ${hint})` : tr("tg_2fa_needed");
  row.classList.remove("hidden");
  inp.value = "";
  inp.focus();
  return new Promise((resolve, reject) => {
    pending2faResolver = { resolve, reject };
  });
}

function renderTgDialogOptions(filterText = "") {
  const sel = document.getElementById("tgChatSelect");
  const q = (filterText || "").trim().toLowerCase();
  const filtered = tgDialogs.filter(d => !q || d.title.toLowerCase().includes(q));
  const kindIcon = k => (k === "group" ? "👥" : k === "channel" ? "📢" : "💬");
  sel.innerHTML = filtered
    .map(d => `<option value="${escHtml(d.id)}">${kindIcon(d.kind)} ${escHtml(d.title)}</option>`)
    .join("");
  if (sel.options.length > 0) sel.selectedIndex = 0;
}

async function onTgLoggedIn(user, sessionString, apiId, apiHash) {
  tgCurrentUser = user;
  saveTgPrefs(apiId, apiHash, sessionString);
  cancelPendingResolvers();
  document.getElementById("tgQrBox").classList.add("hidden");
  document.getElementById("btnTgQrCancel").classList.add("hidden");
  document.getElementById("tgAuthView").classList.add("hidden");
  document.getElementById("tgConnectedView").classList.remove("hidden");
  document.getElementById("tgUserDisplay").textContent =
    user.username ? `${user.name} (@${user.username})` : user.name;
  updateTgNavBadge();
  await refreshTgChats();
}

async function refreshTgChats() {
  setTgStatus("tgFetchStatus", tr("tg_loading_chats"));
  try {
    const bridge = await loadTgBridge();
    tgDialogs = await bridge.listDialogs(120);
    renderTgDialogOptions(document.getElementById("tgChatSearch").value);
    setTgStatus("tgFetchStatus", tr("tg_chats_loaded").replace("{n}", String(tgDialogs.length)), "ok");
  } catch (err) {
    setTgStatus("tgFetchStatus", `❌ ${err.message || err}`, "err");
  }
}

function openTgPanel() {
  const panel = document.getElementById("tgPanel");
  panel.classList.remove("hidden");
  panel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function initTelegramUI() {
  // Restore saved API ID/Hash and session button visibility
  try {
    const savedId = localStorage.getItem(TG_STORE_KEYS.apiId) || "";
    const savedHash = localStorage.getItem(TG_STORE_KEYS.apiHash) || "";
    const savedSess = localStorage.getItem(TG_STORE_KEYS.session) || "";
    if (savedId) document.getElementById("tgApiId").value = savedId;
    if (savedHash) document.getElementById("tgApiHash").value = savedHash;
    if (savedId && savedHash && savedSess) {
      document.getElementById("btnTgResume").classList.remove("hidden");
    }
  } catch {}

  // Open / close panel triggers
  document.getElementById("navTgBtn").addEventListener("click", openTgPanel);
  document.getElementById("heroTgBtn").addEventListener("click", openTgPanel);
  document.getElementById("pgTgBtn").addEventListener("click", openTgPanel);
  document.getElementById("btnTgClose").addEventListener("click", () => {
    document.getElementById("tgPanel").classList.add("hidden");
  });

  // Switch QR vs Phone login tabs
  document.querySelectorAll("[data-tg-method]").forEach(btn => {
    btn.addEventListener("click", () => {
      const m = btn.dataset.tgMethod;
      document.querySelectorAll("[data-tg-method]").forEach(b => b.classList.toggle("active", b === btn));
      document.getElementById("tgQrPane").classList.toggle("hidden", m !== "qr");
      document.getElementById("tgPhonePane").classList.toggle("hidden", m !== "phone");
    });
  });

  // Clear localStorage
  document.getElementById("btnTgClearStorage").addEventListener("click", () => {
    clearTgStorage();
    document.getElementById("tgApiId").value = "";
    document.getElementById("tgApiHash").value = "";
    document.getElementById("btnTgResume").classList.add("hidden");
    setTgStatus("tgAuthStatus", tr("tg_cleared"), "ok");
  });

  // Inline code & 2FA submission handlers
  const submitCode = () => {
    const val = (document.getElementById("tgCodeInput").value || "").trim();
    if (!val || !pendingCodeResolver) return;
    const r = pendingCodeResolver;
    pendingCodeResolver = null;
    document.getElementById("tgCodeRow").classList.add("hidden");
    r.resolve(val);
  };
  document.getElementById("btnTgCodeSubmit").addEventListener("click", submitCode);
  document.getElementById("tgCodeInput").addEventListener("keydown", e => { if (e.key === "Enter") submitCode(); });

  const submit2fa = () => {
    const val = (document.getElementById("tg2faInput").value || "").trim();
    if (!val || !pending2faResolver) return;
    const r = pending2faResolver;
    pending2faResolver = null;
    document.getElementById("tg2faRow").classList.add("hidden");
    r.resolve(val);
  };
  document.getElementById("btnTg2faSubmit").addEventListener("click", submit2fa);
  document.getElementById("tg2faInput").addEventListener("keydown", e => { if (e.key === "Enter") submit2fa(); });

  // Restore Saved Session
  document.getElementById("btnTgResume").addEventListener("click", async () => {
    const creds = readTgCreds();
    if (!creds) return;
    const savedSess = localStorage.getItem(TG_STORE_KEYS.session) || "";
    if (!savedSess) return;
    setTgStatus("tgAuthStatus", tr("tg_loading_sdk"));
    try {
      const bridge = await loadTgBridge();
      setTgStatus("tgAuthStatus", tr("tg_connecting"));
      const res = await bridge.restoreSession(creds.apiId, creds.apiHash, savedSess);
      if (res.authorized) {
        await onTgLoggedIn(res.user, res.sessionString, creds.apiId, creds.apiHash);
      } else {
        localStorage.removeItem(TG_STORE_KEYS.session);
        document.getElementById("btnTgResume").classList.add("hidden");
        setTgStatus("tgAuthStatus", "Saved session expired. Please scan QR or log in again.", "err");
      }
    } catch (err) {
      setTgStatus("tgAuthStatus", `❌ ${err.message || err} — ${tr("tg_err_net")}`, "err");
    }
  });

  // QR Code Login
  document.getElementById("btnTgQrStart").addEventListener("click", async () => {
    const creds = readTgCreds();
    if (!creds) return;
    saveTgPrefs(creds.apiId, creds.apiHash, null);
    cancelPendingResolvers();

    const btnStart = document.getElementById("btnTgQrStart");
    const btnCancel = document.getElementById("btnTgQrCancel");
    btnStart.disabled = true;
    btnCancel.classList.remove("hidden");
    setTgStatus("tgAuthStatus", tr("tg_loading_sdk"));

    try {
      const bridge = await loadTgBridge();
      setTgStatus("tgAuthStatus", tr("tg_connecting"));
      const res = await bridge.loginWithQr(creds.apiId, creds.apiHash, {
        onQr: ({ dataUrl, url, expires }) => {
          document.getElementById("tgQrImg").src = dataUrl;
          document.getElementById("tgQrBox").classList.remove("hidden");
          const expStr = expires ? new Date(expires * 1000).toLocaleTimeString() : "";
          document.getElementById("tgQrMeta").textContent = expStr ? `Token refresh at ${expStr}` : "";
          const deep = document.getElementById("tgQrDeepLink");
          deep.href = url;
          deep.classList.remove("hidden");
          setTgStatus("tgAuthStatus", tr("tg_qr_ready"), "ok");
        },
        onPassword: (hint) => waitForInline2FA(hint),
        onStatus: (state, detail) => {
          if (state === "error" && detail) setTgStatus("tgAuthStatus", `⚠️ ${detail}`, "err");
        },
      });
      await onTgLoggedIn(res.user, res.sessionString, creds.apiId, creds.apiHash);
    } catch (err) {
      if (err && (err.name === "AbortError" || String(err.message).includes("AUTH_USER_CANCEL"))) {
        setTgStatus("tgAuthStatus", "Login cancelled.");
      } else {
        setTgStatus("tgAuthStatus", `❌ ${err.message || err} — ${tr("tg_err_net")}`, "err");
      }
      document.getElementById("tgQrBox").classList.add("hidden");
    } finally {
      btnStart.disabled = false;
      btnCancel.classList.add("hidden");
    }
  });

  document.getElementById("btnTgQrCancel").addEventListener("click", () => {
    cancelPendingResolvers();
    if (window.ChatAnalyserTG) window.ChatAnalyserTG.cancelPendingAuth();
    document.getElementById("tgQrBox").classList.add("hidden");
    document.getElementById("btnTgQrCancel").classList.add("hidden");
  });

  // Phone + Code Login
  document.getElementById("btnTgPhoneStart").addEventListener("click", async () => {
    const creds = readTgCreds();
    if (!creds) return;
    const phone = (document.getElementById("tgPhoneInput").value || "").trim();
    if (phone.length < 6) {
      setTgStatus("tgAuthStatus", tr("tg_err_phone"), "err");
      return;
    }
    saveTgPrefs(creds.apiId, creds.apiHash, null);
    cancelPendingResolvers();

    const btn = document.getElementById("btnTgPhoneStart");
    btn.disabled = true;
    setTgStatus("tgAuthStatus", tr("tg_loading_sdk"));

    try {
      const bridge = await loadTgBridge();
      setTgStatus("tgAuthStatus", tr("tg_connecting"));
      const res = await bridge.loginWithPhone(creds.apiId, creds.apiHash, {
        phoneNumber: phone,
        onCode: (isViaApp) => waitForInlineCode(isViaApp),
        onPassword: (hint) => waitForInline2FA(hint),
        onStatus: (state, detail) => {
          if (state === "error" && detail) setTgStatus("tgAuthStatus", `⚠️ ${detail}`, "err");
        },
      });
      await onTgLoggedIn(res.user, res.sessionString, creds.apiId, creds.apiHash);
    } catch (err) {
      if (String(err?.message || err).includes("AUTH_USER_CANCEL")) {
        setTgStatus("tgAuthStatus", "Login cancelled.");
      } else {
        setTgStatus("tgAuthStatus", `❌ ${err.message || err} — ${tr("tg_err_net")}`, "err");
      }
    } finally {
      btn.disabled = false;
    }
  });

  // Connected view controls
  document.getElementById("tgChatSearch").addEventListener("input", e => {
    renderTgDialogOptions(e.target.value);
  });

  document.getElementById("btnTgRefreshChats").addEventListener("click", refreshTgChats);

  document.getElementById("btnTgFetchAnalyze").addEventListener("click", async () => {
    const sel = document.getElementById("tgChatSelect");
    const chatId = sel.value;
    if (!chatId) return;
    const limit = Number(document.getElementById("tgFetchLimit").value) || 200;
    const daysBack = Number(document.getElementById("tgFetchDays").value) || 0;
    const btn = document.getElementById("btnTgFetchAnalyze");
    btn.disabled = true;
    setTgStatus("tgFetchStatus", tr("tg_fetching").replace("{cur}", "0").replace("{max}", String(limit)));

    try {
      const bridge = await loadTgBridge();
      const rawJson = await bridge.fetchChatMessages(chatId, {
        limit,
        daysBack,
        onProgress: (cur, max) => {
          setTgStatus("tgFetchStatus", tr("tg_fetching").replace("{cur}", String(cur)).replace("{max}", String(max)));
        },
      });
      if (!rawJson.messages || !rawJson.messages.length) {
        setTgStatus("tgFetchStatus", tr("tg_fetch_empty"), "err");
        return;
      }
      lastFetchedTgJson = rawJson;
      document.getElementById("btnTgDownloadJson").classList.remove("hidden");
      currentChat = parseTelegramJson(rawJson);
      currentSampleQs = [];
      document.querySelectorAll(".ds-btn").forEach(b => b.classList.remove("active"));
      document.getElementById("fileLabel").textContent = `📱 ${rawJson.name} (${rawJson.messages.length})`;
      runCurrent();
      setTgStatus(
        "tgFetchStatus",
        tr("tg_fetch_done").replace("{n}", String(rawJson.messages.length)).replace("{name}", rawJson.name),
        "ok"
      );
      document.getElementById("statsBar").scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (err) {
      setTgStatus("tgFetchStatus", `❌ ${err.message || err}`, "err");
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("btnTgDownloadJson").addEventListener("click", () => {
    if (!lastFetchedTgJson) return;
    const blob = new Blob([JSON.stringify(lastFetchedTgJson, null, 2)], { type: "application/json;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    const safeName = (lastFetchedTgJson.name || "telegram-chat").replace(/[^\w\u4e00-\u9fff-]+/g, "_").slice(0, 40);
    a.download = `${safeName}-result.json`;
    a.click();
  });

  document.getElementById("btnTgLogout").addEventListener("click", async () => {
    try {
      if (window.ChatAnalyserTG) await window.ChatAnalyserTG.logout();
    } catch {}
    clearTgStorage();
    tgCurrentUser = null;
    tgDialogs = [];
    lastFetchedTgJson = null;
    document.getElementById("tgConnectedView").classList.add("hidden");
    document.getElementById("tgAuthView").classList.remove("hidden");
    document.getElementById("btnTgResume").classList.add("hidden");
    document.getElementById("btnTgDownloadJson").classList.add("hidden");
    updateTgNavBadge();
    setTgStatus("tgAuthStatus", tr("tg_logged_out"), "ok");
  });
}

document.addEventListener("DOMContentLoaded", init);
