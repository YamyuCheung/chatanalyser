"""
Tools - Agent工具集 (Optimized & Fixed Version)

修復說明：
1. 補全了 SummarizeTool, SuggestTopicsTool, AnalyzeToneTool, AnswerQuestionTool 中缺失的俄語 Prompt。
2. 確保多語言 Prompt 格式統一。
"""

import os
import json
import requests
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import Dict, List, Optional, Any, Generator
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class ToolResult:
    """工具執行結果"""
    success: bool
    output: str
    data: Optional[Dict] = None
    error: Optional[str] = None


class LLMClient:
    """LLM客戶端封裝 (增強版)"""

    def __init__(self):
        self.api_key = os.getenv("CLOUD_API_KEY")
        self.base_url = os.getenv("CLOUD_BASE_URL", "https://api.deepseek.com/v1")
        self.model = os.getenv("CLOUD_MODEL", "deepseek-chat")

        self.session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["POST"]
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retries))
        self.session.mount("http://", HTTPAdapter(max_retries=retries))
        self.timeout = 60

    def generate(self, prompt: str, system_prompt: str = None,
                 stream: bool = False) -> str | Generator[str, None, None]:
        if not self.api_key:
            raise ValueError("API key not configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": self.model,
            "messages": messages,
            "stream": stream
        }

        if stream:
            return self._stream_generate(headers, data)
        else:
            return self._sync_generate(headers, data)

    def _sync_generate(self, headers: Dict, data: Dict) -> str:
        data["stream"] = False
        try:
            response = self.session.post(
                f"{self.base_url}/chat/completions",
                json=data,
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except requests.exceptions.RequestException as e:
            raise Exception(f"LLM API Request failed: {str(e)}")

    def _stream_generate(self, headers: Dict, data: Dict) -> Generator[str, None, None]:
        data["stream"] = True
        try:
            response = self.session.post(
                f"{self.base_url}/chat/completions",
                json=data,
                headers=headers,
                stream=True,
                timeout=self.timeout
            )
            response.raise_for_status()

            full_text = ""
            for line in response.iter_lines():
                if line:
                    decoded = line.decode('utf-8')
                    if decoded.startswith('data: '):
                        content = decoded[6:]
                        if content == '[DONE]':
                            break
                        try:
                            json_content = json.loads(content)
                            delta = json_content['choices'][0]['delta']
                            chunk = delta.get('content', '')
                            if chunk:
                                full_text += chunk
                                yield full_text
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield f"Stream Error: {str(e)}"


# 全局LLM客戶端
llm_client = LLMClient()


class BaseTool(ABC):
    """工具基類"""

    name: str = "base_tool"
    description: str = "Base tool"

    @abstractmethod
    def execute(self, context: Dict, **kwargs) -> ToolResult:
        pass

    @abstractmethod
    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        pass

    def _get_messages_safe(self, context: Dict, max_chars: int = 20000) -> str:
        messages = context.get("messages_text", "")
        if not messages:
            return ""
        if len(messages) > max_chars:
            return f"...(前略)...\n{messages[-max_chars:]}"
        return messages


class SummarizeTool(BaseTool):
    """總結工具 (支持 focus 參數)"""

    name = "summarize"
    description = "Summarize chat messages. Can focus on specific topics if 'focus' or 'instruction' is provided."

    PROMPTS = {
        "zh": """请分析以下Telegram群组的聊天记录{instruction_text}：

{messages}

请按以下格式输出：
## 📋 讨论概要
简要描述大家在讨论什么

## 🎯 关键要点
- 列出主要观点和信息

## ✅ 结论/决定
- 如果有达成的结论或决定，列出来

## 📝 待办事项
- 如果有提到的待办事项或行动项，列出来

请用Markdown格式输出。""",

        "en": """Please analyze the following Telegram group chat history{instruction_text}:

{messages}

Please output in the following format:
## 📋 Discussion Overview
Briefly describe what everyone is discussing

## 🎯 Key Points
- List the main viewpoints and information

## ✅ Conclusions/Decisions
- If there are any conclusions or decisions reached, list them

## 📝 Action Items
- If there are any to-do items or action items mentioned, list them

Please output in Markdown format.""",

        "ru": """Пожалуйста, проанализируйте следующую историю чата Telegram{instruction_text}:

{messages}

Пожалуйста, ответьте в следующем формате:
## 📋 Обзор обсуждения
Кратко опишите, что обсуждают участники

## 🎯 Ключевые моменты
- Перечислите основные точки зрения и информацию

## ✅ Выводы/Решения
- Если были достигнуты какие-либо выводы или решения, перечислите их

## 📝 Задачи
- Если были упомянуты какие-либо задачи или действия, перечислите их

Пожалуйста, используйте формат Markdown."""
    }

    def _build_prompt(self, context: Dict, **kwargs) -> str:
        messages = self._get_messages_safe(context)
        language = context.get("language", "zh")

        focus = kwargs.get("focus", "") or kwargs.get("instruction", "")
        instruction_text = ""
        user_note = ""

        if focus:
            if language == "zh":
                instruction_text = f"，并特别关注「{focus}」"
                user_note = f"\n\n注意：用户特别要求关注：{focus}"
            elif language == "ru":
                instruction_text = f", уделяя особое внимание теме: '{focus}'"
                user_note = f"\n\nПримечание: Пользователь просил обратить особое внимание на: {focus}"
            else:
                instruction_text = f", focusing specifically on '{focus}'"
                user_note = f"\n\nNote: User specifically requested to focus on: {focus}"

        template = self.PROMPTS.get(language, self.PROMPTS["en"])
        try:
            prompt = template.format(messages=messages, instruction_text=instruction_text)
        except KeyError:
            prompt = template.format(messages=messages)

        return prompt + user_note

    def execute(self, context: Dict, **kwargs) -> ToolResult:
        try:
            if not context.get("messages_text"):
                return ToolResult(success=False, output="", error="No messages to summarize")

            prompt = self._build_prompt(context, **kwargs)
            result = llm_client.generate(prompt, stream=False)
            return ToolResult(success=True, output=result)
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))

    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        if not context.get("messages_text"):
            yield "Error: No messages to summarize"
            return

        prompt = self._build_prompt(context, **kwargs)
        try:
            for chunk in llm_client.generate(prompt, stream=True):
                yield chunk
        except Exception as e:
            yield f"Error: {str(e)}"


