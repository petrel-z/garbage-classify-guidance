"""历史记录 schema。"""
from pydantic import BaseModel, Field


class HistoryItem(BaseModel):
    """历史列表中的一条。"""
    id: int
    query_type: str           # 'photo' | 'text'
    thumbnail: str | None = None
    preview: str = ""
    created_at: str           # ISO 8601


class HistoryListResp(BaseModel):
    """历史列表响应。"""
    total: int
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    items: list[HistoryItem] = Field(default_factory=list)
