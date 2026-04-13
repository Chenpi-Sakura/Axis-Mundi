"""
合规型智能体
"""
from .base import BaseAgent

class ComplianceAgent(BaseAgent):
    """法规审计型决策专家"""
    
    def __init__(self):
        super().__init__('compliance')
