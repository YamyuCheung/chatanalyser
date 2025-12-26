import gradio as gr
import asyncio
import os
import uuid
import qrcode
from datetime import datetime, timedelta
from telethon import errors
from dotenv import load_dotenv
import requests
import json
from tg_analyzer import settings

# 引入 Session 管理器
from tg_analyzer.session_manager import session_manager
# 引入多语言配置 (注意：我们现在直接读取字典，避免修改全局状态)
from i18n import TRANSLATIONS, i18n

# 加載環境變數
load_dotenv()

custom_css = """
/* 1. 容器限制 */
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

/* 2. 核心样式：灰色胶囊 */
#language_selector .wrap-inner {
    border-radius: 8px !important;
    background-color: #e5e7eb !important;
    border: none !important;
    box-shadow: none !important;
}

/* 3. 文字样式调整 */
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

/* 4. 鼠标悬停效果 */
#language_selector .wrap-inner:hover {
    background-color: #d1d5db !important;
}

/* 5. 去除多余的内边距 */
#language_selector .secondary-wrap {
    padding: 0 !important; 
}

/* 隐藏原本的下拉小箭头 */
#language_selector svg { display: none !important; }

/* 隐藏浏览器语言检测用的隐藏输入框 */
#browser_lang_box {
    display: none !important;
}
"""

# ===========================
# 多语言文本扩展（用于新增的时间选择功能）
# ===========================

# 为 TRANSLATIONS 添加新的键（如果不存在）
DATE_TRANSLATIONS = {
    "zh": {
        "date_range_label": "📅 時間範圍選擇",
        "start_date_label": "開始日期",
        "end_date_label": "結束日期",
        "use_date_filter": "使用時間範圍篩選",
        "date_filter_description": "勾選後將只分析指定時間範圍內的訊息，否則按訊息數量抓取",
        "progress_fetching_by_date": "正在抓取指定時間範圍的訊息...",
        "error_invalid_date_range": "❌ 錯誤：結束日期必須晚於開始日期",
        "error_no_messages_in_range": "❌ 在指定時間範圍內沒有找到訊息",
    },
    "en": {
        "date_range_label": "📅 Date Range Selection",
        "start_date_label": "Start Date",
        "end_date_label": "End Date",
        "use_date_filter": "Use date range filter",
        "date_filter_description": "When checked, only messages within the specified date range will be analyzed. Otherwise, fetch by message count.",
        "progress_fetching_by_date": "Fetching messages in specified date range...",
        "error_invalid_date_range": "❌ Error: End date must be later than start date",
        "error_no_messages_in_range": "❌ No messages found in the specified date range",
    },
    "ru": {
        "date_range_label": "📅 Выбор диапазона дат",
        "start_date_label": "Дата начала",
        "end_date_label": "Дата окончания",
        "use_date_filter": "Использовать фильтр по дате",
        "date_filter_description": "При включении будут анализироваться только сообщения в указанном диапазоне дат. В противном случае выборка по количеству сообщений.",
        "progress_fetching_by_date": "Загрузка сообщений за указанный период...",
        "error_invalid_date_range": "❌ Ошибка: Дата окончания должна быть позже даты начала",
        "error_no_messages_in_range": "❌ Сообщения в указанном диапазоне дат не найдены",
    }
}

# 合并翻译
for lang in DATE_TRANSLATIONS:
    if lang in TRANSLATIONS:
        TRANSLATIONS[lang].update(DATE_TRANSLATIONS[lang])


# ===========================
# 辅助函数
# ===========================

def get_user_session_id():
    """为每个新打开的网页生成唯一的 Session ID"""
    return str(uuid.uuid4())


def ensure_session_id(session_id):
    """确保 session_id 是有效的字符串"""
    if not session_id or not isinstance(session_id, str):
        return get_user_session_id()
    return session_id


