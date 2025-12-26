"""
Tools - Agent工具集

提供各种分析工具：
- summarize: 总结聊天内容
- suggest_topics: 建议讨论话题
- analyze_tone: 分析语气/情感
- answer_question: 回答用户问题
"""

import os
import json
import requests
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


class BaseTool(ABC):
    """工具基类"""
    
    name: str = "base_tool"
    description: str = "Base tool"
    
    @abstractmethod
    def execute(self, context: Dict, **kwargs) -> ToolResult:
        """执行工具"""
        pass
    
    @abstractmethod
    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        """流式执行工具"""
        pass


class LLMClient:
    """LLM客户端封装"""
    
    def __init__(self):
        self.api_key = os.getenv("CLOUD_API_KEY")
        self.base_url = os.getenv("CLOUD_BASE_URL", "https://api.deepseek.com/v1")
        self.model = os.getenv("CLOUD_MODEL", "deepseek-chat")
    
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
        response = requests.post(
            f"{self.base_url}/chat/completions",
            json=data,
            headers=headers
        )
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]
    
    def _stream_generate(self, headers: Dict, data: Dict) -> Generator[str, None, None]:
        """流式生成"""
        data["stream"] = True
        response = requests.post(
            f"{self.base_url}/chat/completions",
            json=data,
            headers=headers,
            stream=True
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
                        chunk = json_content['choices'][0]['delta'].get('content', '')
                        full_text += chunk
                        yield full_text
                    except:
                        pass


# 全局LLM客户端
llm_client = LLMClient()


class SummarizeTool(BaseTool):
    """总结工具"""
    
    name = "summarize"
    description = "Summarize chat messages to extract key points and conclusions"
    
    PROMPTS = {
        "zh": """请分析以下Telegram群组的聊天记录，提供一个全面的总结：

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

        "en": """Please analyze the following Telegram group chat history and provide a comprehensive summary:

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

        "ru": """Пожалуйста, проанализируйте следующую историю чата группы Telegram и предоставьте полное резюме:

{messages}

Пожалуйста, выведите в следующем формате:
## 📋 Обзор обсуждения
Кратко опишите, что все обсуждают

## 🎯 Ключевые моменты
- Перечислите основные точки зрения и информацию

## ✅ Выводы/Решения
- Если есть какие-либо выводы или решения, перечислите их

## 📝 Пункты действий
- Если упоминаются какие-либо задачи или пункты действий, перечислите их

Пожалуйста, выведите в формате Markdown."""
    }
    
    def execute(self, context: Dict, **kwargs) -> ToolResult:
        """同步执行"""
        try:
            messages = context.get("messages_text", "")
            language = context.get("language", "zh")
            
            if not messages:
                return ToolResult(success=False, output="", error="No messages to summarize")
            
            prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(messages=messages)
            result = llm_client.generate(prompt, stream=False)
            
            return ToolResult(success=True, output=result)
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
    
    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        """流式执行"""
        messages = context.get("messages_text", "")
        language = context.get("language", "zh")
        
        if not messages:
            yield "Error: No messages to summarize"
            return
        
        prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(messages=messages)
        
        try:
            for chunk in llm_client.generate(prompt, stream=True):
                yield chunk
        except Exception as e:
            yield f"Error: {str(e)}"


class SuggestTopicsTool(BaseTool):
    """建议话题工具"""
    
    name = "suggest_topics"
    description = "Suggest follow-up topics or questions based on chat content"
    
    PROMPTS = {
        "zh": """基于以下聊天记录，建议一些可以进一步探讨的话题或问题：

{messages}

请提供3-5个相关的后续话题或问题，格式如下：
## 💡 建议探讨的话题

1. **话题名称**
   - 简要说明为什么这个话题值得探讨

2. ...

请确保建议的话题与聊天内容相关且有价值。""",

        "en": """Based on the following chat history, suggest some topics or questions for further discussion:

{messages}

Please provide 3-5 relevant follow-up topics or questions in the following format:
## 💡 Suggested Topics for Discussion

1. **Topic Name**
   - Brief explanation of why this topic is worth exploring

2. ...

Please ensure the suggested topics are relevant to the chat content and valuable.""",

        "ru": """На основе следующей истории чата предложите несколько тем или вопросов для дальнейшего обсуждения:

{messages}

Пожалуйста, предложите 3-5 релевантных тем или вопросов в следующем формате:
## 💡 Предлагаемые темы для обсуждения

1. **Название темы**
   - Краткое объяснение, почему эту тему стоит изучить

2. ...

Убедитесь, что предложенные темы релевантны содержанию чата и имеют ценность."""
    }
    
    def execute(self, context: Dict, **kwargs) -> ToolResult:
        try:
            messages = context.get("messages_text", "")
            language = context.get("language", "zh")
            
            if not messages:
                return ToolResult(success=False, output="", error="No messages to analyze")
            
            prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(messages=messages)
            result = llm_client.generate(prompt, stream=False)
            
            return ToolResult(success=True, output=result)
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
    
    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        messages = context.get("messages_text", "")
        language = context.get("language", "zh")
        
        if not messages:
            yield "Error: No messages to analyze"
            return
        
        prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(messages=messages)
        
        try:
            for chunk in llm_client.generate(prompt, stream=True):
                yield chunk
        except Exception as e:
            yield f"Error: {str(e)}"


class AnalyzeToneTool(BaseTool):
    """分析语气/情感工具"""
    
    name = "analyze_tone"
    description = "Analyze the tone and sentiment of the chat"
    
    PROMPTS = {
        "zh": """请分析以下聊天记录的整体语气和情感：

{messages}

请按以下格式输出分析结果：
## 🎭 语气分析

### 整体情感
- 积极/中性/消极的程度评估

### 参与者情绪
- 分析主要参与者的情绪状态

### 讨论氛围
- 描述整体讨论的氛围（友好、紧张、专业、轻松等）

### 注意点
- 如果发现任何需要注意的情绪问题或潜在冲突，请指出

请用Markdown格式输出。""",

        "en": """Please analyze the overall tone and sentiment of the following chat:

{messages}

Please output the analysis in the following format:
## 🎭 Tone Analysis

### Overall Sentiment
- Assessment of positive/neutral/negative degree

### Participant Emotions
- Analysis of main participants' emotional states

### Discussion Atmosphere
- Describe the overall atmosphere (friendly, tense, professional, casual, etc.)

### Points of Attention
- If any emotional issues or potential conflicts are found, please point them out

Please output in Markdown format.""",

        "ru": """Пожалуйста, проанализируйте общий тон и настроение следующего чата:

{messages}

Пожалуйста, выведите анализ в следующем формате:
## 🎭 Анализ тона

### Общее настроение
- Оценка степени позитивности/нейтральности/негативности

### Эмоции участников
- Анализ эмоционального состояния основных участников

### Атмосфера обсуждения
- Опишите общую атмосферу (дружелюбная, напряженная, профессиональная, непринужденная и т.д.)

### Обратите внимание
- Если обнаружены какие-либо эмоциональные проблемы или потенциальные конфликты, укажите их

Пожалуйста, выведите в формате Markdown."""
    }
    
    def execute(self, context: Dict, **kwargs) -> ToolResult:
        try:
            messages = context.get("messages_text", "")
            language = context.get("language", "zh")
            
            if not messages:
                return ToolResult(success=False, output="", error="No messages to analyze")
            
            prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(messages=messages)
            result = llm_client.generate(prompt, stream=False)
            
            return ToolResult(success=True, output=result)
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
    
    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        messages = context.get("messages_text", "")
        language = context.get("language", "zh")
        
        if not messages:
            yield "Error: No messages to analyze"
            return
        
        prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(messages=messages)
        
        try:
            for chunk in llm_client.generate(prompt, stream=True):
                yield chunk
        except Exception as e:
            yield f"Error: {str(e)}"


class AnswerQuestionTool(BaseTool):
    """回答问题工具"""
    
    name = "answer_question"
    description = "Answer user questions based on chat history"
    
    PROMPTS = {
        "zh": """以下是来自Telegram群组「{chat_name}」的聊天记录：

{messages}

---

基于以上聊天记录，请回答用户的问题：{question}

要求：
1. 只基于聊天记录中的信息回答
2. 如果聊天记录中没有相关信息，请明确说明
3. 用Markdown格式输出
4. 如果引用了具体的消息，请标明来源""",

        "en": """Below is the chat history from Telegram group "{chat_name}":

{messages}

---

Based on the chat history above, please answer the user's question: {question}

Requirements:
1. Only answer based on information in the chat history
2. If there is no relevant information in the chat history, please state clearly
3. Output in Markdown format
4. If quoting specific messages, please indicate the source""",

        "ru": """Ниже приведена история чата из группы Telegram "{chat_name}":

{messages}

---

На основе истории чата выше, пожалуйста, ответьте на вопрос пользователя: {question}

Требования:
1. Отвечайте только на основе информации из истории чата
2. Если в истории чата нет соответствующей информации, пожалуйста, четко укажите это
3. Выводите в формате Markdown
4. При цитировании конкретных сообщений указывайте источник"""
    }
    
    def execute(self, context: Dict, **kwargs) -> ToolResult:
        try:
            messages = context.get("messages_text", "")
            chat_name = context.get("chat_name", "Unknown")
            question = kwargs.get("question", "")
            language = context.get("language", "zh")
            
            if not messages:
                return ToolResult(success=False, output="", error="No chat history available")
            if not question:
                return ToolResult(success=False, output="", error="No question provided")
            
            prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(
                messages=messages,
                chat_name=chat_name,
                question=question
            )
            result = llm_client.generate(prompt, stream=False)
            
            return ToolResult(success=True, output=result)
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
    
    def execute_stream(self, context: Dict, **kwargs) -> Generator[str, None, None]:
        messages = context.get("messages_text", "")
        chat_name = context.get("chat_name", "Unknown")
        question = kwargs.get("question", "")
        language = context.get("language", "zh")
        
        if not messages:
            yield "Error: No chat history available"
            return
        if not question:
            yield "Error: No question provided"
            return
        
        prompt = self.PROMPTS.get(language, self.PROMPTS["en"]).format(
            messages=messages,
            chat_name=chat_name,
            question=question
        )
        
        try:
            for chunk in llm_client.generate(prompt, stream=True):
                yield chunk
        except Exception as e:
            yield f"Error: {str(e)}"


class ToolRegistry:
    """工具注册表"""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._register_default_tools()
    
    def _register_default_tools(self):
        """注册默认工具"""
        self.register(SummarizeTool())
        self.register(SuggestTopicsTool())
        self.register(AnalyzeToneTool())
        self.register(AnswerQuestionTool())
    
    def register(self, tool: BaseTool):
        """注册工具"""
        self._tools[tool.name] = tool
    
    def get(self, name: str) -> Optional[BaseTool]:
        """获取工具"""
        return self._tools.get(name)
    
    def list_tools(self) -> List[Dict[str, str]]:
        """列出所有工具"""
        return [
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        ]
    
    def get_tools_description(self) -> str:
        """获取工具描述（用于Planner）"""
        descriptions = []
        for tool in self._tools.values():
            descriptions.append(f"- {tool.name}: {tool.description}")
        return "\n".join(descriptions)


# 全局工具注册表
tool_registry = ToolRegistry()
