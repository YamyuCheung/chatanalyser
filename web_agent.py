"""
Telegram 聊天分析工具 - Web界面

基于Agent架构的智能聊天分析工具
支持多语言（中文、英语、俄语）

🔧 修复：刷新页面后登录状态丢失的问题
   - 使用 localStorage 持久化 session_id
   - 页面刷新时恢复已有的 session_id
"""

import gradio as gr
import asyncio
import os
import uuid
import qrcode
import threading
from datetime import datetime, timedelta
from telethon import errors
from telethon.tl.types import ChannelParticipantsAdmins
from dotenv import load_dotenv

from tg_analyzer import settings
from tg_analyzer.session_manager import session_manager
from i18n import TRANSLATIONS

# 引入Agent模块
from agent import ChatAnalysisAgent, AgentConfig, default_agent

# 加載環境變數
load_dotenv()

custom_css = """
/* 语言选择器样式 */
#language_selector_container {
    min-width: 120px !important;
    max-width: 120px !important;
    width: 100px !important;
    flex-grow: 0 !important;
    align-self: center !important;
}

#language_selector {
    min-width: 120px !important;
    border: none !important;
    background: transparent !important;
}

#language_selector .wrap-inner {
    border-radius: 8px !important;
    background-color: #e5e7eb !important;
    border: none !important;
    box-shadow: none !important;
}

#language_selector .wrap-inner .single-select,
#language_selector .wrap-inner span,
#language_selector input {
    color: #374151 !important;
    font-weight: 500 !important;
    opacity: 1 !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
    display: flex !important;
    text-align: center !important;
}

#language_selector .wrap-inner:hover {
    background-color: #d1d5db !important;
}

#language_selector .secondary-wrap {
    padding: 0 !important; 
}

#language_selector svg { display: none !important; }

#browser_lang_box {
    display: none !important;
}

/* 🔧 隐藏 session_id 输入框 */
#session_id_box {
    display: none !important;
}

/* 分析模式选择器样式 */
#analysis_mode_selector {
    margin-bottom: 10px;
}
"""

# ===========================
# 多语言扩展
# ===========================

EXTRA_TRANSLATIONS = {
    "zh": {
        "date_range_label": "📅 時間範圍選擇",
        "start_date_label": "開始日期",
        "end_date_label": "結束日期",
        "use_date_filter": "使用時間範圍篩選",
        "date_filter_description": "勾選後將只分析指定時間範圍內的訊息",
        "progress_fetching_by_date": "正在抓取指定時間範圍的訊息...",
        "error_invalid_date_range": "❌ 錯誤：結束日期必須晚於開始日期",
        "error_no_messages_in_range": "❌ 在指定時間範圍內沒有找到訊息",
        "analysis_mode_label": "📊 分析模式",
        "mode_summarize": "📋 總結摘要",
        "mode_suggest_topics": "💡 建議話題",
        "mode_analyze_tone": "🎭 語氣分析",
        "smart_input_label": "💬 智能助手",
        "smart_input_placeholder": "輸入任何問題或指令，AI會自動判斷如何處理...",
        "btn_smart_send": "發送",
        "progress_smart_thinking": "🤖 AI正在思考並執行任務...",
    },
    "en": {
        "date_range_label": "📅 Date Range Selection",
        "start_date_label": "Start Date",
        "end_date_label": "End Date",
        "use_date_filter": "Use date range filter",
        "date_filter_description": "When checked, only messages within the date range will be analyzed",
        "progress_fetching_by_date": "Fetching messages in date range...",
        "error_invalid_date_range": "❌ Error: End date must be later than start date",
        "error_no_messages_in_range": "❌ No messages found in the date range",
        "analysis_mode_label": "📊 Analysis Mode",
        "mode_summarize": "📋 Summary",
        "mode_suggest_topics": "💡 Suggest Topics",
        "mode_analyze_tone": "🎭 Tone Analysis",
        "smart_input_label": "💬 Smart Assistant",
        "smart_input_placeholder": "Enter any question or command, AI will decide how to handle it...",
        "btn_smart_send": "Send",
        "progress_smart_thinking": "🤖 AI is thinking and executing...",
    },
    "ru": {
        "date_range_label": "📅 Выбор диапазона дат",
        "start_date_label": "Дата начала",
        "end_date_label": "Дата окончания",
        "use_date_filter": "Использовать фильтр по дате",
        "date_filter_description": "При включении будут анализироваться только сообщения в диапазоне дат",
        "progress_fetching_by_date": "Загрузка сообщений за период...",
        "error_invalid_date_range": "❌ Ошибка: Дата окончания должна быть позже даты начала",
        "error_no_messages_in_range": "❌ Сообщения в диапазоне дат не найдены",
        "analysis_mode_label": "📊 Режим анализа",
        "mode_summarize": "📋 Резюме",
        "mode_suggest_topics": "💡 Предложить темы",
        "mode_analyze_tone": "🎭 Анализ тона",
        "smart_input_label": "💬 Умный помощник",
        "smart_input_placeholder": "Введите любой вопрос или команду, ИИ решит, как это обработать...",
        "btn_smart_send": "Отправить",
        "progress_smart_thinking": "🤖 ИИ думает и выполняет...",
    }
}

