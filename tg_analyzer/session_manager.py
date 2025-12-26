# session_manager.py
import asyncio
import os
from telethon import TelegramClient
from .settings import TELEGRAM_API_ID, TELEGRAM_API_HASH, get_session_path


class SessionManager:
    def __init__(self):
        # 内存字典：{ "session_id": TelegramClient实例 }
        self.active_clients = {}
        # 内存字典：{ "session_id": QRLogin对象 }
        self.qr_states = {}
        # 内存字典：{ "session_id": {"name": "群名", "text": "聊天记录"} }
        self.chat_contexts = {}
        # 内存字典：{ "session_id": "zh" }  (存储用户语言偏好)
        self.user_languages = {}

    def get_client(self, session_id):
        """获取或创建用户的 Client"""
        if session_id in self.active_clients:
            client = self.active_clients[session_id]
            # 如果连接断开了，尝试重连（Telethon 通常会自动重连，但以防万一）
            if not client.is_connected():
                # 注意：这里不 await connect，因为 connect 是异步的，交给调用者处理
                pass
            return client

        # 创建新实例
        loop = asyncio.get_event_loop()
        session_file = get_session_path(session_id)

        # 移除 .session 后缀供 Telethon 使用（它会自动加）
        session_path_no_ext = os.path.splitext(session_file)[0]

        # client = TelegramClient(
        #     session_path_no_ext,
        #     TELEGRAM_API_ID,
        #     TELEGRAM_API_HASH,
        #     loop=loop,
        #     device_model="Ubuntu 24.04 Server 64bit",  # 设备型号，例如 "Desktop", "PC 64bit"
        #     system_version="Ubuntu 24.04",  # 系统版本，例如 "Ubuntu", "Windows 10"
        #     app_version="Telegram Desktop"  # App 名称/版本
        # )

        client = TelegramClient(
            session_path_no_ext,

            # 1. 使用你申请的自定义 ID (不要用官方的 6 了)
            # 确保你的 settings.py 会读取 .env 里的 TELEGRAM_API_ID
            TELEGRAM_API_ID,
            TELEGRAM_API_HASH,

            loop=loop,

            # 2. 诚实的设备信息 (告诉它你是服务器)
            device_model="Linux Server",  # 这里写 Server，不要写 Pixel/Samsung
            system_version="Linux VPS",  # 操作系统
            app_version="1.0.0",  # 版本号

            # 3. 语言设置
            system_lang_code="en",
            lang_code="en"
        )


        self.active_clients[session_id] = client
        return client

    async def cleanup_session(self, session_id):
        """清理用户的资源（退出登录时用）"""
        if session_id in self.active_clients:
            client = self.active_clients[session_id]
            if client.is_connected():
                await client.disconnect()
            del self.active_clients[session_id]

        # 清理关联状态
        self.qr_states.pop(session_id, None)
        self.chat_contexts.pop(session_id, None)
        # 语言偏好可以选择保留或清除
        # self.user_languages.pop(session_id, None)

    # --- QR 登录相关 ---
    def set_qr_object(self, session_id, qr_login):
        self.qr_states[session_id] = qr_login

    def get_qr_object(self, session_id):
        return self.qr_states.get(session_id)

    def clear_qr_object(self, session_id):
        self.qr_states.pop(session_id, None)

    # --- 聊天上下文相关 ---
    def set_context(self, session_id, chat_name, text):
        self.chat_contexts[session_id] = {"name": chat_name, "text": text}

    def get_context(self, session_id):
        return self.chat_contexts.get(session_id, {"name": "", "text": ""})

    # --- 语言相关 ---
    def set_language(self, session_id, lang_code):
        self.user_languages[session_id] = lang_code

    def get_language(self, session_id):
        return self.user_languages.get(session_id, "zh")  # 默认中文


# 创建全局单例
session_manager = SessionManager()