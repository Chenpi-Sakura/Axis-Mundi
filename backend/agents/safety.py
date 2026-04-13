"""
安全型智能体
"""
from .base import BaseAgent

class SafetyAgent(BaseAgent):
    """稳健安全型决策专家"""
    
    def __init__(self):
        super().__init__('safety')
