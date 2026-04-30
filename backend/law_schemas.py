"""
法律法规数据库 API 数据模型
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class RegulationItem(BaseModel):
    """法规列表项"""
    id: int
    title: str
    category: Optional[str] = None
    issuing_authority: Optional[str] = None
    issue_date: Optional[str] = None
    effective_date: Optional[str] = None
    summary: Optional[str] = None
    keywords: Optional[str] = None
    doc_number: Optional[str] = None
    created_at: Optional[str] = None


class RegulationDetail(RegulationItem):
    """法规详情"""
    content: Optional[str] = None


class SopItem(BaseModel):
    """SOP列表项"""
    id: int
    title: str
    category: Optional[str] = None
    department: Optional[str] = None
    version: Optional[str] = None
    summary: Optional[str] = None
    keywords: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SopDetail(SopItem):
    """SOP详情"""
    content: Optional[str] = None


class SearchRequest(BaseModel):
    """搜索请求"""
    keyword: Optional[str] = None
    category: Optional[str] = None
    fuzzy: bool = False
    limit: int = 20
    offset: int = 0


class SopSearchRequest(BaseModel):
    """SOP搜索请求"""
    keyword: Optional[str] = None
    category: Optional[str] = None
    department: Optional[str] = None
    fuzzy: bool = False
    limit: int = 20
    offset: int = 0


class SearchResponse(BaseModel):
    """搜索响应"""
    items: List
    total: int
    limit: int
    offset: int