class SuggestTopicsTool(BaseTool):
    """建議話題工具"""

    name = "suggest_topics"
    description = "Suggest follow-up topics based on chat content"

    PROMPTS = {
        "zh": """基于以下聊天记录，建议一些可以进一步探讨的话题或问题：\n\n{messages}\n\n请提供3-5个相关的后续话题...""",
        "en": """Based on the following chat history, suggest some topics that can be further discussed:\n\n{messages}\n\nPlease provide 3-5 relevant follow-up topics...""",
        "ru": """На основе следующей истории чата предложите темы или вопросы для дальнейшего обсуждения:\n\n{messages}\n\nПожалуйста, предложите 3-5 актуальных тем..."""
    }

    def execute(self, context: Dict, **kwargs) -> ToolResult:
        messages = self._get_messages_safe(context)
        if not messages: return ToolResult(False, "", error="No messages")

        lang = context.get("language", "zh")
        # 默認回退到英文
        prompt = self.PROMPTS.get(lang, self.PROMPTS["en"]).format(messages=messages)

        try:
            return ToolResult(True, llm_client.generate(prompt, stream=False))
        except Exception as e:
            return ToolResult(False, "", error=str(e))

    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        messages = self._get_messages_safe(context)
        if not messages:
            yield "Error: No messages"
            return

        lang = context.get("language", "zh")
        prompt = self.PROMPTS.get(lang, self.PROMPTS["en"]).format(messages=messages)
        yield from llm_client.generate(prompt, stream=True)