def t_by_session(session_id, key, **kwargs):
    """根据 session 的语言偏好进行翻译"""
    session_id = ensure_session_id(session_id)
    lang = session_manager.get_language(session_id)
    text = TRANSLATIONS.get(lang, TRANSLATIONS["zh"]).get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text


def detect_language_code(browser_lang):
    """
    根据浏览器语言返回对应的语言代码
    支持: zh (中文), ru (俄语), en (英语-默认)
    """
    if not browser_lang or not isinstance(browser_lang, str):
        return "zh"  # 默认中文
    
    browser_lang = browser_lang.lower().strip()
    
    # 检测中文
    if browser_lang.startswith("zh"):
        return "zh"
    
    # 检测俄语
    if browser_lang.startswith("ru"):
        return "ru"
    
    # 其他所有语言默认显示英语
    return "en"


def get_status_text(session_id, status_key, **kwargs):
    """获取状态文本"""
    session_id = ensure_session_id(session_id)
    return f"⏳ {t_by_session(session_id, status_key, **kwargs)}"


def get_default_dates():
    """获取默认的日期范围（过去7天）"""
    today = datetime.now().date()
    week_ago = today - timedelta(days=7)
    return str(week_ago), str(today)


# ===========================
# 核心邏輯功能 (全部增加了 session_id 参数)
# ===========================

async def check_login_status(session_id):
    """檢查是否登入"""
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
    """检查登录状态，如果已登录则自动加载聊天列表"""
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)

    try:
        if not client.is_connected():
            await client.connect()

        if await client.is_user_authorized():
            # 已登录，自动加载聊天列表
            dialogs = await client.get_dialogs(limit=50)
            choices = []
            for d in dialogs:
                name = d.name if d.name else "Unnamed"
                if hasattr(d, 'id'):
                    choices.append(f"{name} | {d.id}")
            
            return (
                t_by_session(session_id, "login_status_logged_in"),
                None,
                gr.update(visible=False),
                gr.update(choices=choices, value=None, label=t_by_session(session_id, "chat_dropdown_label_loaded"))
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
    """退出登入"""
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)
    try:
        if not client.is_connected():
            await client.connect()

        if await client.is_user_authorized():
            await client.log_out()

        await session_manager.cleanup_session(session_id)

        return t_by_session(session_id, "login_status_logged_out"), None, gr.update(choices=[], value=None), gr.update(visible=False)
    except Exception as e:
        return t_by_session(session_id, "error_logout_failed", error=str(e)), None, gr.update(), gr.update(visible=False)


async def generate_qr_logic(session_id):
    """生成二維碼"""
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
        img_wrapper = qr_gen.make_image(fill_color="black", back_color="white")
        real_img = img_wrapper.get_image()

        yield t_by_session(session_id, "qr_generated"), real_img, gr.update(visible=False), gr.update()

        await qr_login_obj.wait()
        
        # 扫码成功后，自动加载聊天列表
        dialogs = await client.get_dialogs(limit=50)
        choices = []
        for d in dialogs:
            name = d.name if d.name else "Unnamed"
            if hasattr(d, 'id'):
                choices.append(f"{name} | {d.id}")
        
        yield (
            t_by_session(session_id, "qr_success"),
            None,
            gr.update(visible=False),
            gr.update(choices=choices, value=None, label=t_by_session(session_id, "chat_dropdown_label_loaded"))
        )

    except errors.SessionPasswordNeededError:
        yield t_by_session(session_id, "2fa_need_password"), real_img, gr.update(visible=True), gr.update()
    except errors.QrCodeExpiredError:
        yield t_by_session(session_id, "qr_expired"), None, gr.update(visible=False), gr.update()
    except Exception as e:
        error_msg = str(e)
        if "expired" in error_msg.lower() or "timeout" in error_msg.lower():
            yield t_by_session(session_id, "qr_timeout"), None, gr.update(visible=False), gr.update()
        else:
            yield t_by_session(session_id, "qr_error", error=error_msg), None, gr.update(visible=False), gr.update()


