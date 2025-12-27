"""
Agent - Telegram聊天分析智能助手

这是一个基于ReAct架构的智能Agent，用于分析Telegram聊天记录。

架构组件：
1. Session Memory - 会话记忆管理
2. ReAct Planner - 推理和行动规划
3. Tools - 工具集（summarize, suggest_topics, analyze_tone, answer_question）
4. Response Composer - 响应生成
5. Reflection & Lessons - 反思和经验学习
"""

from typing import Dict, List, Optional, Any, Generator
from dataclasses import dataclass

from .session_memory import SessionMemory, SessionContext, session_memory
from .tools import (
    BaseTool, ToolResult, ToolRegistry, tool_registry,
    SummarizeTool, SuggestTopicsTool, AnalyzeToneTool, AnswerQuestionTool,
    llm_client
)
from .planner import ReActPlanner, Plan, PlanStep, react_planner
from .composer import ResponseComposer, ComposerConstraints, response_composer
from .reflection import ReflectionAndLessons, Lesson, reflection_and_lessons


@dataclass
class AgentConfig:
    """Agent配置"""
    enable_reflection: bool = True       # 是否启用反思学习
    enable_react: bool = True            # 是否启用ReAct推理（设为False则直接调用工具）
    enable_lessons: bool = True          # 是否使用历史经验
    enable_compose: bool = True          # 是否启用响应后处理
    max_react_iterations: int = 3        # ReAct最大迭代次数
    stream_output: bool = True           # 是否流式输出


