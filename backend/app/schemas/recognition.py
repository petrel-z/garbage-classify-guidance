"""识别接口 schema（请求/响应外壳）。"""
from pydantic import BaseModel, Field


class RecognizeTextReq(BaseModel):
    """文字查询请求。"""
    text: str = Field(..., min_length=1, max_length=20)
    city_id: int = Field(..., gt=0)


class RecognizeImageResp(BaseModel):
    """拍照识别响应（M7 会接真实 Pipeline，这里只是外壳）。"""
    query_type: str = "photo"
    city: str
    items: list[dict] = Field(default_factory=list)
    recognition_time_ms: int = 0
    history_id: int | None = None