# 合并翻译
for lang in EXTRA_TRANSLATIONS:
    if lang in TRANSLATIONS:
        TRANSLATIONS[lang].update(EXTRA_TRANSLATIONS[lang])


# ===========================
# 辅助函数
# ===========================

def get_user_session_id():
    """生成新的 session ID（仅在没有已存储的 ID 时使用）"""
    return str(uuid.uuid4())


def ensure_session_id(session_id):
    """确保 session_id 有效"""
    if not session_id or not isinstance(session_id, str) or len(session_id) < 10:
        return get_user_session_id()
    return session_id


def t_by_session(session_id, key, **kwargs):
    session_id = ensure_session_id(session_id)
    lang = session_manager.get_language(session_id)
    text = TRANSLATIONS.get(lang, TRANSLATIONS["zh"]).get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text


def detect_language_code(browser_lang):
    if not browser_lang or not isinstance(browser_lang, str):
        return "zh"
    browser_lang = browser_lang.lower().strip()
    if browser_lang.startswith("zh"):
        return "zh"
    if browser_lang.startswith("ru"):
        return "ru"
    return "en"


def get_status_text(session_id, status_key, **kwargs):
    session_id = ensure_session_id(session_id)
    return f"⏳ {t_by_session(session_id, status_key, **kwargs)}"


def get_default_dates():
    today = datetime.now().date()
    week_ago = today - timedelta(days=7)
    return str(week_ago), str(today)


# ===========================
# 🔧 Session ID 持久化处理
# ===========================

def initialize_session(stored_session_id):
    """
    处理从 localStorage 读取的 session_id
    如果有效则使用，否则生成新的
    """
    if stored_session_id and isinstance(stored_session_id, str) and len(stored_session_id) >= 32:
        # 使用已存储的 session_id
        return stored_session_id
    else:
        # 生成新的 session_id
        return get_user_session_id()


# ===========================
# Telegram 登录相关
# ===========================

async def check_login_status(session_id):
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)
    try:
        if not client.is_connected():
            await client.connect()
        if await client.is_user_authorized():
            return t_by_session(session_id, "login_status_logged_in"), None, gr.update(visible=False)
        else:
            return t_by_session(session_id, "login_status_not_logged_in"), None, gr.update(visible=False)
    except Exception as e:
        return t_by_session(session_id, "error_connection_check", error=str(e)), None, gr.update(visible=False)


async def check_login_and_load_chats(session_id):
    """检查登录状态并加载聊天列表"""
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)
    try:
        if not client.is_connected():
            await client.connect()
        if await client.is_user_authorized():
            dialogs = await client.get_dialogs(limit=50)
            choices = [f"{d.name if d.name else 'Unnamed'} | {d.id}"
                      for d in dialogs if hasattr(d, 'id')]
            return (
                t_by_session(session_id, "login_status_logged_in"),
                None,
                gr.update(visible=False),
                gr.update(choices=choices, value=None,
                         label=t_by_session(session_id, "chat_dropdown_label_loaded"))
            )
        else:
            return (
                t_by_session(session_id, "login_status_not_logged_in"),
                None,
                gr.update(visible=False),
                gr.update(choices=[], value=None)
            )
    except Exception as e:
        return (
            t_by_session(session_id, "error_connection_check", error=str(e)),
            None,
            gr.update(visible=False),
            gr.update(choices=[], value=None)
        )


