"""反馈 schema。"""
from pydantic import BaseModel, Field


class FeedbackCreateReq(BaseModel):
    """前台提交反馈。"""
    content: str = Field(..., min_length=1, max_length=500)
    contact: str | None = Field(None, max_length=64)
