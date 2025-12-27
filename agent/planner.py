"""
ReAct Planner - 推理和行动规划器 (Semantic Routing Version)

特性：
1. 使用语义向量模型 (Sentence Transformers) 进行智能路由
2. 完美支持 中文/英文/俄文 混合理解
3. 抛弃硬编码关键词，基于意图相似度判断
"""

import json
import re
import numpy as np
from typing import Dict, List, Optional, Any, Generator
from dataclasses import dataclass, field
from enum import Enum

# 引入语义模型库
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from .tools import tool_registry, llm_client, ToolResult

# ==========================================
# 🔥 全局初始化：加载多语言语义模型 🔥
# ==========================================
# 使用 'paraphrase-multilingual-MiniLM-L12-v2' 
# 它是目前最轻量且对 中/英/俄 支持最好的模型
print("正在加载语义路由模型...")
embedding_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
print("语义模型加载完成！")


class ActionType(Enum):
    TOOL_CALL = "tool_call"
    FINAL_ANSWER = "final_answer"
    NEED_MORE_INFO = "need_more_info"


@dataclass
class PlanStep:
    thought: str
    action: str
    action_input: Dict[str, Any]
    observation: str = ""

    def to_dict(self) -> Dict:
        return {
            "thought": self.thought,
            "action": self.action,
            "action_input": self.action_input,
            "observation": self.observation
        }


@dataclass
class Plan:
    user_request: str
    steps: List[PlanStep] = field(default_factory=list)
    final_answer: str = ""
    success: bool = True
    error: Optional[str] = None

    def to_dict(self) -> Dict:
        return {
            "user_request": self.user_request,
            "steps": [s.to_dict() for s in self.steps],
            "final_answer": self.final_answer,
            "success": self.success,
            "error": self.error
        }


