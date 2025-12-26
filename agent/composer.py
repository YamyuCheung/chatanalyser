"""
Response Composer - 最终响应生成器

负责将Agent的输出组合成用户友好的最终响应
包含模板渲染和约束处理
"""

import re
from typing import Dict, Optional
from dataclasses import dataclass

from .planner import Plan
from .tools import llm_client


@dataclass
class ComposerConstraints:
    """响应生成约束"""
    no_tool_names: bool = True      # 不显示工具名称
    human_tone: bool = True         # 使用人性化语气
    max_length: Optional[int] = None  # 最大长度限制
    include_sources: bool = False   # 是否包含来源引用
    format: str = "markdown"        # 输出格式


class ResponseComposer:
    """
    响应生成器
    
    功能：
    1. 模板渲染
    2. 后处理（移除工具名称、调整语气等）
    3. 格式化输出
    """
    
    TONE_ADJUSTMENT_PROMPTS = {
        "zh": """请将以下分析结果改写成更加友好、自然的语气，就像一个朋友在跟你聊天一样：

{content}

要求：
1. 保持所有重要信息
2. 使用更口语化的表达
3. 适当添加一些过渡词
4. 保持Markdown格式""",

        "en": """Please rewrite the following analysis in a more friendly and natural tone, as if a friend is chatting with you:

{content}

Requirements:
1. Keep all important information
2. Use more conversational expressions
3. Add appropriate transition words
4. Maintain Markdown format""",

        "ru": """Пожалуйста, перепишите следующий анализ в более дружелюбном и естественном тоне, как будто друг общается с вами:

{content}

Требования:
1. Сохраните всю важную информацию
2. Используйте более разговорные выражения
3. Добавьте соответствующие переходные слова
4. Сохраните формат Markdown"""
    }
    
    def __init__(self):
        pass
    
    def compose(self, plan: Plan, context: Dict, 
                constraints: ComposerConstraints = None) -> str:
        """
        组合最终响应
        
        Args:
            plan: 执行计划
            context: 上下文
            constraints: 约束条件
        
        Returns:
            str: 最终响应
        """
        if constraints is None:
            constraints = ComposerConstraints()
        
        # 获取原始输出
        content = plan.final_answer
        
        if not content:
            return self._get_error_message(plan, context)
        
        # 应用约束
        if constraints.no_tool_names:
            content = self._remove_tool_references(content)
        
        if constraints.human_tone:
            # 对于简短的响应，不需要调整语气
            if len(content) > 500:
                content = self._adjust_tone(content, context.get("language", "zh"))
        
        if constraints.max_length and len(content) > constraints.max_length:
            content = self._truncate(content, constraints.max_length)
        
        return content
    
    def _remove_tool_references(self, content: str) -> str:
        """移除工具引用"""
        # 移除可能的工具名称引用
        patterns = [
            r'\[使用工具:.*?\]',
            r'\[Tool:.*?\]',
            r'\[Инструмент:.*?\]',
            r'通过.*?工具',
            r'Using.*?tool',
            r'Используя.*?инструмент',
        ]
        
        for pattern in patterns:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)
        
        return content.strip()
    
    def _adjust_tone(self, content: str, language: str) -> str:
        """调整语气（可选，需要额外的LLM调用）"""
        # 注意：这会增加延迟，仅在必要时使用
        # 对于大多数情况，工具本身的输出已经足够友好
        return content
        
        # 如果需要启用语气调整，取消下面的注释：
        # try:
        #     prompt = self.TONE_ADJUSTMENT_PROMPTS.get(
        #         language, self.TONE_ADJUSTMENT_PROMPTS["en"]
        #     ).format(content=content)
        #     return llm_client.generate(prompt, stream=False)
        # except:
        #     return content
    
    def _truncate(self, content: str, max_length: int) -> str:
        """截断内容"""
        if len(content) <= max_length:
            return content
        
        # 尝试在句子边界截断
        truncated = content[:max_length]
        last_period = max(
            truncated.rfind('。'),
            truncated.rfind('.'),
            truncated.rfind('！'),
            truncated.rfind('!'),
            truncated.rfind('\n')
        )
        
        if last_period > max_length * 0.7:
            truncated = truncated[:last_period + 1]
        
        return truncated + "\n\n... (内容已截断)"
    
    def _get_error_message(self, plan: Plan, context: Dict) -> str:
        """获取错误消息"""
        language = context.get("language", "zh")
        
        messages = {
            "zh": "抱歉，处理您的请求时出现了问题。",
            "en": "Sorry, there was an issue processing your request.",
            "ru": "Извините, при обработке вашего запроса возникла проблема."
        }
        
        base_msg = messages.get(language, messages["en"])
        
        if plan.error:
            return f"{base_msg}\n\n错误详情: {plan.error}"
        
        return base_msg
    
    def render_template(self, template: str, context: Dict) -> str:
        """
        渲染模板
        
        支持简单的变量替换：{variable_name}
        """
        result = template
        for key, value in context.items():
            placeholder = "{" + key + "}"
            if placeholder in result:
                result = result.replace(placeholder, str(value))
        return result


# 全局响应生成器
response_composer = ResponseComposer()