async def logout_logic(session_id):
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)
    try:
        if not client.is_connected():
            await client.connect()
        if await client.is_user_authorized():
            await client.log_out()
        await session_manager.cleanup_session(session_id)
        return (t_by_session(session_id, "login_status_logged_out"), None,
                gr.update(choices=[], value=None), gr.update(visible=False))
    except Exception as e:
        return (t_by_session(session_id, "error_logout_failed", error=str(e)),
                None, gr.update(), gr.update(visible=False))


async def generate_qr_logic(session_id):
    session_id = ensure_session_id(session_id)
    session_manager.clear_qr_object(session_id)
    client = session_manager.get_client(session_id)

    if not client.is_connected():
        await client.connect()

    if await client.is_user_authorized():
        yield t_by_session(session_id, "qr_already_logged_in"), None, gr.update(visible=False), gr.update()
        return

    try:
        qr_login_obj = await client.qr_login()
        session_manager.set_qr_object(session_id, qr_login_obj)

        qr_gen = qrcode.QRCode()
        qr_gen.add_data(qr_login_obj.url)
        qr_gen.make(fit=True)
        img = qr_gen.make_image(fill_color="black", back_color="white").get_image()

        yield t_by_session(session_id, "qr_generated"), img, gr.update(visible=False), gr.update()

        await qr_login_obj.wait()

        dialogs = await client.get_dialogs(limit=50)
        choices = [f"{d.name if d.name else 'Unnamed'} | {d.id}"
                  for d in dialogs if hasattr(d, 'id')]

        yield (t_by_session(session_id, "qr_success"), None, gr.update(visible=False),
               gr.update(choices=choices, value=None,
                        label=t_by_session(session_id, "chat_dropdown_label_loaded")))

    except errors.SessionPasswordNeededError:
        yield t_by_session(session_id, "2fa_need_password"), img, gr.update(visible=True), gr.update()
    except errors.QrCodeExpiredError:
        yield t_by_session(session_id, "qr_expired"), None, gr.update(visible=False), gr.update()
    except Exception as e:
        error_msg = str(e)
        if "expired" in error_msg.lower() or "timeout" in error_msg.lower():
            yield t_by_session(session_id, "qr_timeout"), None, gr.update(visible=False), gr.update()
        else:
            yield t_by_session(session_id, "qr_error", error=error_msg), None, gr.update(visible=False), gr.update()


async def submit_password_logic(session_id, password):
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)

    if not client or not client.is_connected():
        return t_by_session(session_id, "2fa_disconnected"), gr.update(visible=False), gr.update()

    if not password or not password.strip():
        return t_by_session(session_id, "2fa_empty"), gr.update(visible=True), gr.update()

    try:
        await client.sign_in(password=password.strip())
        dialogs = await client.get_dialogs(limit=50)
        choices = [f"{d.name if d.name else 'Unnamed'} | {d.id}"
                  for d in dialogs if hasattr(d, 'id')]
        return (t_by_session(session_id, "2fa_success"), gr.update(visible=False),
                gr.update(choices=choices, value=None,
                         label=t_by_session(session_id, "chat_dropdown_label_loaded")))
    except errors.PasswordHashInvalidError:
        return t_by_session(session_id, "2fa_wrong_password"), gr.update(visible=True), gr.update()
    except Exception as e:
        return t_by_session(session_id, "2fa_failed", error=str(e)), gr.update(visible=True), gr.update()


async def get_dialogs_list(session_id):
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)
    try:
        if not client.is_connected():
            await client.connect()
        if not await client.is_user_authorized():
            return gr.update(choices=[], value=None,
                           label=t_by_session(session_id, "chat_dropdown_label_with_warning"))
        dialogs = await client.get_dialogs(limit=50)
        choices = [f"{d.name if d.name else 'Unnamed'} | {d.id}"
                  for d in dialogs if hasattr(d, 'id')]
        return gr.update(choices=choices, value=None,
                        label=t_by_session(session_id, "chat_dropdown_label_loaded"))
    except Exception as e:
        return gr.update(choices=[], label=t_by_session(session_id, "error_get_dialogs", error=str(e)))



