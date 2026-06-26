"""后台管理专用 schema。"""
from pydantic import BaseModel, Field


class ItemVerifyReq(BaseModel):
    """审核 LLM 补全条目。"""
    verified: bool


class AliasAddReq(BaseModel):
    """为条目添加别名。"""
    alias_name: str = Field(..., min_length=1, max_length=64)


class FeedbackReplyReq(BaseModel):
    """管理员回复反馈。"""
    reply: str = Field(..., min_length=1, max_length=1000)


class StatsOverview(BaseModel):
    """仪表盘统计。"""
    total_users: int
    total_items: int
    total_feedbacks: int
    pending_items: int