async def submit_password_logic(session_id, password):
    """提交二次驗證密碼"""
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)

    if not client or not client.is_connected():
        return t_by_session(session_id, "2fa_disconnected"), gr.update(visible=False), gr.update()

    if not password or not password.strip():
        return t_by_session(session_id, "2fa_empty"), gr.update(visible=True), gr.update()

    try:
        await client.sign_in(password=password.strip())
        
        # 2FA成功后，自动加载聊天列表
        dialogs = await client.get_dialogs(limit=50)
        choices = []
        for d in dialogs:
            name = d.name if d.name else "Unnamed"
            if hasattr(d, 'id'):
                choices.append(f"{name} | {d.id}")
        
        return (
            t_by_session(session_id, "2fa_success"),
            gr.update(visible=False),
            gr.update(choices=choices, value=None, label=t_by_session(session_id, "chat_dropdown_label_loaded"))
        )
    except errors.PasswordHashInvalidError:
        return t_by_session(session_id, "2fa_wrong_password"), gr.update(visible=True), gr.update()
    except Exception as e:
        return t_by_session(session_id, "2fa_failed", error=str(e)), gr.update(visible=True), gr.update()


async def get_dialogs_list(session_id):
    """獲取聊天列表"""
    session_id = ensure_session_id(session_id)
    client = session_manager.get_client(session_id)
    try:
        if not client.is_connected():
            await client.connect()

        if not await client.is_user_authorized():
            return gr.update(choices=[], value=None, label=t_by_session(session_id, "chat_dropdown_label_with_warning"))

        dialogs = await client.get_dialogs(limit=50)
        choices = []
        for d in dialogs:
            name = d.name if d.name else "Unnamed"
            if hasattr(d, 'id'):
                choices.append(f"{name} | {d.id}")

        return gr.update(choices=choices, value=None, label=t_by_session(session_id, "chat_dropdown_label_loaded"))
    except Exception as e:
        return gr.update(choices=[], label=t_by_session(session_id, "error_get_dialogs", error=str(e)))


