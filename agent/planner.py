"""
ReAct Planner - 推理和行动规划器

实现ReAct (Reasoning + Acting) 循环：
1. Thought: 思考当前情况
2. Action: 选择并执行工具
3. Observation: 观察结果
"""

import json
import re
from typing import Dict, List, Optional, Any, Generator
from dataclasses import dataclass, field
from enum import Enum

from .tools import tool_registry, llm_client, ToolResult


class ActionType(Enum):
    """行动类型"""
    TOOL_CALL = "tool_call"
    FINAL_ANSWER = "final_answer"
    NEED_MORE_INFO = "need_more_info"


@dataclass
class PlanStep:
    """规划步骤"""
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
    """完整的执行计划"""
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
    """
    ReAct 规划器
    
    使用LLM进行推理，决定使用哪个工具，然后执行并观察结果
    """
    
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
3. Action Input必须是有效的JSON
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
    
    def __init__(self, max_iterations: int = 3):
        self.max_iterations = max_iterations
    
    def _get_system_prompt(self, language: str) -> str:
        """获取系统提示"""
        tools_desc = tool_registry.get_tools_description()
        template = self.SYSTEM_PROMPT.get(language, self.SYSTEM_PROMPT["en"])
        return template.format(tools=tools_desc)
    
    def _parse_response(self, response: str) -> tuple[str, str, Dict]:
        """解析LLM响应"""
        thought = ""
        action = ""
        action_input = {}
        
        # 提取Thought
        thought_match = re.search(r'Thought:\s*(.+?)(?=Action:|$)', response, re.DOTALL)
        if thought_match:
            thought = thought_match.group(1).strip()
        
        # 提取Action
        action_match = re.search(r'Action:\s*(\w+)', response)
        if action_match:
            action = action_match.group(1).strip()
        
        # 提取Action Input
        input_match = re.search(r'Action Input:\s*(\{.+?\})', response, re.DOTALL)
        if input_match:
            try:
                action_input = json.loads(input_match.group(1))
            except json.JSONDecodeError:
                # 尝试修复常见的JSON问题
                try:
                    fixed = input_match.group(1).replace("'", '"')
                    action_input = json.loads(fixed)
                except:
                    action_input = {"raw": input_match.group(1)}
        
        return thought, action, action_input
    
    def plan(self, user_request: str, context: Dict) -> Plan:
        """
        制定执行计划
        
        Args:
            user_request: 用户请求
            context: 上下文信息（包含messages_text, chat_name, language等）
        
        Returns:
            Plan: 执行计划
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
                    
                    # 如果工具执行成功，通常就可以返回结果了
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
        """
        规划并流式执行
        
        先快速决定使用哪个工具，然后流式执行
        """
        language = context.get("language", "zh")
        plan = Plan(user_request=user_request)
        
        # 快速决策：根据请求类型直接选择工具
        action = self._quick_decide(user_request, context)
        
        thought = f"用户请求: {user_request}, 选择工具: {action}"
        step = PlanStep(thought=thought, action=action, action_input={})
        
        tool = tool_registry.get(action)
        if tool:
            # 如果是回答问题，需要传入问题
            kwargs = {}
            if action == "answer_question":
                kwargs["question"] = user_request
            
            # 流式执行
            full_output = ""
            for chunk in tool.execute_stream(context, **kwargs):
                full_output = chunk
                yield chunk
            
            step.observation = full_output
            plan.final_answer = full_output
        else:
            error_msg = f"Unknown tool: {action}"
            step.observation = error_msg
            plan.error = error_msg
            plan.success = False
            yield error_msg
        
        plan.steps.append(step)
        return plan
    
    def _quick_decide(self, user_request: str, context: Dict) -> str:
        """
        快速决策：根据请求直接选择工具
        
        这是一个简化版本，用于流式场景
        """
        request_lower = user_request.lower()
        
        # 关键词匹配
        if any(kw in request_lower for kw in ['总结', '概述', '摘要', 'summary', 'summarize', 'резюме']):
            return "summarize"
        
        if any(kw in request_lower for kw in ['话题', '建议', 'topic', 'suggest', 'тем']):
            return "suggest_topics"
        
        if any(kw in request_lower for kw in ['语气', '情感', '情绪', 'tone', 'sentiment', 'emotion', 'тон', 'настроен']):
            return "analyze_tone"
        
        # 如果有问号或者看起来像问题，使用回答工具
        if '?' in user_request or '？' in user_request:
            return "answer_question"
        
        # 默认：如果是分析模式，使用总结；如果有问题，使用回答
        if context.get("mode") == "question":
            return "answer_question"
        
        return "summarize"


# 全局规划器
react_planner = ReActPlanner()
