"""城市 schema。"""
from pydantic import BaseModel


class CityItem(BaseModel):
    """一个城市的最小信息。"""
    id: int
    name: str
    code: str          # 'sh' / 'bj' / 'gz'
    enabled: bool = True