async def run_sync_generator_in_thread(generator_func, *args, **kwargs):
    """
    辅助函数：在独立线程中运行同步生成器，并将结果流式传输到异步循环中。
    解决了 "requests" 库阻塞 Gradio 网页的问题。
    """
    q = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def producer():
        try:
            # 在子线程中执行耗时的同步生成器
            for item in generator_func(*args, **kwargs):
                # 将结果放入异步队列，线程安全地通知主循环
                asyncio.run_coroutine_threadsafe(q.put(item), loop).result()
            # 放入结束标记
            asyncio.run_coroutine_threadsafe(q.put(None), loop).result()
        except Exception as e:
            # 捕获异常并传回
            asyncio.run_coroutine_threadsafe(q.put(e), loop).result()

    # 启动守护线程
    threading.Thread(target=producer, daemon=True).start()

    # 在主异步循环中消费队列
    while True:
        item = await q.get()
        if item is None:
            break
        if isinstance(item, Exception):
            yield f"Error in agent: {str(item)}"
            break
        yield item


# ===========================
# Agent 核心功能
# ===========================

async def fetch_and_analyze_with_agent(session_id, chat_str, limit, use_date_filter,
                                       start_date, end_date, analysis_mode):
    """使用Agent架构进行分析 (已修复阻塞问题 + 增加管理员识别)"""
    session_id = ensure_session_id(session_id)
    language = session_manager.get_language(session_id)

    if not chat_str:
        yield t_by_session(session_id, "error_no_chat_selected")
        return

    # 1. 显示加载状态
    if use_date_filter:
        yield get_status_text(session_id, "progress_fetching_by_date")
    else:
        yield get_status_text(session_id, "progress_connecting")

    try:
        chat_id = int(chat_str.split("|")[-1].strip())
        chat_name = chat_str.split("|")[0].strip()
    except Exception:
        yield t_by_session(session_id, "error_chat_id_parse")
        return

    # 2. 验证日期
    start_dt = None
    end_dt = None
    if use_date_filter:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            if start_dt > end_dt:
                yield t_by_session(session_id, "error_invalid_date_range")
                return
        except Exception:
            yield t_by_session(session_id, "error_invalid_date_range")
            return

    # 3. 获取消息 (这部分必须保持 async，因为 Telethon 是异步的)
    client = session_manager.get_client(session_id)
    try:
        if not client.is_connected():
            await client.connect()
        if not await client.is_user_authorized():
            yield t_by_session(session_id, "error_login_expired")
            return

        messages = []
        try:
            entity = await client.get_entity(chat_id)
        except ValueError:
            await client.get_dialogs(limit=10)
            entity = await client.get_entity(chat_id)

        # 🔥 获取管理员列表
        admin_ids = set()
        try:
            async for user in client.iter_participants(entity, filter=ChannelParticipantsAdmins):
                admin_ids.add(user.id)
        except Exception:
            pass

        # 定义统一的消息处理逻辑
        def process_message(msg):
            if msg.text:
                sender_name = "Unknown"
                sender_id = None

                # 获取发送者信息
                if msg.sender:
                    sender_name = getattr(msg.sender, 'first_name', '') or getattr(msg.sender, 'title', '')
                    sender_id = getattr(msg.sender, 'id', None)

                # 如果是管理员，给名字加个标签
                if sender_id and sender_id in admin_ids:
                    sender_name = f"[管理员/群主] {sender_name}"
                elif not sender_name:
                    sender_name = "User"

                messages.append({"sender": sender_name, "text": msg.text})

        # 抓取消息逻辑
        if use_date_filter:
            async for msg in client.iter_messages(entity, offset_date=end_dt, reverse=False):
                if msg.date.replace(tzinfo=None) < start_dt:
                    break
                process_message(msg)
        else:
            async for msg in client.iter_messages(entity, limit=limit):
                process_message(msg)

        if not messages:
            msg_key = "error_no_messages_in_range" if use_date_filter else "error_no_messages"
            yield t_by_session(session_id, msg_key)
            return

        messages.reverse()

    except Exception as e:
        yield t_by_session(session_id, "error_telegram_fetch", error=str(e))
        return

    # 4. 设置Agent上下文 (内存操作，很快，不需要 await)
    default_agent.set_chat_context(session_id, chat_id, chat_name, messages, language)

    # 5. 准备分析模式
    mode_map = {
        "summarize": "summarize",
        "suggest_topics": "suggest_topics",
        "analyze_tone": "analyze_tone"
    }
    mode = mode_map.get(analysis_mode, "summarize")

    # 6. 使用桥梁函数运行 Agent
    async for chunk in run_sync_generator_in_thread(default_agent.analyze, session_id, mode=mode):
        yield chunk


