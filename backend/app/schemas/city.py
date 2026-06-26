"""城市 schema。"""
from pydantic import BaseModel


class CityItem(BaseModel):
    """一个城市的最小信息。"""
    id: int
    name: str
    code: str          # 'sh' / 'bj' / 'gz'
    enabled: bool = True


class CityCreateReq(BaseModel):
    """后台创建/更新城市请求。"""
    name: str
    code: str


class CityResp(BaseModel):
    """城市完整响应。"""
    id: int
    name: str
    code: str
    enabled: bool = True
    sort_order: int = 0
