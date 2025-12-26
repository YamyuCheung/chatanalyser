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
    enable_reflection: bool = True  # 是否启用反思学习
    max_iterations: int = 3         # 最大迭代次数
    stream_output: bool = True      # 是否流式输出
    use_lessons: bool = True        # 是否使用历史经验


class ChatAnalysisAgent:
    """
    聊天分析Agent
    
    主要入口类，整合所有组件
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
        设置聊天上下文
        
        Args:
            session_id: 会话ID
            chat_id: 聊天ID
            chat_name: 聊天名称
            messages: 消息列表 [{"sender": "xxx", "text": "xxx"}, ...]
            language: 语言
        """
        self.memory.set_chat_context(session_id, chat_id, chat_name, messages)
        self.memory.update_session(session_id, language=language)
        
        # 加载历史经验
        if self.config.use_lessons:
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
            "last_analysis": ctx.last_analysis
        }
    
    def analyze(self, session_id: str, 
                mode: str = "summarize") -> Generator[str, None, None]:
        """
        分析聊天记录
        
        Args:
            session_id: 会话ID
            mode: 分析模式 (summarize, suggest_topics, analyze_tone)
        
        Yields:
            流式输出的分析结果
        """
        context = self._build_context(session_id)
        
        if not context.get("messages_text"):
            yield "❌ 没有可分析的聊天记录"
            return
        
        # 更新模式
        self.memory.update_session(session_id, mode=mode)
        context["mode"] = mode
        
        # 根据模式选择工具
        tool = self.tools.get(mode)
        if not tool:
            tool = self.tools.get("summarize")
        
        # 流式执行
        full_output = ""
        for chunk in tool.execute_stream(context):
            full_output = chunk
            yield chunk
        
        # 保存分析结果
        self.memory.update_session(session_id, last_analysis=full_output)
        
        # 反思和学习（后台执行，不阻塞）
        if self.config.enable_reflection:
            plan = Plan(
                user_request=f"分析模式: {mode}",
                steps=[PlanStep(thought="", action=mode, action_input={}, observation=full_output)],
                final_answer=full_output,
                success=True
            )
            self.reflection.process(session_id, plan, context, enable_reflection=True)
    
    def ask(self, session_id: str, question: str) -> Generator[str, None, None]:
        """
        基于聊天记录回答问题
        
        Args:
            session_id: 会话ID
            question: 用户问题
        
        Yields:
            流式输出的回答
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
        if self.config.use_lessons:
            lessons_context = self.reflection.get_context_lessons(session_id, question)
            if lessons_context:
                context["lessons_hint"] = lessons_context
        
        # 使用回答工具
        tool = self.tools.get("answer_question")
        
        full_output = ""
        for chunk in tool.execute_stream(context, question=question):
            full_output = chunk
            yield chunk
        
        # 记录回答
        self.memory.add_conversation_turn(session_id, "assistant", full_output)
        
        # 反思和学习
        if self.config.enable_reflection:
            plan = Plan(
                user_request=question,
                steps=[PlanStep(thought="", action="answer_question", 
                              action_input={"question": question}, observation=full_output)],
                final_answer=full_output,
                success=True
            )
            self.reflection.process(session_id, plan, context, enable_reflection=True)
    
    def smart_respond(self, session_id: str, 
                      user_input: str) -> Generator[str, None, None]:
        """
        智能响应 - 自动判断意图并执行
        
        Args:
            session_id: 会话ID
            user_input: 用户输入
        
        Yields:
            流式输出的响应
        """
        context = self._build_context(session_id)
        
        if not context.get("messages_text"):
            yield "❌ 请先加载聊天记录"
            return
        
        # 使用规划器进行智能决策和执行
        plan = None
        for chunk in self.planner.plan_and_execute_stream(user_input, context):
            yield chunk
    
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