async def ask_question_with_agent(session_id, question):
    """使用Agent回答问题 (已修复阻塞问题)"""
    session_id = ensure_session_id(session_id)

    if not question or not question.strip():
        yield t_by_session(session_id, "error_no_question")
        return

    yield get_status_text(session_id, "progress_processing_question")

    # 检查是否有上下文
    session_info = default_agent.get_session_info(session_id)
    if not session_info.get("message_count"):
        yield t_by_session(session_id, "error_no_chat_history")
        return

    # ✅ 使用线程安全的方式调用Agent
    async for chunk in run_sync_generator_in_thread(default_agent.ask, session_id, question):
        yield chunk



async def smart_respond_with_agent(session_id, user_input):
    """智能响应 - 自动判断意图 (使用ReAct循环)"""
    session_id = ensure_session_id(session_id)

    if not user_input or not user_input.strip():
        yield "请输入您的问题或指令"
        return

    session_info = default_agent.get_session_info(session_id)
    if not session_info.get("message_count"):
        yield "❌ 请先选择聊天并进行分析"
        return

    yield get_status_text(session_id, "progress_smart_thinking")

    # ✅ 使用线程安全的方式调用Agent的智能响应
    async for chunk in run_sync_generator_in_thread(default_agent.smart_respond, session_id, user_input):
        yield chunk


# ===========================
# 语言切换
# ===========================

def change_language(session_id, language_code):
    session_id = ensure_session_id(session_id)
    session_manager.set_language(session_id, language_code)
    t_dict = TRANSLATIONS.get(language_code, TRANSLATIONS["zh"])

    def _get(key):
        return t_dict.get(key, key)

    return [
        gr.update(value=_get("main_title")),
        gr.update(value=_get("section_login")),
        gr.update(label=_get("login_status_label")),
        gr.update(value=_get("btn_refresh")),
        gr.update(value=_get("btn_logout")),
        gr.update(value=_get("btn_generate_qr")),
        gr.update(label=_get("qr_label")),
        gr.update(value=_get("section_2fa")),
        gr.update(value=_get("2fa_description")),
        gr.update(label=_get("2fa_label"), placeholder=_get("2fa_placeholder")),
        gr.update(value=_get("btn_submit_password")),
        gr.update(value=_get("section_chat_selection")),
        gr.update(value=_get("btn_load_chats")),
        gr.update(label=_get("chat_dropdown_label")),
        gr.update(label=_get("chat_limit_label")),
        gr.update(value=_get("btn_analyze")),
        gr.update(value=_get("section_analysis")),
        gr.update(value=_get("section_question")),
        gr.update(value=_get("question_description")),
        gr.update(label=_get("question_input_label"), placeholder=_get("question_placeholder")),
        gr.update(value=_get("btn_ask")),
        gr.update(label=_get("question_output_label")),
        gr.update(value=_get("date_range_label")),
        gr.update(label=_get("use_date_filter"), info=_get("date_filter_description")),
        gr.update(label=_get("start_date_label")),
        gr.update(label=_get("end_date_label")),
        gr.update(
            label=_get("analysis_mode_label"),
            choices=[
                (_get("mode_summarize"), "summarize"),
                (_get("mode_suggest_topics"), "suggest_topics"),
                (_get("mode_analyze_tone"), "analyze_tone")
            ]
        ),
        gr.update(value=_get("smart_input_label")),
        gr.update(placeholder=_get("smart_input_placeholder")),
        gr.update(value=_get("btn_smart_send")),
    ]


