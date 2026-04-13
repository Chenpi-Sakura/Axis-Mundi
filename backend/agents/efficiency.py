"""
效率型智能体
"""
from .base import BaseAgent

class EfficiencyAgent(BaseAgent):
    """激进效率型决策专家"""
    
    def __init__(self):
        super().__init__('efficiency')