async def fetch_and_analyze(session_id, chat_str, limit, use_date_filter, start_date, end_date):
    """抓取並分析 - 支持时间范围筛选"""
    session_id = ensure_session_id(session_id)

    if not chat_str:
        yield t_by_session(session_id, "error_no_chat_selected")
        return

    # 根据是否使用日期筛选显示不同的状态
    if use_date_filter:
        yield get_status_text(session_id, "progress_fetching_by_date")
    else:
        yield get_status_text(session_id, "progress_connecting")

    try:
        chat_id = int(chat_str.split("|")[-1].strip())
        chat_name = chat_str.split("|")[0].strip()
    except:
        yield t_by_session(session_id, "error_chat_id_parse")
        return

    # 验证日期范围
    if use_date_filter:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            # 设置结束日期为当天的最后一秒
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            
            if start_dt > end_dt:
                yield t_by_session(session_id, "error_invalid_date_range")
                return
        except Exception as e:
            yield t_by_session(session_id, "error_invalid_date_range")
            return

    full_text = ""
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

        if use_date_filter:
            # 按时间范围筛选消息
            async for msg in client.iter_messages(entity, offset_date=end_dt, reverse=False):
                if msg.date.replace(tzinfo=None) < start_dt:
                    # 已经超出开始日期范围，停止
                    break
                if msg.text:
                    sender = "User"
                    if msg.sender:
                        sender = getattr(msg.sender, 'first_name', '') or getattr(msg.sender, 'title', 'Unknown')
                    messages.append(f"[{sender}]: {msg.text}")
        else:
            # 按消息数量抓取
            async for msg in client.iter_messages(entity, limit=limit):
                if msg.text:
                    sender = "User"
                    if msg.sender:
                        sender = getattr(msg.sender, 'first_name', '') or getattr(msg.sender, 'title', 'Unknown')
                    messages.append(f"[{sender}]: {msg.text}")

        if not messages:
            if use_date_filter:
                yield t_by_session(session_id, "error_no_messages_in_range")
            else:
                yield t_by_session(session_id, "error_no_messages")
            return

        full_text = "\n".join(reversed(messages))
        session_manager.set_context(session_id, chat_name, full_text)

    except Exception as e:
        yield t_by_session(session_id, "error_telegram_fetch", error=str(e))
        return

    # DeepSeek 分析
    api_key = os.getenv("CLOUD_API_KEY")
    base_url = os.getenv("CLOUD_BASE_URL", "https://api.deepseek.com/v1")
    model = os.getenv("CLOUD_MODEL", "deepseek-chat")

    if not api_key:
        yield t_by_session(session_id, "error_no_api_key")
        return

    current_lang = session_manager.get_language(session_id)

    if current_lang == "zh":
        prompt = f"""
            以下是 Telegram 群組的聊天記錄：
            {full_text}
            請總結大家在討論什麼？如果有具體的結論或待辦事項，請列出來。請用 Markdown 格式輸出。
            """
    elif current_lang == "ru":
        prompt = f"""
            Ниже приведена история чата из группы Telegram:
            {full_text}
            Пожалуйста, кратко изложите, о чем идет обсуждение. Если есть конкретные выводы или задачи, перечислите их. Ответ предоставьте в формате Markdown.
            """
    else:
        prompt = f"""
            Below is the chat history from a Telegram group:
            {full_text}
            Please summarize what everyone is discussing. If there are specific conclusions or action items, please list them. Output in Markdown format.
            """

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True
    }

    try:
        response = requests.post(f"{base_url}/chat/completions", json=data, headers=headers, stream=True)
        response.raise_for_status()

        generated_text = ""
        for line in response.iter_lines():
            if line:
                decoded = line.decode('utf-8')
                if decoded.startswith('data: '):
                    content = decoded[6:]
                    if content == '[DONE]':
                        break
                    try:
                        json_content = json.loads(content)
                        chunk = json_content['choices'][0]['delta'].get('content', '')
                        generated_text += chunk
                        yield generated_text
                    except:
                        pass
    except Exception as e:
        yield t_by_session(session_id, "error_api_request", error=str(e))


async def ask_question(session_id, question):
    """基於已抓取的聊天記錄回答問題 - 显示状态文本"""
    session_id = ensure_session_id(session_id)

    if not question or not question.strip():
        yield t_by_session(session_id, "error_no_question")
        return

    yield get_status_text(session_id, "progress_processing_question")

    context_data = session_manager.get_context(session_id)
    current_chat_text = context_data["text"]
    current_chat_name = context_data["name"]

    if not current_chat_text:
        yield t_by_session(session_id, "error_no_chat_history")
        return

    api_key = os.getenv("CLOUD_API_KEY")
    base_url = os.getenv("CLOUD_BASE_URL", "https://api.deepseek.com/v1")
    model = os.getenv("CLOUD_MODEL", "deepseek-chat")

    if not api_key:
        yield t_by_session(session_id, "error_no_api_key")
        return

    current_lang = session_manager.get_language(session_id)

    if current_lang == "zh":
        prompt = f"""
        以下是來自 Telegram 群組「{current_chat_name}」的聊天記錄：

        {current_chat_text}

        ---

        基於以上聊天記錄，請回答：{question}

        請用 Markdown 格式輸出，如果聊天記錄中沒有相關信息，請明確說明。
        """
    elif current_lang == "ru":
        prompt = f"""
        Ниже приведена история чата из группы Telegram "{current_chat_name}":

        {current_chat_text}

        ---

        Основываясь на истории чата выше, пожалуйста, ответьте: {question}

        Ответ предоставьте в формате Markdown. Если в истории чата нет соответствующей информации, пожалуйста, четко укажите это.
        """
    else:
        prompt = f"""
        Below is the chat history from Telegram group "{current_chat_name}":

        {current_chat_text}

        ---

        Based on the above chat history, please answer: {question}

        Please output in Markdown format. If there is no relevant information in the chat history, please state clearly.
        """

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True
    }

    try:
        response = requests.post(f"{base_url}/chat/completions", json=data, headers=headers, stream=True)
        response.raise_for_status()

        generated_text = ""
        for line in response.iter_lines():
            if line:
                decoded = line.decode('utf-8')
                if decoded.startswith('data: '):
                    content = decoded[6:]
                    if content == '[DONE]':
                        break
                    try:
                        json_content = json.loads(content)
                        chunk = json_content['choices'][0]['delta'].get('content', '')
                        generated_text += chunk
                        yield generated_text
                    except:
                        pass
    except Exception as e:
        yield t_by_session(session_id, "error_api_request", error=str(e))