def apply_detected_language(session_id, browser_lang):
    session_id = ensure_session_id(session_id)
    detected_lang = detect_language_code(browser_lang)
    session_manager.set_language(session_id, detected_lang)
    t_dict = TRANSLATIONS.get(detected_lang, TRANSLATIONS["zh"])

    def _get(key):
        return t_dict.get(key, key)

    return [
        gr.update(value=detected_lang),
        gr.update(value=_get("main_title")),
        gr.update(value=_get("section_login")),
        gr.update(label=_get("login_status_label")),
        gr.update(value=_get("btn_refresh")),
        gr.update(value=_get("btn_logout")),
        gr.update(value=_get("btn_generate_qr")),
        gr.update(label=_get("qr_label")),
        gr.update(value=_get("section_2fa")),
        gr.update(value=_get("2fa_description")),
        gr.update(label=_get("2fa_label"), placeholder=_get("2fa_placeholder")),
        gr.update(value=_get("btn_submit_password")),
        gr.update(value=_get("section_chat_selection")),
        gr.update(value=_get("btn_load_chats")),
        gr.update(label=_get("chat_dropdown_label")),
        gr.update(label=_get("chat_limit_label")),
        gr.update(value=_get("btn_analyze")),
        gr.update(value=_get("section_analysis")),
        gr.update(value=_get("section_question")),
        gr.update(value=_get("question_description")),
        gr.update(label=_get("question_input_label"), placeholder=_get("question_placeholder")),
        gr.update(value=_get("btn_ask")),
        gr.update(label=_get("question_output_label")),
        gr.update(value=_get("date_range_label")),
        gr.update(label=_get("use_date_filter"), info=_get("date_filter_description")),
        gr.update(label=_get("start_date_label")),
        gr.update(label=_get("end_date_label")),
        gr.update(label=_get("analysis_mode_label")),
        gr.update(value=_get("smart_input_label")),
        gr.update(placeholder=_get("smart_input_placeholder")),
        gr.update(value=_get("btn_smart_send")),
    ]


# ===========================
# Gradio UI
# ===========================

initial_lang = "zh"
default_start, default_end = get_default_dates()

def _init_t(key):
    return TRANSLATIONS[initial_lang].get(key, key)


# 🔧 JavaScript 代码：从 localStorage 读取或创建 session_id
JS_GET_OR_CREATE_SESSION = """
() => {
    const STORAGE_KEY = 'tg_analyzer_session_id';
    let sessionId = localStorage.getItem(STORAGE_KEY);
    
    if (!sessionId || sessionId.length < 32) {
        // 生成新的 UUID v4
        sessionId = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
            const r = Math.random() * 16 | 0;
            const v = c === 'x' ? r : (r & 0x3 | 0x8);
            return v.toString(16);
        });
        localStorage.setItem(STORAGE_KEY, sessionId);
        console.log('[TG Analyzer] Created new session:', sessionId);
    } else {
        console.log('[TG Analyzer] Restored session:', sessionId);
    }
    
    return sessionId;
}
"""

# 🔧 JavaScript 代码：获取浏览器语言
JS_GET_BROWSER_LANG = """
() => navigator.language || navigator.userLanguage || 'zh'
"""