class ReActPlanner:
    SYSTEM_PROMPT = {
        "zh": """你是一个智能助手，专门分析Telegram聊天记录。你需要根据用户的请求，选择合适的工具来完成任务。

可用的工具：
{tools}

请按照以下格式回复：

Thought: 思考用户需要什么，应该使用哪个工具
Action: 工具名称（必须是上面列出的工具之一）
Action Input: {{"key": "value"}}（JSON格式的参数）

或者，如果你可以直接回答而不需要工具：

Thought: 我可以直接回答这个问题
Action: final_answer
Action Input: {{"answer": "你的回答"}}

重要规则：
1. 每次只选择一个工具
2. Action必须是工具名称或"final_answer"
3. Action Input必须是有效的JSON，不要使用Markdown代码块
4. 如果用户问的是一般问题而不是关于聊天记录的，直接回答即可""",
        # (为节省篇幅，省略 en 和 ru 的 prompt，保持原样即可)
        "en": "...", "ru": "..."
    }

    def __init__(self, max_iterations: int = 5):
        self.max_iterations = max_iterations

        # =================================================
        # 🔥 定义标准意图锚点 (中/英/俄 三语对照) 🔥
        # =================================================
        # 不需要穷举所有词，只要列出几个典型的“例句”即可
        # 模型会自动理解“相似”的话
        self.intent_examples = {
            "answer_question": [
                # 查人/查事/查细节
                "Who is the admin?", "What did they say about the exam?", "Find details.",
                "关于群主说了什么？", "查找具体的细节", "谁是管理员？", "有什么结论？",
                "Кто админ?", "Что они сказали об экзамене?", "Найти детали.", "Кто главный?"
            ],
            "summarize": [
                # 通用总结
                "Summarize the chat.", "Give me a brief overview.", "TLDR",
                "总结一下聊天记录", "帮我概括大意", "生成摘要", "有什么新鲜事",
                "Резюмируйте чат.", "Дайте краткий обзор.", "Итоги обсуждения."
            ],
            "suggest_topics": [
                # 话题建议
                "What should we talk about?", "Suggest some topics.", "Discussion ideas.",
                "建议一些话题", "有什么可以聊的？", "推荐讨论主题",
                "О чем нам поговорить?", "Предложите темы.", "Идеи для обсуждения."
            ],
            "analyze_tone": [
                # 情感/语气
                "What is the tone?", "Is everyone angry?", "Analyze sentiment.",
                "分析一下语气", "大家情绪怎么样？", "情感分析", "群里气氛如何",
                "Какой тон?", "Все злятся?", "Анализ настроения."
            ]
        }

        # 预计算意图向量 (启动时运行一次，后续极快)
        self.intent_vectors = {}
        for intent, examples in self.intent_examples.items():
            self.intent_vectors[intent] = embedding_model.encode(examples)

    def _get_system_prompt(self, language: str) -> str:
        tools_desc = tool_registry.get_tools_description()
        template = self.SYSTEM_PROMPT.get(language, self.SYSTEM_PROMPT["zh"])
        return template.format(tools=tools_desc)

    def _parse_response(self, response: str) -> tuple[str, str, Dict]:
        thought = ""
        action = ""
        action_input = {}

        thought_match = re.search(r'Thought:\s*(.+?)(?=Action:|$)', response, re.DOTALL)
        if thought_match: thought = thought_match.group(1).strip()

        action_match = re.search(r'Action:\s*([a-zA-Z_]+)', response)
        if action_match: action = action_match.group(1).strip()

        input_match = re.search(r'Action Input:\s*(.*)', response, re.DOTALL)
        if input_match:
            raw_input = input_match.group(1).strip()
            if "```" in raw_input:
                raw_input = re.sub(r'```json\s*', '', raw_input)
                raw_input = re.sub(r'```\s*', '', raw_input)

            json_match = re.search(r'(\{.*\})', raw_input, re.DOTALL)
            if json_match:
                try:
                    action_input = json.loads(json_match.group(1))
                except:
                    try:
                        action_input = json.loads(json_match.group(1).replace("'", '"'))
                    except:
                        pass
        return thought, action, action_input

    def _quick_decide(self, user_request: str, context: Dict) -> str:
        """
        🔥 智能语义路由 🔥
        """
        # 1. 计算用户输入的向量
        user_vec = embedding_model.encode([user_request])

        best_score = -1
        best_intent = "summarize"

        # 2. 与标准意图库比对
        for intent, vectors in self.intent_vectors.items():
            # 计算相似度矩阵
            scores = cosine_similarity(user_vec, vectors)
            max_score = np.max(scores)  # 取最匹配的那一个例句

            # 调试信息 (正式上线可注释掉)
            # print(f"Intent: {intent}, Score: {max_score:.4f}")

            if max_score > best_score:
                best_score = max_score
                best_intent = intent

        # 3. 阈值判断 (防止瞎匹配)
        # 0.35 是一个经验值，低于这个值说明用户可能在闲聊，或者意图很不明确
        if best_score < 0.35:
            if '?' in user_request or '？' in user_request:
                return "answer_question"
            # 默认回退到总结
            return "summarize"

        return best_intent

    def plan(self, user_request: str, context: Dict) -> Plan:
        # ... (保持原有的 plan 方法代码不变) ...
        # (为节省篇幅，这里复用之前你已有的 plan 方法代码)
        pass

    def plan_and_execute_stream(self, user_request: str, context: Dict) -> Generator[str, None, Plan]:
        """流式规划与执行"""
        plan = Plan(user_request=user_request)

        # 1. 智能决策
        action = self._quick_decide(user_request, context)

        yield f"🔍 *AI 意图识别: {action}*\n"

        thought = f"Semantic Routing -> {action}"
        step = PlanStep(thought=thought, action=action, action_input={})

        # 2. 参数注入
        kwargs = {}
        if action == "answer_question":
            kwargs["question"] = user_request
        elif action == "summarize":
            # 关键：支持定向总结
            kwargs["instruction"] = user_request

        tool = tool_registry.get(action)
        if tool:
            try:
                full_output = ""
                for chunk in tool.execute_stream(context, **kwargs):
                    full_output = chunk
                    yield chunk

                step.observation = "Success"
                plan.final_answer = full_output
                plan.steps.append(step)
                return plan
            except Exception as e:
                yield f"Error: {str(e)}"
        else:
            yield "❌ 路由错误"


# 全局规划器
react_planner = ReActPlanner()