class AnalyzeToneTool(BaseTool):
    """語氣分析工具"""

    name = "analyze_tone"
    description = "Analyze the tone and sentiment"

    PROMPTS = {
        "zh": """请分析以下聊天记录的整体语气和情感：\n\n{messages}\n\n请按以下格式输出分析结果...""",
        "en": """Please analyze the overall tone and sentiment of the following chat history:\n\n{messages}\n\nPlease output the analysis in the following format...""",
        "ru": """Пожалуйста, проанализируйте общий тон и настроение следующей истории чата:\n\n{messages}\n\nПожалуйста, выведите результаты анализа в следующем формате..."""
    }

    def execute(self, context: Dict, **kwargs) -> ToolResult:
        messages = self._get_messages_safe(context)
        if not messages: return ToolResult(False, "", error="No messages")
        lang = context.get("language", "zh")
        prompt = self.PROMPTS.get(lang, self.PROMPTS["en"]).format(messages=messages)
        try:
            return ToolResult(True, llm_client.generate(prompt, stream=False))
        except Exception as e:
            return ToolResult(False, "", error=str(e))

    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        messages = self._get_messages_safe(context)
        if not messages:
            yield "Error: No messages"
            return
        lang = context.get("language", "zh")
        prompt = self.PROMPTS.get(lang, self.PROMPTS["en"]).format(messages=messages)
        yield from llm_client.generate(prompt, stream=True)


class AnswerQuestionTool(BaseTool):
    """回答問題工具"""

    name = "answer_question"
    description = "Answer questions based on chat history"

    PROMPTS = {
        "zh": """以下是来自Telegram群组「{chat_name}」的聊天记录：

{messages}

---

基于以上聊天记录，请回答用户的问题：{question}

要求：
1. 只基于聊天记录中的信息回答
2. 如果聊天记录中没有相关信息，请明确说明
3. 引用关键信息的来源（如果可能）""",

        "en": """Below is the chat history from Telegram group "{chat_name}":

{messages}

---

Based on the chat history above, please answer the user's question: {question}

Requirements:
1. Answer only based on the information in the chat history
2. If there is no relevant information in the chat history, please state so clearly
3. Cite sources of key information (if possible)""",

        "ru": """Ниже приведена история чата из группы Telegram "{chat_name}":

{messages}

---

На основе вышеуказанной истории чата, пожалуйста, ответьте на вопрос пользователя: {question}

Требования:
1. Отвечайте только на основе информации из истории чата
2. Если в истории чата нет соответствующей информации, четко укажите это
3. Укажите источники ключевой информации (если возможно)"""
    }

    def execute(self, context: Dict, **kwargs) -> ToolResult:
        messages = self._get_messages_safe(context)
        chat_name = context.get("chat_name", "Unknown")
        question = kwargs.get("question", "")
        language = context.get("language", "zh")

        if not messages or not question:
            return ToolResult(False, "", error="Missing messages or question")

        template = self.PROMPTS.get(language, self.PROMPTS["en"])
        prompt = template.format(
            messages=messages, chat_name=chat_name, question=question
        )
        try:
            return ToolResult(True, llm_client.generate(prompt, stream=False))
        except Exception as e:
            return ToolResult(False, "", error=str(e))

    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        messages = self._get_messages_safe(context)
        chat_name = context.get("chat_name", "Unknown")
        question = kwargs.get("question", "")
        language = context.get("language", "zh")

        if not messages:
            yield "Error: No messages"
            return
        if not question:
            yield "Error: No question"
            return

        template = self.PROMPTS.get(language, self.PROMPTS["en"])
        prompt = template.format(
            messages=messages, chat_name=chat_name, question=question
        )
        yield from llm_client.generate(prompt, stream=True)


class ToolRegistry:
    """工具註冊表"""

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._register_default_tools()

    def _register_default_tools(self):
        self.register(SummarizeTool())
        self.register(SuggestTopicsTool())
        self.register(AnalyzeToneTool())
        self.register(AnswerQuestionTool())

    def register(self, tool: BaseTool):
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def get_tools_description(self) -> str:
        descriptions = []
        for tool in self._tools.values():
            descriptions.append(f"- {tool.name}: {tool.description}")
        return "\n".join(descriptions)


# 全局工具註冊表
tool_registry = ToolRegistry()