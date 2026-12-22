"""
Modern Gradio Web UI for ChatAnalyser v2.
Supports:
- Tab 1 (Zero-Risk): Upload Telegram Desktop `result.json` or plain `.txt` chat log
- Tab 2 (Optional Live): Telethon QR Login with rich metadata capture
- Scene selector (auto / work / study / ops / community) + Focus keywords + Offline extractive mode
- Hybrid FTS5+Vector RAG Q&A with verified `[#msg_id]` citations
- User 👍/👎 Feedback -> SQLite Adaptive Lessons Memory
"""
from __future__ import annotations

import uuid
from typing import Optional

from .analyzer import ChatAnalyzer
from .config import load_settings
from .i18n import tr
from .parsers import parse_chat_file
from .telegram_live import TelegramLiveManager, TelegramLiveUnavailable


def build_app(env_path: Optional[str] = None):
    try:
        import gradio as gr
    except ImportError as e:
        raise RuntimeError("Gradio is required for Web UI. Run: pip install gradio") from e

    settings = load_settings(env_path)
    settings.ensure_dirs()
    analyzer = ChatAnalyzer(settings=settings)
    tg_live = TelegramLiveManager(settings=settings)

    def handle_upload_analyze(file_obj, lang, scene, focus, force_offline, state_chat):
        if file_obj is None:
            return tr(lang, "err_no_file"), state_chat
        fpath = file_obj.name if hasattr(file_obj, "name") else str(file_obj)
        chat_id, chat_name, msgs = parse_chat_file(fpath, redact_pii=settings.redact_pii)
        report = analyzer.summarize(
            chat_id,
            chat_name,
            msgs,
            language=lang,
            scene=scene,
            focus=focus or "",
            force_extractive=bool(force_offline),
            build_embeddings=not bool(force_offline),
        )
        new_state = {"chat_id": chat_id, "chat_name": chat_name, "scene": report.scene}
        return report.markdown, new_state

    def handle_ask(question, lang, force_offline, state_chat):
        if not state_chat or not state_chat.get("chat_id"):
            return tr(lang, "err_no_chat")
        if not (question or "").strip():
            return ""
        report = analyzer.ask(
            int(state_chat["chat_id"]),
            state_chat.get("chat_name", "Chat"),
            question.strip(),
            language=lang,
            force_extractive=bool(force_offline),
        )
        return report.markdown

    def handle_feedback(helpful: bool, note: str, lang: str, state_chat):
        if not state_chat or not state_chat.get("chat_id"):
            return tr(lang, "err_no_chat")
        analyzer.record_feedback(
            chat_id=int(state_chat["chat_id"]),
            scene=state_chat.get("scene", "auto"),
            user_request="web_summary",
            insight="User rated summary helpful" if helpful else "User reported missed key point",
            improvement=(note or "").strip(),
            helpful=helpful,
        )
        return tr(lang, "feedback_saved")

    async def handle_live_qr(session_id):
        sid = session_id or str(uuid.uuid4())
        try:
            import qrcode
            from telethon import errors as tg_errors

            client = tg_live.get_client(sid)
            if not client.is_connected():
                await client.connect()
            if await client.is_user_authorized():
                dialogs = await client.get_dialogs(limit=50)
                choices = [f"{d.name or 'Unnamed'} | {d.id}" for d in dialogs if hasattr(d, "id")]
                return "✅ Logged in to Telegram!", None, gr.update(visible=False), gr.update(choices=choices), sid
            qr_login = await client.qr_login()
            tg_live.qr_states[sid] = qr_login
            img = qrcode.make(qr_login.url).get_image()
            try:
                await qr_login.wait(timeout=3)
                dialogs = await client.get_dialogs(limit=50)
                choices = [f"{d.name or 'Unnamed'} | {d.id}" for d in dialogs if hasattr(d, "id")]
                return "✅ Logged in to Telegram!", None, gr.update(visible=False), gr.update(choices=choices), sid
            except tg_errors.SessionPasswordNeededError:
                return "🔐 2FA password required. Enter your Telegram cloud password below.", None, gr.update(visible=True), gr.update(), sid
            except Exception:
                return "📱 Scan the QR code in Telegram (Settings → Devices → Link Desktop Device), then click 'Generate QR / Refresh Chats'.", img, gr.update(visible=False), gr.update(), sid
        except TelegramLiveUnavailable as e:
            return f"ℹ️ {e}", None, gr.update(visible=False), gr.update(), sid
        except Exception as e:
            return f"❌ Error: {e}", None, gr.update(visible=False), gr.update(), sid

    async def handle_live_2fa(session_id, password):
        if not (password or "").strip():
            return "Please enter your 2FA password.", gr.update(visible=True), gr.update()
        try:
            client = tg_live.get_client(session_id)
            if not client.is_connected():
                await client.connect()
            await client.sign_in(password=password.strip())
            dialogs = await client.get_dialogs(limit=50)
            choices = [f"{d.name or 'Unnamed'} | {d.id}" for d in dialogs if hasattr(d, "id")]
            return "✅ 2FA verified & logged in!", gr.update(visible=False), gr.update(choices=choices)
        except Exception as e:
            return f"❌ 2FA login failed: {e}", gr.update(visible=True), gr.update()

    async def handle_live_logout(session_id):
        try:
            client = tg_live.active_clients.get(session_id)
            if client:
                if not client.is_connected():
                    await client.connect()
                if await client.is_user_authorized():
                    await client.log_out()
            await tg_live.cleanup_session(session_id)
            return "✅ Logged out and session cleaned.", None, gr.update(visible=False), gr.update(choices=[], value=None)
        except Exception as e:
            return f"❌ Logout error: {e}", None, gr.update(visible=False), gr.update()

    async def handle_live_analyze(session_id, chat_choice, limit, use_dates, start_date, end_date, lang, scene, focus, force_offline, state_chat):
        if not chat_choice:
            return "Please select a Telegram chat first.", state_chat
        try:
            from datetime import datetime as _dt
            start_dt = end_dt = None
            if use_dates and start_date and end_date:
                start_dt = _dt.strptime(start_date.strip(), "%Y-%m-%d")
                end_dt = _dt.strptime(end_date.strip(), "%Y-%m-%d").replace(hour=23, minute=59, second=59)
                if start_dt > end_dt:
                    return "❌ End date must be on or after start date.", state_chat
            chat_id = int(chat_choice.split("|")[-1].strip())
            chat_name, msgs = await tg_live.fetch_rich_messages(
                session_id,
                chat_id,
                limit=int(limit),
                start_dt=start_dt,
                end_dt=end_dt,
                redact_pii=settings.redact_pii,
            )
            report = analyzer.summarize(
                chat_id,
                chat_name,
                msgs,
                language=lang,
                scene=scene,
                focus=focus or "",
                force_extractive=bool(force_offline),
                build_embeddings=not bool(force_offline),
            )
            return report.markdown, {"chat_id": chat_id, "chat_name": chat_name, "scene": report.scene}
        except Exception as e:
            return f"❌ Error: {e}", state_chat

    default_lang = settings.default_lang if settings.default_lang in ("en", "zh", "ru") else "en"

    with gr.Blocks(title="ChatAnalyser v2") as demo:
        state_chat = gr.State(value={})
        state_sid = gr.State(value=str(uuid.uuid4()))

        with gr.Row():
            gr.Markdown(tr(default_lang, "title") + "\n\n" + tr(default_lang, "subtitle"))
            lang_dd = gr.Dropdown(
                choices=[("English", "en"), ("简体中文", "zh"), ("Русский", "ru")],
                value=default_lang,
                label="Language / 语言",
                scale=0,
            )

        with gr.Row():
            scene_dd = gr.Dropdown(
                choices=[
                    ("Auto-Detect / 自动识别", "auto"),
                    ("Work & Engineering / 工作研发", "work"),
                    ("Study & Courses / 课程考试", "study"),
                    ("Ops & Incidents / 运维故障", "ops"),
                    ("Community & Group / 社群通知", "community"),
                ],
                value="auto",
                label="Analysis Perspective / 分析视角",
            )
            focus_tb = gr.Textbox(label="Focus Keywords / 关注重点 (optional)", placeholder="e.g. deadline, migration, exam room...")
            offline_cb = gr.Checkbox(label="Fast Offline Extractive Mode / 极速离线抽取", value=not analyzer.llm.is_llm_available)

        with gr.Tabs():
            with gr.Tab("📁 Offline Export (result.json / .txt)"):
                file_in = gr.File(label="Upload Telegram Desktop result.json or chat .txt", file_types=[".json", ".txt"])
                btn_analyze = gr.Button("🚀 Analyze Key Points", variant="primary")

            with gr.Tab("📱 Live Telegram (Optional QR Login)"):
                live_status = gr.Textbox(label="Telegram Connection Status", interactive=False)
                with gr.Row():
                    btn_qr = gr.Button("Generate QR / Refresh Chats")
                    btn_logout = gr.Button("Logout")
                with gr.Row(visible=False) as pwd_row:
                    pwd_in = gr.Textbox(label="Telegram 2FA Password", type="password")
                    btn_pwd = gr.Button("Submit 2FA")
                with gr.Row():
                    live_chat_dd = gr.Dropdown(choices=[], label="Select Telegram Chat")
                    live_limit = gr.Slider(50, 1000, value=300, step=50, label="Messages to Fetch")
                with gr.Row():
                    use_dates_cb = gr.Checkbox(label="Filter by Date Range", value=False)
                    start_date_tb = gr.Textbox(label="Start Date (YYYY-MM-DD)", placeholder="2026-04-01")
                    end_date_tb = gr.Textbox(label="End Date (YYYY-MM-DD)", placeholder="2026-04-15")
                qr_img = gr.Image(label="QR Code", height=240)
                btn_live_analyze = gr.Button("🚀 Fetch & Analyze Live Chat", variant="primary")

        report_md = gr.Markdown(label="Intelligence Report")

        with gr.Row():
            fb_note = gr.Textbox(label="Adaptive Feedback Note (optional)", placeholder="What should the analyzer pay more attention to next time?")
            btn_like = gr.Button("👍 Helpful")
            btn_dislike = gr.Button("👎 Missed Key Point")
        fb_status = gr.Markdown()

        gr.Markdown("---")
        gr.Markdown("### 🔍 Grounded Hybrid-RAG Q&A (FTS5 + Vector + Verified Citations)")
        with gr.Row():
            qa_in = gr.Textbox(label="Ask anything about this chat", placeholder="Who owns the deployment? When is the exam?", scale=4)
            btn_ask = gr.Button("🔍 Ask", variant="primary", scale=1)
        qa_md = gr.Markdown()

        btn_analyze.click(
            handle_upload_analyze,
            inputs=[file_in, lang_dd, scene_dd, focus_tb, offline_cb, state_chat],
            outputs=[report_md, state_chat],
        )
        btn_qr.click(handle_live_qr, inputs=[state_sid], outputs=[live_status, qr_img, pwd_row, live_chat_dd, state_sid])
        btn_pwd.click(handle_live_2fa, inputs=[state_sid, pwd_in], outputs=[live_status, pwd_row, live_chat_dd])
        btn_logout.click(handle_live_logout, inputs=[state_sid], outputs=[live_status, qr_img, pwd_row, live_chat_dd])
        btn_live_analyze.click(
            handle_live_analyze,
            inputs=[state_sid, live_chat_dd, live_limit, use_dates_cb, start_date_tb, end_date_tb, lang_dd, scene_dd, focus_tb, offline_cb, state_chat],
            outputs=[report_md, state_chat],
        )
        btn_ask.click(handle_ask, inputs=[qa_in, lang_dd, offline_cb, state_chat], outputs=[qa_md])
        qa_in.submit(handle_ask, inputs=[qa_in, lang_dd, offline_cb, state_chat], outputs=[qa_md])
        btn_like.click(lambda n, l, s: handle_feedback(True, n, l, s), inputs=[fb_note, lang_dd, state_chat], outputs=[fb_status])
        btn_dislike.click(lambda n, l, s: handle_feedback(False, n, l, s), inputs=[fb_note, lang_dd, state_chat], outputs=[fb_status])

    return demo, settings


def launch_web(host: Optional[str] = None, port: Optional[int] = None, env_path: Optional[str] = None) -> None:
    demo, settings = build_app(env_path=env_path)
    demo.queue(default_concurrency_limit=10).launch(
        server_name=host or settings.web_host,
        server_port=port or settings.web_port,
    )