# ===========================
# 语言切换函数
# ===========================

def change_language(session_id, language_code):
    """切换语言并返回更新后的所有界面元素"""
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
        # 新增的日期选择相关
        gr.update(value=_get("date_range_label")),
        gr.update(label=_get("use_date_filter")),
        gr.update(label=_get("start_date_label")),
        gr.update(label=_get("end_date_label")),
    ]


def apply_detected_language(session_id, browser_lang):
    """根据浏览器语言自动设置语言"""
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
        # 新增的日期选择相关
        gr.update(value=_get("date_range_label")),
        gr.update(label=_get("use_date_filter")),
        gr.update(label=_get("start_date_label")),
        gr.update(label=_get("end_date_label")),
    ]


# ===========================
# Gradio 介面構建
# ===========================

initial_lang = "zh"

# 获取默认日期
default_start, default_end = get_default_dates()


def _init_t(key):
    return TRANSLATIONS[initial_lang].get(key, key)


with gr.Blocks(title=_init_t("page_title")) as demo:
    # Session ID State
    user_session_state = gr.State(value=get_user_session_id())
    
    # 隐藏的文本框用于接收浏览器语言
    browser_lang_box = gr.Textbox(
        value="", 
        visible=False, 
        elem_id="browser_lang_box"
    )

    # 顶部：标题和语言选择器
    with gr.Row(elem_classes="header-row"):
        main_title = gr.Markdown(_init_t("main_title"), elem_id="main_title")

        with gr.Column(scale=0, min_width=100, elem_id="language_selector_container"):
            language_dropdown = gr.Dropdown(
                choices=[("🇹🇼 中文", "zh"), ("🇺🇸 English", "en"), ("🇷🇺 Русский", "ru")],
                value="zh",
                label=None,
                show_label=False,
                container=False,
                interactive=True,
                elem_id="language_selector",
                min_width=80
            )

    with gr.Row():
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

            qr_image = gr.Image(
                label=_init_t("qr_label"),
                height=300,
                width=300,
                interactive=False
            )

            with gr.Group(visible=False) as password_group:
                section_2fa_md = gr.Markdown(_init_t("section_2fa"))
                description_2fa_md = gr.Markdown(_init_t("2fa_description"))
                password_input = gr.Textbox(
                    label=_init_t("2fa_label"),
                    type="password",
                    placeholder=_init_t("2fa_placeholder")
                )
                btn_submit_pwd = gr.Button(_init_t("btn_submit_password"), variant="primary")

        with gr.Column(scale=2):
            section_chat_md = gr.Markdown(_init_t("section_chat_selection"))
            btn_load_chats = gr.Button(_init_t("btn_load_chats"))
            chat_dropdown = gr.Dropdown(
                label=_init_t("chat_dropdown_label"),
                choices=[],
                interactive=True,
                allow_custom_value=True
            )
            
            # 消息数量滑块
            limit_slider = gr.Slider(
                minimum=10,
                maximum=500,
                value=100,
                step=10,
                label=_init_t("chat_limit_label")
            )
            
            # 【新增】时间范围选择区域
            date_range_md = gr.Markdown(_init_t("date_range_label"))
            
            use_date_filter = gr.Checkbox(
                label=_init_t("use_date_filter"),
                value=False,
                info=_init_t("date_filter_description")
            )
            
            with gr.Row():
                start_date = gr.Textbox(
                    label=_init_t("start_date_label"),
                    value=default_start,
                    placeholder="YYYY-MM-DD",
                    interactive=True
                )
                end_date = gr.Textbox(
                    label=_init_t("end_date_label"),
                    value=default_end,
                    placeholder="YYYY-MM-DD",
                    interactive=True
                )
            
            btn_analyze = gr.Button(_init_t("btn_analyze"), variant="primary")

    section_analysis_md = gr.Markdown(_init_t("section_analysis"))
    output_box = gr.Markdown(label=_init_t("analysis_label"))

    section_question_md = gr.Markdown(_init_t("section_question"))
    question_description_md = gr.Markdown(_init_t("question_description"))

    with gr.Row():
        question_input = gr.Textbox(
            label=_init_t("question_input_label"),
            placeholder=_init_t("question_placeholder"),
            lines=2,
            scale=4
        )
        btn_ask = gr.Button(_init_t("btn_ask"), variant="secondary", scale=1)

    question_output = gr.Markdown(label=_init_t("question_output_label"))

    # ===========================
    # 事件绑定
    # ===========================

    # 语言切换事件
    language_dropdown.change(
        fn=change_language,
        inputs=[user_session_state, language_dropdown],
        outputs=[
            main_title,
            section_login_md,
            login_status,
            btn_check_login,
            btn_logout,
            btn_qr,
            qr_image,
            section_2fa_md,
            description_2fa_md,
            password_input,
            btn_submit_pwd,
            section_chat_md,
            btn_load_chats,
            chat_dropdown,
            limit_slider,
            btn_analyze,
            section_analysis_md,
            section_question_md,
            question_description_md,
            question_input,
            btn_ask,
            question_output,
            # 新增的日期选择相关
            date_range_md,
            use_date_filter,
            start_date,
            end_date,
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

    # 【修改】添加时间范围参数
    btn_analyze.click(
        fn=fetch_and_analyze,
        inputs=[user_session_state, chat_dropdown, limit_slider, use_date_filter, start_date, end_date],
        outputs=output_box
    )

    btn_ask.click(
        fn=ask_question,
        inputs=[user_session_state, question_input],
        outputs=question_output
    )

    # 当隐藏的浏览器语言框值改变时，应用语言设置
    browser_lang_box.change(
        fn=apply_detected_language,
        inputs=[user_session_state, browser_lang_box],
        outputs=[
            language_dropdown,
            main_title,
            section_login_md,
            login_status,
            btn_check_login,
            btn_logout,
            btn_qr,
            qr_image,
            section_2fa_md,
            description_2fa_md,
            password_input,
            btn_submit_pwd,
            section_chat_md,
            btn_load_chats,
            chat_dropdown,
            limit_slider,
            btn_analyze,
            section_analysis_md,
            section_question_md,
            question_description_md,
            question_input,
            btn_ask,
            question_output,
            # 新增的日期选择相关
            date_range_md,
            use_date_filter,
            start_date,
            end_date,
        ]
    )

    # 页面加载时检查登录状态，如果已登录则自动加载聊天列表
    demo.load(
        fn=check_login_and_load_chats,
        inputs=[user_session_state],
        outputs=[login_status, qr_image, password_group, chat_dropdown]
    ).then(
        fn=None,
        inputs=None,
        outputs=browser_lang_box,
        js="""
        () => {
            const lang = navigator.language || navigator.userLanguage || 'zh';
            console.log('Detected browser language:', lang);
            return lang;
        }
        """
    )

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=10).launch(
        inbrowser=True,
        server_name="0.0.0.0",
        server_port=7861,
        css=custom_css
    )
