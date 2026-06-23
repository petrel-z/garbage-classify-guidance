"""垃圾条目 schema。"""
from pydantic import BaseModel, Field


class ItemCreateReq(BaseModel):
    """后台新建条目请求。"""
    canonical_name: str = Field(..., min_length=1, max_length=64)
    city_id: int = Field(..., gt=0)
    category_id: int = Field(..., gt=0)
    definition: str = Field(..., min_length=5, max_length=500)
    processing_method: str = Field(..., min_length=5, max_length=500)
    disposal_notes: str = Field(default="", max_length=500)
    aliases: list[str] = Field(default_factory=list)


class ItemDetail(BaseModel):
    """前台返回的条目详情。"""
    id: int
    canonical_name: str
    city: str
    category: str
    category_color: str
    definition: str
    processing_method: str
    disposal_notes: str = ""
