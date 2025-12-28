"""
ReAct Planner - 推理和行动规划器 (Semantic Routing Version - Fixed)

修复说明：
1. 补全了 SYSTEM_PROMPT 中缺失的 English 和 Russian 提示词。
2. 补全了之前为空的 plan() 方法逻辑。
3. 保持了基于 Sentence Transformers 的语义路由功能。
"""

import json
import re
import numpy as np
from typing import Dict, List, Optional, Any, Generator
from dataclasses import dataclass, field
from enum import Enum

# 引入语义模型库
try:
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity
    # ==========================================
    # 🔥 全局初始化：加载多语言语义模型 🔥
    # ==========================================
    print("正在加载语义路由模型...")
    embedding_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    print("语义模型加载完成！")
except ImportError:
    print("警告: 未找到 sentence_transformers 或 sklearn，语义路由将不可用。")
    embedding_model = None

from .tools import tool_registry, llm_client, ToolResult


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
    # 修复：恢复完整的通过 Prompt，确保多语言支持正常工作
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

        "en": """You are an intelligent assistant specialized in analyzing Telegram chat history. You need to select appropriate tools based on user requests.

Available tools:
{tools}

Please reply in the following format:

Thought: Think about what the user needs and which tool to use
Action: Tool name (must be one of the tools listed above)
Action Input: {{"key": "value"}} (parameters in JSON format)

Or, if you can answer directly without tools:

Thought: I can answer this question directly
Action: final_answer
Action Input: {{"answer": "your answer"}}

Important rules:
1. Select only one tool at a time
2. Action must be a tool name or "final_answer"
3. Action Input must be valid JSON
4. If the user asks a general question not about chat history, answer directly""",

        "ru": """Вы интеллектуальный помощник, специализирующийся на анализе истории чата Telegram. Вам нужно выбрать подходящие инструменты на основе запросов пользователя.

Доступные инструменты:
{tools}

Пожалуйста, отвечайте в следующем формате:

Thought: Подумайте, что нужно пользователю и какой инструмент использовать
Action: Название инструмента (должно быть одним из перечисленных выше)
Action Input: {{"key": "value"}} (параметры в формате JSON)

Или, если вы можете ответить напрямую без инструментов:

Thought: Я могу ответить на этот вопрос напрямую
Action: final_answer
Action Input: {{"answer": "ваш ответ"}}

Важные правила:
1. Выбирайте только один инструмент за раз
2. Action должен быть названием инструмента или "final_answer"
3. Action Input должен быть валидным JSON
4. Если пользователь задает общий вопрос, не связанный с историей чата, отвечайте напрямую"""
    }

    def __init__(self, max_iterations: int = 5):
        self.max_iterations = max_iterations

        # =================================================
        # 🔥 定义标准意图锚点 (中/英/俄 三语对照) 🔥
        # =================================================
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

        # 预计算意图向量 (如果模型加载成功)
        self.intent_vectors = {}
        if embedding_model:
            for intent, examples in self.intent_examples.items():
                self.intent_vectors[intent] = embedding_model.encode(examples)

    def _get_system_prompt(self, language: str) -> str:
        """获取系统提示"""
        tools_desc = tool_registry.get_tools_description()
        # 默认回退到英文，因为英文是LLM理解最好的中间语言
        template = self.SYSTEM_PROMPT.get(language, self.SYSTEM_PROMPT["en"])
        return template.format(tools=tools_desc)

    def _parse_response(self, response: str) -> tuple[str, str, Dict]:
        thought = ""
        action = ""
        action_input = {}

        thought_match = re.search(r'Thought:\s*(.+?)(?=Action:|$)', response, re.DOTALL)
        if thought_match:
            thought = thought_match.group(1).strip()

        action_match = re.search(r'Action:\s*([a-zA-Z_]+)', response)
        if action_match:
            action = action_match.group(1).strip()

        input_match = re.search(r'Action Input:\s*(.*)', response, re.DOTALL)
        if input_match:
            raw_input = input_match.group(1).strip()
            # 移除Markdown代码块标记
            if "```" in raw_input:
                raw_input = re.sub(r'```json\s*', '', raw_input)
                raw_input = re.sub(r'```\s*', '', raw_input)

            # 提取 JSON 对象
            json_match = re.search(r'(\{.*\})', raw_input, re.DOTALL)
            if json_match:
                try:
                    action_input = json.loads(json_match.group(1))
                except json.JSONDecodeError:
                    try:
                        # 尝试修复单引号问题
                        action_input = json.loads(json_match.group(1).replace("'", '"'))
                    except:
                        pass

        return thought, action, action_input

    def _quick_decide(self, user_request: str, context: Dict) -> str:
        """
        🔥 智能语义路由 🔥
        """
        # 如果模型没加载（环境问题），回退到基于规则的简单判断
        if embedding_model is None:
            if '?' in user_request or '？' in user_request:
                return "answer_question"
            return "summarize"

        # 1. 计算用户输入的向量
        user_vec = embedding_model.encode([user_request])

        best_score = -1
        best_intent = "summarize"

        # 2. 与标准意图库比对
        for intent, vectors in self.intent_vectors.items():
            # 计算相似度矩阵
            scores = cosine_similarity(user_vec, vectors)
            max_score = np.max(scores) # 取最匹配的那一个例句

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
        """
        制定执行计划 (修复：从 planner_old.py 恢复了逻辑)
        """
        plan = Plan(user_request=user_request)
        language = context.get("language", "zh")

        # 构建初始提示
        prompt = f"""用户请求: {user_request}

当前上下文:
- 聊天群组: {context.get('chat_name', '未知')}
- 消息数量: {len(context.get('messages', []))}
- 是否有聊天记录: {'是' if context.get('messages_text') else '否'}

请分析用户需求并选择合适的工具。"""

        system_prompt = self._get_system_prompt(language)

        for i in range(self.max_iterations):
            try:
                # 调用LLM进行推理
                response = llm_client.generate(prompt, system_prompt=system_prompt, stream=False)

                # 解析响应
                thought, action, action_input = self._parse_response(response)

                step = PlanStep(
                    thought=thought,
                    action=action,
                    action_input=action_input
                )

                # 检查是否是最终答案
                if action == "final_answer":
                    plan.final_answer = action_input.get("answer", "")
                    plan.steps.append(step)
                    break

                # 执行工具
                tool = tool_registry.get(action)
                if tool:
                    result = tool.execute(context, **action_input)
                    step.observation = result.output if result.success else f"Error: {result.error}"

                    if result.success:
                        plan.final_answer = result.output
                        plan.steps.append(step)
                        break
                else:
                    step.observation = f"Unknown tool: {action}"

                plan.steps.append(step)

                # 更新提示，加入观察结果
                prompt += f"\n\nThought: {thought}\nAction: {action}\nAction Input: {json.dumps(action_input)}\nObservation: {step.observation}\n\n请继续。"

            except Exception as e:
                plan.success = False
                plan.error = str(e)
                break

        return plan

    def plan_and_execute_stream(self, user_request: str, context: Dict) -> Generator[str, None, Plan]:
        """流式规划与执行"""
        plan = Plan(user_request=user_request)

        # 1. 智能决策
        action = self._quick_decide(user_request, context)

        yield f"🔍 *AI 意图识别 (Semantic Routing): {action}*\n"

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
                error_msg = f"Error: {str(e)}"
                yield error_msg
                plan.error = error_msg
                plan.success = False
        else:
            yield "❌ 路由错误"


# 全局规划器
react_planner = ReActPlanner()