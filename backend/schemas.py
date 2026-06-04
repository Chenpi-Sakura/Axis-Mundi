"""
数据模型 - Pydantic schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class DecisionStartRequest(BaseModel):
    """启动决策请求"""
    scenario: str = Field(..., description="决策场景描述")
    context_data: Dict[str, Any] = Field(default_factory=dict, description="上下文数据")

class DecisionStartResponse(BaseModel):
    """启动决策响应"""
    decision_id: str
    status: str
    message: str

class AgentPlan(BaseModel):
    """智能体方案"""
    agent: str
    plan: str
    scores: Dict[str, float] = {}
    total_score: float = 0.0
    vote_count: int = 0
    voted_by: List[str] = []


class DecisionResult(BaseModel):
    """决策结果"""
    decision_id: str
    scenario: str
    status: str
    initial_plans: Dict[str, str] = {}
    revised_plans: Dict[str, str] = {}
    top_plans: List[AgentPlan] = []
    full_ranking: List[AgentPlan] = []
    votes: Dict[str, str] = {}
    vote_tally: Dict[str, int] = {}
    error_message: Optional[str] = None

class SSEEvent(BaseModel):
    """SSE 事件"""
    event: str
    data: Dict[str, Any]

class DecisionHistoryItem(BaseModel):
    """历史记录项"""
    id: str
    scenario: str
    status: str
    created_at: str