class ChatAnalysisAgent:
    """
    聊天分析Agent
    
    主要入口类，整合所有组件
    
    完整流程（对应架构图）：
    1. user_request + chat_history → Session Memory
    2. Session Memory → ReAct Planner (Thought → Action → Observation)
    3. ReAct Planner → Tools (run_tool → validate → context.add)
    4. Tools结果 → Final Response Compose (no_tool_names, human_tone)
    5. 最终结果 → Reflection & Lessons (llm.reflect → store_lessons)
    """
    
    def __init__(self, config: AgentConfig = None):
        self.config = config or AgentConfig()
        self.memory = session_memory
        self.planner = react_planner
        self.composer = response_composer
        self.reflection = reflection_and_lessons
        self.tools = tool_registry
    
    def set_chat_context(self, session_id: str, chat_id: int, 
                         chat_name: str, messages: List[Dict[str, str]],
                         language: str = "zh"):
        """
        设置聊天上下文（对应图中 Session Memory 初始化）
        
        session_context = {
            "chat_id": request.chat_id,
            "messages": fetch_messages(chat_id),
            "mode": request.endpoint,
            "lessons": load_past_lessons(chat_id),
        }
        """
        self.memory.set_chat_context(session_id, chat_id, chat_name, messages)
        self.memory.update_session(session_id, language=language)
        
        # 加载历史经验 (对应图中 load_past_lessons)
        if self.config.enable_lessons:
            lessons = self.reflection.lesson_store.load_chat_lessons(chat_id)
            if lessons:
                ctx = self.memory.get_session(session_id)
                if ctx:
                    ctx.lessons = lessons
    
    def _build_context(self, session_id: str) -> Dict:
        """构建工具执行上下文"""
        ctx = self.memory.get_or_create_session(session_id)
        
        return {
            "session_id": session_id,
            "chat_id": ctx.chat_id,
            "chat_name": ctx.chat_name,
            "messages": ctx.messages,
            "messages_text": self.memory.get_messages_text(session_id),
            "language": ctx.language,
            "mode": ctx.mode,
            "lessons": ctx.lessons,
            "last_analysis": ctx.last_analysis,
            "tool_results": []  # 用于存储工具执行结果
        }
    
    def _validate_result(self, result: str, action: str) -> tuple[bool, str]:
        """
        验证工具执行结果（对应图中 validate(result)）
        
        Returns:
            (is_valid, error_message)
        """
        if not result:
            return False, "工具返回空结果"
        
        if result.startswith("❌") or result.startswith("Error"):
            return False, result
        
        # 检查结果长度是否合理
        if len(result) < 10 and action not in ["final_answer"]:
            return False, "工具返回结果过短"
        
        return True, ""
    
    def _add_to_context(self, context: Dict, result: str, action: str):
        """
        将工具结果添加到上下文（对应图中 context.add(result)）
        """
        if "tool_results" not in context:
            context["tool_results"] = []
        
        context["tool_results"].append({
            "action": action,
            "result": result[:500],  # 截断避免过长
            "timestamp": __import__("datetime").datetime.now().isoformat()
        })
        
        # 同时更新到session memory
        session_id = context.get("session_id")
        if session_id:
            self.memory.update_session(session_id, last_analysis=result)
    
    def _compose_response(self, result: str, context: Dict) -> str:
        """
        使用Composer处理最终响应（对应图中 Final Response Compose）
        
        answer = llm.generate(
            prompt=render_template(context),
            constraints={"no_tool_names": True, "human_tone": True}
        )
        """
        if not self.config.enable_compose:
            return result
        
        # 创建一个Plan对象用于composer
        plan = Plan(
            user_request=context.get("mode", "analyze"),
            final_answer=result,
            success=True
        )
        
        # 应用约束条件
        constraints = ComposerConstraints(
            no_tool_names=True,    # 不显示工具名称
            human_tone=True,       # 使用人性化语气
            max_length=None,       # 不限制长度
            include_sources=False  # 不包含来源
        )
        
        composed = self.composer.compose(plan, context, constraints)
        return composed if composed else result
    
    def analyze(self, session_id: str, 
                mode: str = "summarize") -> Generator[str, None, None]:
        """
        分析聊天记录
        
        完整流程：
        1. 构建上下文 (Session Memory)
        2. 选择并执行工具 (Tools)
        3. 验证结果 (validate)
        4. 更新上下文 (context.add)
        5. 后处理响应 (Final Response Compose)
        6. 反思学习 (Reflection & Lessons)
        """
        context = self._build_context(session_id)
        
        if not context.get("messages_text"):
            yield "❌ 没有可分析的聊天记录"
            return
        
        # 更新模式
        self.memory.update_session(session_id, mode=mode)
        context["mode"] = mode
        
        # 获取相关历史经验作为提示
        if self.config.enable_lessons and context.get("lessons"):
            lessons_hint = self._format_lessons_hint(context["lessons"], mode)
            if lessons_hint:
                context["lessons_hint"] = lessons_hint
        
        # 根据模式选择工具
        tool = self.tools.get(mode)
        if not tool:
            tool = self.tools.get("summarize")
        
        # ===== 执行工具 (对应图中 result = run_tool(tool_name, args)) =====
        full_output = ""
        for chunk in tool.execute_stream(context):
            full_output = chunk
            yield chunk
        
        # ===== 验证结果 (对应图中 validate(result)) =====
        is_valid, error_msg = self._validate_result(full_output, mode)
        if not is_valid:
            print(f"[Agent] Validation warning: {error_msg}")
        
        # ===== 更新上下文 (对应图中 context.add(result)) =====
        self._add_to_context(context, full_output, mode)
        
        # ===== 后处理响应 (Final Response Compose - 流式模式下跳过) =====
        # 注：流式输出时无法进行后处理，因为内容已经发送给用户
        # 如果需要后处理，应该使用非流式模式
        
        # ===== 反思和学习 (对应图中 Reflection & Lessons) =====
        if self.config.enable_reflection and full_output and is_valid:
            self._do_reflection(session_id, f"分析模式: {mode}", mode, full_output, context)
    
    def ask(self, session_id: str, question: str) -> Generator[str, None, None]:
        """
        基于聊天记录回答问题
        """
        context = self._build_context(session_id)
        
        if not context.get("messages_text"):
            yield "❌ 请先分析聊天记录"
            return
        
        # 记录对话
        self.memory.add_conversation_turn(session_id, "user", question)
        self.memory.update_session(session_id, mode="question")
        context["mode"] = "question"
        
        # 获取相关历史经验
        if self.config.enable_lessons:
            lessons_hint = self.reflection.get_context_lessons(session_id, question)
            if lessons_hint:
                context["lessons_hint"] = lessons_hint
        
        # 使用回答工具
        tool = self.tools.get("answer_question")
        
        # ===== 执行工具 =====
        full_output = ""
        for chunk in tool.execute_stream(context, question=question):
            full_output = chunk
            yield chunk
        
        # ===== 验证结果 =====
        is_valid, error_msg = self._validate_result(full_output, "answer_question")
        
        # ===== 更新上下文 =====
        self._add_to_context(context, full_output, "answer_question")
        
        # 记录回答
        self.memory.add_conversation_turn(session_id, "assistant", full_output)
        
        # ===== 反思和学习 =====
        if self.config.enable_reflection and full_output and is_valid:
            self._do_reflection(session_id, question, "answer_question", full_output, context)
    
    def smart_respond(self, session_id: str, 
                      user_input: str) -> Generator[str, None, None]:
        """
        智能响应 - 使用ReAct循环自动判断意图并执行
        
        这是真正的ReAct模式：
        1. LLM思考用户需要什么 (Thought)
        2. 选择合适的工具 (Action)
        3. 执行工具并验证 (run_tool → validate → context.add)
        4. 观察结果 (Observation)
        5. 决定是否需要继续
        """
        context = self._build_context(session_id)
        
        if not context.get("messages_text"):
            yield "❌ 请先加载聊天记录"
            return
        
        # 记录用户输入
        self.memory.add_conversation_turn(session_id, "user", user_input)
        
        if self.config.enable_react:
            # 使用ReAct Planner进行智能决策
            yield from self._react_loop(session_id, user_input, context)
        else:
            # 简单模式：快速决策并执行
            yield from self._quick_respond(session_id, user_input, context)
    
    def _react_loop(self, session_id: str, user_input: str, 
                    context: Dict) -> Generator[str, None, None]:
        """
        ReAct循环实现
        
        Thought → Action → run_tool → validate → context.add → Observation → (repeat or finish)
        """
        language = context.get("language", "zh")
        
        # 构建初始提示
        system_prompt = self.planner._get_system_prompt(language)
        
        # 添加经验提示
        if self.config.enable_lessons:
            lessons_hint = self.reflection.get_context_lessons(session_id, user_input)
            if lessons_hint:
                system_prompt += f"\n\n{lessons_hint}"
        
        prompt = self._build_react_prompt(user_input, context)
        
        # 记录步骤
        steps: List[PlanStep] = []
        final_output = ""
        
        for iteration in range(self.config.max_react_iterations):
            # 1. 让LLM思考并决定行动 (Thought)
            try:
                response = llm_client.generate(prompt, system_prompt=system_prompt, stream=False)
            except Exception as e:
                yield f"❌ 推理错误: {str(e)}"
                return
            
            # 2. 解析响应
            thought, action, action_input = self.planner._parse_response(response)
            
            # 显示思考过程
            if thought:
                yield f"💭 *思考中...*\n\n"
            
            step = PlanStep(
                thought=thought,
                action=action,
                action_input=action_input
            )
            
            # 3. 检查是否是最终答案
            if action == "final_answer":
                final_output = action_input.get("answer", "")
                yield final_output
                steps.append(step)
                break
            
            # 4. 执行工具 (Action)
            tool = self.tools.get(action)
            if tool:
                yield f"🔧 *使用工具: {action}*\n\n"
                
                # 准备工具参数
                tool_kwargs = action_input.copy()
                if action == "answer_question" and "question" not in tool_kwargs:
                    tool_kwargs["question"] = user_input
                
                # ===== run_tool =====
                tool_output = ""
                for chunk in tool.execute_stream(context, **tool_kwargs):
                    tool_output = chunk
                    yield chunk
                
                # ===== validate(result) =====
                is_valid, error_msg = self._validate_result(tool_output, action)
                if not is_valid:
                    yield f"\n⚠️ 验证警告: {error_msg}\n"
                
                # ===== context.add(result) =====
                self._add_to_context(context, tool_output, action)
                
                step.observation = tool_output
                final_output = tool_output
                
                # 如果工具执行成功且有输出，可以结束循环
                if tool_output and is_valid and not self._needs_more_steps(user_input, tool_output):
                    steps.append(step)
                    break
            else:
                step.observation = f"未知工具: {action}"
                yield f"⚠️ 未知工具: {action}\n"
            
            steps.append(step)
            
            # 5. 更新提示，继续循环 (Observation → next Thought)
            prompt = self._update_react_prompt(prompt, thought, action, action_input, step.observation)
        
        # 记录回答
        if final_output:
            self.memory.add_conversation_turn(session_id, "assistant", final_output)
            
            # ===== Reflection & Lessons =====
            if self.config.enable_reflection:
                plan = Plan(
                    user_request=user_input,
                    steps=steps,
                    final_answer=final_output,
                    success=True
                )
                self.reflection.process(session_id, plan, context, enable_reflection=True)
    
    def _quick_respond(self, session_id: str, user_input: str,
                       context: Dict) -> Generator[str, None, None]:
        """快速响应模式（不使用ReAct循环）"""
        # 快速决策
        action = self.planner._quick_decide(user_input, context)
        
        tool = self.tools.get(action)
        if tool:
            kwargs = {}
            if action == "answer_question":
                kwargs["question"] = user_input
            
            full_output = ""
            for chunk in tool.execute_stream(context, **kwargs):
                full_output = chunk
                yield chunk
            
            # 验证和更新上下文
            is_valid, _ = self._validate_result(full_output, action)
            self._add_to_context(context, full_output, action)
            
            self.memory.add_conversation_turn(session_id, "assistant", full_output)
        else:
            yield f"❌ 无法处理您的请求"
    
    def _build_react_prompt(self, user_input: str, context: Dict) -> str:
        """构建ReAct提示"""
        return f"""用户请求: {user_input}

当前上下文:
- 聊天群组: {context.get('chat_name', '未知')}
- 消息数量: {len(context.get('messages', []))}
- 是否有聊天记录: {'是' if context.get('messages_text') else '否'}
- 上次分析结果: {'有' if context.get('last_analysis') else '无'}

请分析用户需求并选择合适的工具。"""
    
    def _update_react_prompt(self, prompt: str, thought: str, action: str,
                             action_input: Dict, observation: str) -> str:
        """更新ReAct提示（添加上一轮的结果）"""
        import json
        return f"""{prompt}

Thought: {thought}
Action: {action}
Action Input: {json.dumps(action_input, ensure_ascii=False)}
Observation: {observation[:500]}...

基于以上观察结果，请继续。如果已经完成用户请求，请使用 final_answer 返回结果。"""
    
    def _needs_more_steps(self, user_input: str, tool_output: str) -> bool:
        """判断是否需要更多步骤"""
        # 简单实现：如果输出足够长且包含有用信息，则认为已完成
        if len(tool_output) > 100:
            return False
        
        # 如果输出是错误信息，可能需要更多步骤
        if tool_output.startswith("❌") or tool_output.startswith("Error"):
            return True
        
        return False
    
    def _format_lessons_hint(self, lessons: List[Dict], current_mode: str) -> str:
        """格式化经验提示"""
        relevant = [l for l in lessons if l.get("action_taken") == current_mode][:3]
        if not relevant:
            return ""
        
        hints = ["💡 基于过去的经验:"]
        for lesson in relevant:
            insight = lesson.get("insight", "")
            if insight:
                hints.append(f"  - {insight}")
        
        return "\n".join(hints)
    
    def _do_reflection(self, session_id: str, user_request: str, 
                       action: str, output: str, context: Dict):
        """
        执行反思和学习（对应图中 Reflection & Lessons）
        
        review = llm.reflect(plan, actions, answer)
        store_lessons(chat_id, review)
        """
        try:
            plan = Plan(
                user_request=user_request,
                steps=[PlanStep(
                    thought="",
                    action=action,
                    action_input={},
                    observation=output
                )],
                final_answer=output,
                success=True
            )
            # 调用反思引擎并存储经验
            self.reflection.process(session_id, plan, context, enable_reflection=True)
        except Exception as e:
            # 反思失败不影响主流程
            print(f"[Agent] Reflection error: {e}")
    
    def get_session_info(self, session_id: str) -> Dict:
        """获取会话信息"""
        ctx = self.memory.get_session(session_id)
        if not ctx:
            return {}
        
        return {
            "chat_id": ctx.chat_id,
            "chat_name": ctx.chat_name,
            "message_count": len(ctx.messages),
            "language": ctx.language,
            "mode": ctx.mode,
            "has_analysis": bool(ctx.last_analysis),
            "lesson_count": len(ctx.lessons),
            "conversation_turns": len(ctx.conversation_history)
        }
    
    def clear_session(self, session_id: str):
        """清除会话"""
        self.memory.clear_session(session_id)


# 创建默认Agent实例
default_agent = ChatAnalysisAgent()


# 导出
__all__ = [
    # 主类
    'ChatAnalysisAgent',
    'AgentConfig',
    'default_agent',
    
    # Session Memory
    'SessionMemory',
    'SessionContext',
    'session_memory',
    
    # Tools
    'BaseTool',
    'ToolResult',
    'ToolRegistry',
    'tool_registry',
    'SummarizeTool',
    'SuggestTopicsTool',
    'AnalyzeToneTool',
    'AnswerQuestionTool',
    'llm_client',
    
    # Planner
    'ReActPlanner',
    'Plan',
    'PlanStep',
    'react_planner',
    
    # Composer
    'ResponseComposer',
    'ComposerConstraints',
    'response_composer',
    
    # Reflection
    'ReflectionAndLessons',
    'Lesson',
    'reflection_and_lessons',
]
