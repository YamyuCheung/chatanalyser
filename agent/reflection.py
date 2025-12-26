"""
Reflection & Lessons - 反思和经验学习模块

负责：
1. 对执行结果进行反思
2. 提取有价值的经验
3. 存储和加载历史经验
"""

import json
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, asdict

from .planner import Plan
from .tools import llm_client
from .session_memory import session_memory


@dataclass
class Lesson:
    """一条经验"""
    chat_id: Optional[int]
    chat_name: str
    user_request: str
    action_taken: str
    outcome: str  # success, partial, failed
    insight: str  # 从这次交互学到的
    improvement: str  # 可以改进的地方
    created_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict:
        return asdict(self)


class ReflectionEngine:
    """
    反思引擎
    
    分析执行结果，提取经验教训
    """
    
    REFLECTION_PROMPTS = {
        "zh": """请分析以下交互过程，提取有价值的经验：

用户请求: {user_request}
执行的操作: {actions}
最终回答: {answer}

请以JSON格式回复，包含以下字段：
{{
    "outcome": "success/partial/failed",
    "insight": "从这次交互中学到的关键点",
    "improvement": "下次可以改进的地方",
    "user_intent": "用户真正想要什么",
    "key_patterns": ["识别出的关键模式或特征"]
}}

只返回JSON，不要其他内容。""",

        "en": """Please analyze the following interaction and extract valuable lessons:

User request: {user_request}
Actions taken: {actions}
Final answer: {answer}

Please reply in JSON format with the following fields:
{{
    "outcome": "success/partial/failed",
    "insight": "Key points learned from this interaction",
    "improvement": "Areas that can be improved next time",
    "user_intent": "What the user really wanted",
    "key_patterns": ["Key patterns or features identified"]
}}

Return only JSON, nothing else.""",

        "ru": """Пожалуйста, проанализируйте следующее взаимодействие и извлеките ценные уроки:

Запрос пользователя: {user_request}
Предпринятые действия: {actions}
Окончательный ответ: {answer}

Пожалуйста, ответьте в формате JSON со следующими полями:
{{
    "outcome": "success/partial/failed",
    "insight": "Ключевые моменты, извлеченные из этого взаимодействия",
    "improvement": "Области, которые можно улучшить в следующий раз",
    "user_intent": "Что на самом деле хотел пользователь",
    "key_patterns": ["Выявленные ключевые закономерности или особенности"]
}}

Верните только JSON, ничего больше."""
    }
    
    def __init__(self):
        pass
    
    def reflect(self, plan: Plan, actions: List[str], answer: str,
                context: Dict) -> Dict[str, Any]:
        """
        反思执行过程
        
        Args:
            plan: 执行计划
            actions: 执行的动作列表
            answer: 最终答案
            context: 上下文
        
        Returns:
            反思结果
        """
        language = context.get("language", "zh")
        
        # 构建反思提示
        actions_str = "\n".join([f"- {a}" for a in actions]) if actions else "无"
        
        prompt = self.REFLECTION_PROMPTS.get(
            language, self.REFLECTION_PROMPTS["en"]
        ).format(
            user_request=plan.user_request,
            actions=actions_str,
            answer=answer[:500] if answer else "无"  # 截断避免太长
        )
        
        try:
            response = llm_client.generate(prompt, stream=False)
            
            # 尝试解析JSON
            # 清理可能的markdown代码块标记
            response = response.strip()
            if response.startswith("```"):
                response = response.split("\n", 1)[1]
            if response.endswith("```"):
                response = response.rsplit("```", 1)[0]
            response = response.strip()
            
            result = json.loads(response)
            return result
            
        except json.JSONDecodeError:
            # 如果解析失败，返回基本结构
            return {
                "outcome": "success" if plan.success else "failed",
                "insight": "执行完成",
                "improvement": "",
                "user_intent": plan.user_request,
                "key_patterns": []
            }
        except Exception as e:
            return {
                "outcome": "failed",
                "insight": f"反思过程出错: {str(e)}",
                "improvement": "",
                "user_intent": plan.user_request,
                "key_patterns": []
            }
    
    def create_lesson(self, plan: Plan, reflection: Dict, 
                      context: Dict) -> Lesson:
        """
        创建经验记录
        """
        actions = [step.action for step in plan.steps]
        
        return Lesson(
            chat_id=context.get("chat_id"),
            chat_name=context.get("chat_name", ""),
            user_request=plan.user_request,
            action_taken=", ".join(actions),
            outcome=reflection.get("outcome", "unknown"),
            insight=reflection.get("insight", ""),
            improvement=reflection.get("improvement", "")
        )


class LessonStore:
    """
    经验存储
    
    管理经验的存储和检索
    """
    
    def __init__(self):
        pass
    
    def store_lesson(self, session_id: str, lesson: Lesson):
        """存储经验"""
        session_memory.add_lesson(session_id, lesson.to_dict())
    
    def get_relevant_lessons(self, session_id: str, query: str,
                            limit: int = 5) -> List[Dict]:
        """获取相关经验"""
        return session_memory.get_relevant_lessons(session_id, query, limit)
    
    def load_chat_lessons(self, chat_id: int) -> List[Dict]:
        """加载特定聊天的历史经验"""
        return session_memory.load_past_lessons(chat_id)


class ReflectionAndLessons:
    """
    反思和经验学习的主类
    
    整合反思引擎和经验存储
    """
    
    def __init__(self):
        self.reflection_engine = ReflectionEngine()
        self.lesson_store = LessonStore()
    
    def process(self, session_id: str, plan: Plan, context: Dict,
                enable_reflection: bool = True) -> Optional[Lesson]:
        """
        处理执行结果，进行反思并存储经验
        
        Args:
            session_id: 会话ID
            plan: 执行计划
            context: 上下文
            enable_reflection: 是否启用反思（可选关闭以节省API调用）
        
        Returns:
            创建的经验记录（如果有）
        """
        if not enable_reflection:
            return None
        
        # 只对成功的或部分成功的执行进行反思
        if not plan.final_answer:
            return None
        
        try:
            # 提取动作列表
            actions = [step.action for step in plan.steps]
            
            # 进行反思
            reflection = self.reflection_engine.reflect(
                plan, actions, plan.final_answer, context
            )
            
            # 创建经验
            lesson = self.reflection_engine.create_lesson(plan, reflection, context)
            
            # 存储经验
            self.lesson_store.store_lesson(session_id, lesson)
            
            return lesson
            
        except Exception as e:
            print(f"[ReflectionAndLessons] Error: {e}")
            return None
    
    def get_context_lessons(self, session_id: str, query: str) -> str:
        """
        获取相关经验作为上下文
        
        Returns:
            格式化的经验文本
        """
        lessons = self.lesson_store.get_relevant_lessons(session_id, query)
        
        if not lessons:
            return ""
        
        lines = ["过去的相关经验："]
        for i, lesson in enumerate(lessons, 1):
            lines.append(f"{i}. 请求: {lesson.get('user_request', '')}")
            lines.append(f"   洞察: {lesson.get('insight', '')}")
        
        return "\n".join(lines)


# 全局实例
reflection_and_lessons = ReflectionAndLessons()
