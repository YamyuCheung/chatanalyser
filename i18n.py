"""
多语言支持模块 (i18n - internationalization)
支持中文 (zh) 和英文 (en)
"""

# 所有文本翻译
TRANSLATIONS = {
    "zh": {
        # 页面标题和主标题
        "page_title": "Telegram DeepSeek 分析器",
        "main_title": "🚀 Telegram 實時分析 (DeepSeek)",
        
        # 第一部分：登录状态
        "section_login": "### 1. 登入狀態",
        "login_status_label": "當前狀態",
        "login_status_checking": "正在檢查...",
        "login_status_logged_in": "✅ 已登入 (Session Valid)",
        "login_status_not_logged_in": "❌ 未登入",
        "login_status_logged_out": "❌ 已退出登入",
        
        # 按钮文本
        "btn_refresh": "🔄 刷新",
        "btn_logout": "👋 退出登入",
        "btn_generate_qr": "📱 生成登入二維碼",
        "btn_submit_password": "🔐 提交密碼",
        "btn_load_chats": "📂 載入/刷新群組列表",
        "btn_analyze": "🧠 開始分析",
        "btn_ask": "🤔 提問",
        
        # QR 码相关
        "qr_label": "掃碼區域",
        "qr_generated": "📷 二維碼已生成，請使用手機 Telegram 掃描：\nApp → 設定 → 設備 → 連接桌面設備",
        "qr_success": "✅ 掃碼成功！登入已完成，請點擊【刷新】查看狀態。",
        "qr_expired": "⏰ 二維碼已過期，請重新點擊【生成登入二維碼】。",
        "qr_already_logged_in": "✅ 您已經登入了，無需掃碼。",
        "qr_timeout": "⏰ 二維碼已過期或超時，請重新點擊【生成登入二維碼】。",
        "qr_error": "❌ 登入過程出錯: {error}\n請重試或檢查網絡連接。",
        
        # 2FA 相关
        "section_2fa": "### 🔒 請輸入兩步驟驗證密碼",
        "2fa_description": "如果您在 Telegram 中啟用了兩步驟驗證 (2FA)，請在下方輸入密碼。",
        "2fa_need_password": "🔒 掃碼成功！但需要輸入兩步驟驗證密碼 (2FA)。\n請在下方輸入密碼並點擊【提交密碼】。",
        "2fa_label": "密碼 (2FA Password)",
        "2fa_placeholder": "請輸入您的 2FA 密碼",
        "2fa_success": "✅ 密碼驗證成功！登入已完成，請點擊【刷新】查看狀態。",
        "2fa_wrong_password": "❌ 密碼錯誤，請重新輸入正確的 2FA 密碼。",
        "2fa_failed": "❌ 驗證失敗: {error}",
        "2fa_empty": "❌ 請輸入密碼",
        "2fa_disconnected": "❌ 連接已斷開，請重新點擊【生成登入二維碼】",
        
        # 第二部分：群组选择
        "section_chat_selection": "### 2. 選擇群組與分析",
        "chat_dropdown_label": "選擇群組",
        "chat_dropdown_label_with_warning": "⚠️ 請先登入！",
        "chat_dropdown_label_loaded": "選擇群組 (點擊下拉)",
        "chat_limit_label": "分析最近多少條訊息？",
        
        # 第三部分：分析结果
        "section_analysis": "### 3. 分析結果",
        "analysis_label": "分析報告",
        
        # 第四部分：提问
        "section_question": "### 4. 針對聊天記錄提問",
        "question_description": "💡 分析完成後，您可以在這裡針對聊天內容提出問題",
        "question_input_label": "輸入您的問題",
        "question_placeholder": "例如：大家討論的主要話題是什麼？有沒有提到具體的時間安排？",
        "question_output_label": "回答",
        
        # 错误和提示信息
        "error_no_chat_selected": "❌ 請先選擇一個群組",
        "error_chat_id_parse": "❌ 群組 ID 解析失敗",
        "error_login_expired": "❌ 登入失效，請重新登入",
        "error_no_messages": "⚠️ 未抓取到文字訊息。",
        "error_telegram_fetch": "❌ Telegram 抓取出錯: {error}",
        "error_no_api_key": "❌ 錯誤: 未找到 CLOUD_API_KEY",
        "error_api_request": "❌ API 請求出錯: {error}",
        "error_connection_check": "連接檢查失敗: {error}",
        "error_logout_failed": "退出失敗: {error}",
        "error_get_dialogs": "獲取失敗: {error}",
        "error_no_question": "❌ 請輸入問題",
        "error_no_chat_history": "❌ 請先分析一個群組的聊天記錄",
        
        # 进度信息
        "progress_connecting": "正在連接 Telegram 抓取訊息...",
        "progress_fetched": "已抓取 {count} 條...",
        "progress_analyzing": "正在發送給 DeepSeek 分析...",
        "progress_processing_question": "正在處理您的問題...",
        "progress_sending_question": "正在向 DeepSeek 發送問題...",
        
        # 语言选择器
        "language_selector": "🌐 語言 / Language",
    },
    
    "en": {
        # Page title and main title
        "page_title": "Telegram DeepSeek Analyzer",
        "main_title": "🚀 Telegram Real-time Analysis (DeepSeek)",
        
        # Section 1: Login status
        "section_login": "### 1. Login Status",
        "login_status_label": "Current Status",
        "login_status_checking": "Checking...",
        "login_status_logged_in": "✅ Logged In (Session Valid)",
        "login_status_not_logged_in": "❌ Not Logged In",
        "login_status_logged_out": "❌ Logged Out",
        
        # Button texts
        "btn_refresh": "🔄 Refresh",
        "btn_logout": "👋 Logout",
        "btn_generate_qr": "📱 Generate QR Code",
        "btn_submit_password": "🔐 Submit Password",
        "btn_load_chats": "📂 Load/Refresh Chat List",
        "btn_analyze": "🧠 Start Analysis",
        "btn_ask": "🤔 Ask",
        
        # QR code related
        "qr_label": "QR Code Area",
        "qr_generated": "📷 QR Code generated. Please scan with your mobile Telegram:\nApp → Settings → Devices → Link Desktop Device",
        "qr_success": "✅ QR Code scanned successfully! Login completed. Please click [Refresh] to check status.",
        "qr_expired": "⏰ QR Code expired. Please click [Generate QR Code] again.",
        "qr_already_logged_in": "✅ You are already logged in. No need to scan.",
        "qr_timeout": "⏰ QR Code expired or timeout. Please click [Generate QR Code] again.",
        "qr_error": "❌ Login error: {error}\nPlease retry or check your network connection.",
        
        # 2FA related
        "section_2fa": "### 🔒 Enter Two-Factor Authentication Password",
        "2fa_description": "If you have enabled Two-Factor Authentication (2FA) in Telegram, please enter your password below.",
        "2fa_need_password": "🔒 QR Code scanned successfully! But Two-Factor Authentication (2FA) password is required.\nPlease enter your password below and click [Submit Password].",
        "2fa_label": "Password (2FA Password)",
        "2fa_placeholder": "Enter your 2FA password",
        "2fa_success": "✅ Password verified successfully! Login completed. Please click [Refresh] to check status.",
        "2fa_wrong_password": "❌ Wrong password. Please enter the correct 2FA password.",
        "2fa_failed": "❌ Verification failed: {error}",
        "2fa_empty": "❌ Please enter password",
        "2fa_disconnected": "❌ Connection lost. Please click [Generate QR Code] again.",
        
        # Section 2: Chat selection
        "section_chat_selection": "### 2. Select Chat and Analyze",
        "chat_dropdown_label": "Select Chat",
        "chat_dropdown_label_with_warning": "⚠️ Please login first!",
        "chat_dropdown_label_loaded": "Select Chat (Click to dropdown)",
        "chat_limit_label": "How many recent messages to analyze?",
        
        # Section 3: Analysis results
        "section_analysis": "### 3. Analysis Results",
        "analysis_label": "Analysis Report",
        
        # Section 4: Questions
        "section_question": "### 4. Ask Questions About Chat History",
        "question_description": "💡 After analysis, you can ask questions about the chat content here",
        "question_input_label": "Enter Your Question",
        "question_placeholder": "e.g., What are the main topics discussed? Any specific time arrangements mentioned?",
        "question_output_label": "Answer",
        
        # Error and notification messages
        "error_no_chat_selected": "❌ Please select a chat first",
        "error_chat_id_parse": "❌ Failed to parse chat ID",
        "error_login_expired": "❌ Login expired. Please login again",
        "error_no_messages": "⚠️ No text messages found.",
        "error_telegram_fetch": "❌ Telegram fetch error: {error}",
        "error_no_api_key": "❌ Error: CLOUD_API_KEY not found",
        "error_api_request": "❌ API request error: {error}",
        "error_connection_check": "Connection check failed: {error}",
        "error_logout_failed": "Logout failed: {error}",
        "error_get_dialogs": "Fetch failed: {error}",
        "error_no_question": "❌ Please enter a question",
        "error_no_chat_history": "❌ Please analyze a chat group first",
        
        # Progress messages
        "progress_connecting": "Connecting to Telegram to fetch messages...",
        "progress_fetched": "Fetched {count} messages...",
        "progress_analyzing": "Sending to DeepSeek for analysis...",
        "progress_processing_question": "Processing your question...",
        "progress_sending_question": "Sending question to DeepSeek...",
        
        # Language selector
        "language_selector": "🌐 Language / 語言",
    },
    "ru": {
        # 页面标题和主标题
        "page_title": "Анализатор Telegram DeepSeek",
        "main_title": "🚀 Telegram Анализ в реальном времени (DeepSeek)",

        # 第一部分：登录状态
        "section_login": "### 1. Статус входа",
        "login_status_label": "Текущий статус",
        "login_status_checking": "Проверка...",
        "login_status_logged_in": "✅ Вход выполнен (Сессия активна)",
        "login_status_not_logged_in": "❌ Вход не выполнен",
        "login_status_logged_out": "❌ Вышли из системы",

        # 按钮文本
        "btn_refresh": "🔄 Обновить",
        "btn_logout": "👋 Выйти",
        "btn_generate_qr": "📱 Создать QR-код",
        "btn_submit_password": "🔐 Отправить пароль",
        "btn_load_chats": "📂 Загрузить/Обновить чаты",
        "btn_analyze": "🧠 Начать анализ",
        "btn_ask": "🤔 Спросить",

        # QR 码相关
        "qr_label": "Область QR-кода",
        "qr_generated": "📷 QR-код создан. Отсканируйте в Telegram:\nНастройки → Устройства → Подключить устройство",
        "qr_success": "✅ Успешно! Вход выполнен, нажмите [Обновить].",
        "qr_expired": "⏰ QR-код истек. Нажмите [Создать QR-код] снова.",
        "qr_already_logged_in": "✅ Вы уже вошли.",
        "qr_timeout": "⏰ Тайм-аут QR-кода. Нажмите [Создать QR-код] снова.",
        "qr_error": "❌ Ошибка входа: {error}\nПовторите попытку.",

        # 2FA 相关
        "section_2fa": "### 🔒 Введите пароль двухэтапной аутентификации (2FA)",
        "2fa_description": "Если включена 2FA, введите пароль ниже.",
        "2fa_need_password": "🔒 Требуется пароль 2FA.\nВведите пароль ниже и нажмите [Отправить пароль].",
        "2fa_label": "Пароль (2FA)",
        "2fa_placeholder": "Введите ваш пароль 2FA",
        "2fa_success": "✅ Пароль принят! Вход выполнен, нажмите [Обновить].",
        "2fa_wrong_password": "❌ Неверный пароль.",
        "2fa_failed": "❌ Ошибка проверки: {error}",
        "2fa_empty": "❌ Введите пароль",
        "2fa_disconnected": "❌ Соединение разорвано. Нажмите [Создать QR-код].",

        # 第二部分：群组选择
        "section_chat_selection": "### 2. Выбор чата и анализ",
        "chat_dropdown_label": "Выберите чат",
        "chat_dropdown_label_with_warning": "⚠️ Сначала войдите!",
        "chat_dropdown_label_loaded": "Выберите чат (Нажмите для списка)",
        "chat_limit_label": "Сколько последних сообщений анализировать?",

        # 第三部分：分析结果
        "section_analysis": "### 3. Результаты анализа",
        "analysis_label": "Отчет об анализе",

        # 第四部分：提问
        "section_question": "### 4. Вопросы по истории чата",
        "question_description": "💡 После анализа вы можете задавать вопросы здесь",
        "question_input_label": "Введите ваш вопрос",
        "question_placeholder": "Например: Какая была основная тема обсуждения?",
        "question_output_label": "Ответ",

        # 错误和提示信息
        "error_no_chat_selected": "❌ Пожалуйста, выберите чат",
        "error_chat_id_parse": "❌ Ошибка ID чата",
        "error_login_expired": "❌ Сессия истекла. Войдите снова",
        "error_no_messages": "⚠️ Сообщения не найдены.",
        "error_telegram_fetch": "❌ Ошибка получения данных: {error}",
        "error_no_api_key": "❌ Ошибка: CLOUD_API_KEY не найден",
        "error_api_request": "❌ Ошибка API: {error}",
        "error_connection_check": "Ошибка соединения: {error}",
        "error_logout_failed": "Ошибка выхода: {error}",
        "error_get_dialogs": "Ошибка списка: {error}",
        "error_no_question": "❌ Введите вопрос",
        "error_no_chat_history": "❌ Сначала проанализируйте чат",

        # 进度信息
        "progress_connecting": "Подключение к Telegram...",
        "progress_fetched": "Загружено {count} сообщений...",
        "progress_analyzing": "Отправка в DeepSeek...",
        "progress_processing_question": "Обработка вопроса...",
        "progress_sending_question": "Отправка вопроса...",

        # 语言选择器
        "language_selector": "🌐 Язык / Language",
    }
}


