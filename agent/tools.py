"""
Tools - Agent工具集 (Optimized Version)

提供各种分析工具：
- summarize: 总结聊天内容 (支持定向关注点)
- suggest_topics: 建议讨论话题
- analyze_tone: 分析语气/情感
- answer_question: 回答用户问题

优化点：
1. LLMClient 增加重试、超时和 Session 复用
2. 增加上下文截断防止 Token 溢出
3. SummarizeTool 支持 focus 参数
4. 减少重复代码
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
    """工具执行结果"""
    success: bool
    output: str
    data: Optional[Dict] = None
    error: Optional[str] = None


class LLMClient:
    """LLM客户端封装 (增强版)"""

    def __init__(self):
        self.api_key = os.getenv("CLOUD_API_KEY")
        self.base_url = os.getenv("CLOUD_BASE_URL", "https://api.deepseek.com/v1")
        self.model = os.getenv("CLOUD_MODEL", "deepseek-chat")

        # 初始化 Session 并配置重试策略
        self.session = requests.Session()
        retries = Retry(
            total=3,  # 最大重试次数
            backoff_factor=1,  # 重试间隔 (1s, 2s, 4s...)
            status_forcelist=[500, 502, 503, 504],  # 针对这些状态码重试
            allowed_methods=["POST"]
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retries))
        self.session.mount("http://", HTTPAdapter(max_retries=retries))
        self.timeout = 60  # 请求超时时间 (秒)

    def generate(self, prompt: str, system_prompt: str = None,
                 stream: bool = False) -> str | Generator[str, None, None]:
        """生成文本"""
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
        """同步生成"""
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
            # 简单的错误透传，也可以在这里做更复杂的日志记录
            raise Exception(f"LLM API Request failed: {str(e)}")

    def _stream_generate(self, headers: Dict, data: Dict) -> Generator[str, None, None]:
        """流式生成"""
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
                            # 有些模型返回空内容作为心跳，需要过滤
                            if chunk:
                                full_text += chunk
                                yield full_text
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield f"Stream Error: {str(e)}"


# 全局LLM客户端
llm_client = LLMClient()


class BaseTool(ABC):
    """工具基类"""

    name: str = "base_tool"
    description: str = "Base tool"

    @abstractmethod
    def execute(self, context: Dict, **kwargs) -> ToolResult:
        pass

    @abstractmethod
    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        pass

    def _get_messages_safe(self, context: Dict, max_chars: int = 20000) -> str:
        """安全获取消息文本，防止超长"""
        messages = context.get("messages_text", "")
        if not messages:
            return ""

        # 如果太长，截取最后面的部分 (通常最新的消息更重要)
        if len(messages) > max_chars:
            return f"...(前略)...\n{messages[-max_chars:]}"
        return messages


class SummarizeTool(BaseTool):
    """总结工具 (支持 focus 参数)"""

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

        # 俄语省略以节省空间，可按需添加
        "ru": "..."
    }

    def _build_prompt(self, context: Dict, **kwargs) -> str:
        messages = self._get_messages_safe(context)
        language = context.get("language", "zh")

        # 处理 focus 参数
        focus = kwargs.get("focus", "") or kwargs.get("instruction", "")

        instruction_text = ""
        user_note = ""

        if focus:
            if language == "zh":
                instruction_text = f"，并特别关注「{focus}」"
                user_note = f"\n\n注意：用户特别要求关注：{focus}"
            else:
                instruction_text = f", focusing specifically on '{focus}'"
                user_note = f"\n\nNote: User specifically requested to focus on: {focus}"

        template = self.PROMPTS.get(language, self.PROMPTS["en"])
        # 为了兼容性，如果模板里没有 instruction_text 占位符，就只用 messages
        try:
            prompt = template.format(messages=messages, instruction_text=instruction_text)
        except KeyError:
            # Fallback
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
    """建议话题工具"""

    name = "suggest_topics"
    description = "Suggest follow-up topics based on chat content"

    PROMPTS = {
        "zh": """基于以下聊天记录，建议一些可以进一步探讨的话题或问题：\n\n{messages}\n\n请提供3-5个相关的后续话题...""",
        "en": """Based on the following chat history, suggest some topics...\n\n{messages}\n\nPlease provide 3-5 relevant topics..."""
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


class AnalyzeToneTool(BaseTool):
    """语气分析工具"""

    name = "analyze_tone"
    description = "Analyze the tone and sentiment"

    PROMPTS = {
        "zh": """请分析以下聊天记录的整体语气和情感：\n\n{messages}\n\n请按以下格式输出分析结果...""",
        "en": """Please analyze the overall tone and sentiment...\n\n{messages}\n\nOutput format..."""
    }

    # 复用逻辑：为了节省空间，这里省略 execute/execute_stream 的重复代码
    # 实际部署时，建议参考 SuggestTopicsTool 的写法，或进一步抽象 _run_tool 方法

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
    """回答问题工具"""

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

        "en": """Below is the chat history from group "{chat_name}":

{messages}

---

Based on the chat history, please answer: {question}
..."""
    }

    def execute(self, context: Dict, **kwargs) -> ToolResult:
        messages = self._get_messages_safe(context)
        chat_name = context.get("chat_name", "Unknown")
        question = kwargs.get("question", "")
        language = context.get("language", "zh")

        if not messages or not question:
            return ToolResult(False, "", error="Missing messages or question")

        prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(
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

        prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(
            messages=messages, chat_name=chat_name, question=question
        )
        yield from llm_client.generate(prompt, stream=True)


class ToolRegistry:
    """工具注册表"""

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


# 全局工具注册表
tool_registry = ToolRegistry()