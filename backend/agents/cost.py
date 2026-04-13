"""
成本型智能体
"""
from .base import BaseAgent

class CostAgent(BaseAgent):
    """成本权衡型决策专家"""
    
    def __init__(self):
        super().__init__('cost')