class I18n:
    """多语言管理类"""
    
    def __init__(self, default_language="zh"):
        self.current_language = default_language
        self.supported_languages = list(TRANSLATIONS.keys())
    
    def set_language(self, language_code):
        """设置当前语言"""
        if language_code in self.supported_languages:
            self.current_language = language_code
            return True
        return False
    
    def get(self, key, **kwargs):
        """
        获取翻译文本
        支持格式化参数，例如: i18n.get("error_telegram_fetch", error="connection failed")
        """
        try:
            text = TRANSLATIONS[self.current_language].get(key, key)
            # 如果提供了格式化参数，进行格式化
            if kwargs:
                text = text.format(**kwargs)
            return text
        except KeyError:
            # 如果找不到翻译，返回键名
            return key
    
    def get_language_name(self, code):
        """获取语言的显示名称"""
        language_names = {
            "zh": "中文",
            "en": "English",
            "ru": "Русский"
        }
        return language_names.get(code, code)
    
    def get_all_texts(self):
        """获取当前语言的所有文本（用于批量更新界面）"""
        return TRANSLATIONS[self.current_language]


# 创建全局实例
i18n = I18n(default_language="zh")


# 便捷函数
def t(key, **kwargs):
    """快捷翻译函数"""
    return i18n.get(key, **kwargs)


def set_language(language_code):
    """设置语言的快捷函数"""
    return i18n.set_language(language_code)


def get_current_language():
    """获取当前语言"""
    return i18n.current_language


def get_supported_languages():
    """获取支持的语言列表"""
    return i18n.supported_languages