with gr.Blocks(title=_init_t("page_title"), css=custom_css) as demo:
    # 🔧 修复：使用隐藏的 Textbox 接收从 JS 传来的 session_id
    session_id_box = gr.Textbox(value="", visible=False, elem_id="session_id_box")

    # 用于存储当前会话的 session_id
    user_session_state = gr.State(value="")

    browser_lang_box = gr.Textbox(value="", visible=False, elem_id="browser_lang_box")

    # 顶部
    with gr.Row(elem_classes="header-row"):
        main_title = gr.Markdown(_init_t("main_title"), elem_id="main_title")
        with gr.Column(scale=0, min_width=100, elem_id="language_selector_container"):
            language_dropdown = gr.Dropdown(
                choices=[("🇹🇼 中文", "zh"), ("🇺🇸 English", "en"), ("🇷🇺 Русский", "ru")],
                value="zh", label=None, show_label=False, container=False,
                interactive=True, elem_id="language_selector", min_width=80
            )

    with gr.Row():
        # 左侧 - 登录
        with gr.Column(scale=1):
            section_login_md = gr.Markdown(_init_t("section_login"))
            login_status = gr.Textbox(
                label=_init_t("login_status_label"),
                value=_init_t("login_status_checking"),
                interactive=False
            )
            with gr.Row():
                btn_check_login = gr.Button(_init_t("btn_refresh"))
                btn_logout = gr.Button(_init_t("btn_logout"), variant="stop")
            btn_qr = gr.Button(_init_t("btn_generate_qr"), variant="primary")
            qr_image = gr.Image(label=_init_t("qr_label"), height=300, width=300, interactive=False)

            with gr.Group(visible=False) as password_group:
                section_2fa_md = gr.Markdown(_init_t("section_2fa"))
                description_2fa_md = gr.Markdown(_init_t("2fa_description"))
                password_input = gr.Textbox(
                    label=_init_t("2fa_label"), type="password",
                    placeholder=_init_t("2fa_placeholder")
                )
                btn_submit_pwd = gr.Button(_init_t("btn_submit_password"), variant="primary")

        # 右侧 - 聊天选择和分析
        with gr.Column(scale=2):
            section_chat_md = gr.Markdown(_init_t("section_chat_selection"))
            btn_load_chats = gr.Button(_init_t("btn_load_chats"))
            chat_dropdown = gr.Dropdown(
                label=_init_t("chat_dropdown_label"), choices=[],
                interactive=True, allow_custom_value=True
            )

            limit_slider = gr.Slider(
                minimum=10, maximum=500, value=100, step=10,
                label=_init_t("chat_limit_label")
            )

            # 时间范围
            date_range_md = gr.Markdown(_init_t("date_range_label"))
            use_date_filter = gr.Checkbox(
                label=_init_t("use_date_filter"), value=False,
                info=_init_t("date_filter_description")
            )
            with gr.Row():
                start_date = gr.Textbox(
                    label=_init_t("start_date_label"), value=default_start,
                    placeholder="YYYY-MM-DD", interactive=True
                )
                end_date = gr.Textbox(
                    label=_init_t("end_date_label"), value=default_end,
                    placeholder="YYYY-MM-DD", interactive=True
                )

            # 分析模式选择
            analysis_mode = gr.Radio(
                choices=[
                    ("📋 總結摘要", "summarize"),
                    ("💡 建議話題", "suggest_topics"),
                    ("🎭 語氣分析", "analyze_tone")
                ],
                value="summarize",
                label=_init_t("analysis_mode_label"),
                elem_id="analysis_mode_selector"
            )

            btn_analyze = gr.Button(_init_t("btn_analyze"), variant="primary")

    # 分析结果
    section_analysis_md = gr.Markdown(_init_t("section_analysis"))
    output_box = gr.Markdown(label=_init_t("analysis_label"))

    # 提问区域
    section_question_md = gr.Markdown(_init_t("section_question"))
    question_description_md = gr.Markdown(_init_t("question_description"))
    with gr.Row():
        question_input = gr.Textbox(
            label=_init_t("question_input_label"),
            placeholder=_init_t("question_placeholder"),
            lines=2, scale=4
        )
        btn_ask = gr.Button(_init_t("btn_ask"), variant="secondary", scale=1)
    question_output = gr.Markdown(label=_init_t("question_output_label"))

    # ==========================
    # 🔥 智能助手区域 (ReAct模式入口)
    # ==========================
    gr.Markdown("---")  # 分割线
    smart_label_md = gr.Markdown(_init_t("smart_input_label"))
    with gr.Row():
        smart_input = gr.Textbox(
            label=None,
            placeholder=_init_t("smart_input_placeholder"),
            lines=2, scale=4,
            show_label=False
        )
        btn_smart = gr.Button(_init_t("btn_smart_send"), variant="primary", scale=1)

    smart_output = gr.Markdown()

    # ===========================
    # 🔧 Session ID 初始化处理
    # ===========================

    def update_session_state(stored_session_id):
        """当从 localStorage 读取到 session_id 后，更新状态"""
        session_id = initialize_session(stored_session_id)
        return session_id

    # 当 session_id_box 的值变化时，更新 user_session_state
    session_id_box.change(
        fn=update_session_state,
        inputs=[session_id_box],
        outputs=[user_session_state]
    ).then(
        fn=check_login_and_load_chats,
        inputs=[user_session_state],
        outputs=[login_status, qr_image, password_group, chat_dropdown]
    )

    # ===========================
    # 事件绑定
    # ===========================

    language_dropdown.change(
        fn=change_language,
        inputs=[user_session_state, language_dropdown],
        outputs=[
            main_title, section_login_md, login_status, btn_check_login,
            btn_logout, btn_qr, qr_image, section_2fa_md, description_2fa_md,
            password_input, btn_submit_pwd, section_chat_md, btn_load_chats,
            chat_dropdown, limit_slider, btn_analyze, section_analysis_md,
            section_question_md, question_description_md, question_input,
            btn_ask, question_output, date_range_md, use_date_filter,
            start_date, end_date, analysis_mode,
            smart_label_md, smart_input, btn_smart,
        ]
    )

    btn_check_login.click(
        fn=check_login_status,
        inputs=[user_session_state],
        outputs=[login_status, qr_image, password_group]
    )

    btn_qr.click(
        fn=generate_qr_logic,
        inputs=[user_session_state],
        outputs=[login_status, qr_image, password_group, chat_dropdown]
    )

    btn_submit_pwd.click(
        fn=submit_password_logic,
        inputs=[user_session_state, password_input],
        outputs=[login_status, password_group, chat_dropdown]
    )

    btn_logout.click(
        fn=logout_logic,
        inputs=[user_session_state],
        outputs=[login_status, qr_image, chat_dropdown, password_group]
    )

    btn_load_chats.click(
        fn=get_dialogs_list,
        inputs=[user_session_state],
        outputs=chat_dropdown
    )

    btn_analyze.click(
        fn=fetch_and_analyze_with_agent,
        inputs=[user_session_state, chat_dropdown, limit_slider,
                use_date_filter, start_date, end_date, analysis_mode],
        outputs=output_box
    )

    btn_ask.click(
        fn=ask_question_with_agent,
        inputs=[user_session_state, question_input],
        outputs=question_output
    )

    btn_smart.click(
        fn=smart_respond_with_agent,
        inputs=[user_session_state, smart_input],
        outputs=smart_output
    )

    smart_input.submit(
        fn=smart_respond_with_agent,
        inputs=[user_session_state, smart_input],
        outputs=smart_output
    )

    browser_lang_box.change(
        fn=apply_detected_language,
        inputs=[user_session_state, browser_lang_box],
        outputs=[
            language_dropdown, main_title, section_login_md, login_status,
            btn_check_login, btn_logout, btn_qr, qr_image, section_2fa_md,
            description_2fa_md, password_input, btn_submit_pwd, section_chat_md,
            btn_load_chats, chat_dropdown, limit_slider, btn_analyze,
            section_analysis_md, section_question_md, question_description_md,
            question_input, btn_ask, question_output, date_range_md,
            use_date_filter, start_date, end_date, analysis_mode,
            smart_label_md, smart_input, btn_smart,
        ]
    )

    # 🔧 修复：页面加载时的初始化流程
    # 1. 先从 localStorage 获取 session_id
    # 2. 然后获取浏览器语言
    demo.load(
        fn=None,
        inputs=None,
        outputs=session_id_box,
        js=JS_GET_OR_CREATE_SESSION
    ).then(
        fn=None,
        inputs=None,
        outputs=browser_lang_box,
        js=JS_GET_BROWSER_LANG
    )


if __name__ == "__main__":
    demo.queue(default_concurrency_limit=10).launch(
        inbrowser=True,
        server_name="0.0.0.0",
        server_port=7861
    )