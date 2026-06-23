"""Schema 聚合导出。"""
from app.schemas.auth import LoginReq, RegisterReq, TokenResp
from app.schemas.city import CityItem
from app.schemas.feedback import FeedbackCreateReq
from app.schemas.history import HistoryItem, HistoryListResp
from app.schemas.item import ItemCreateReq, ItemDetail
from app.schemas.llm_outputs import (
    ItemCompletionOutput,
    NormalizationOutput,
    VLItem,
    VLOutput,
)
from app.schemas.recognition import RecognizeImageResp, RecognizeTextReq

__all__ = [
    "LoginReq", "RegisterReq", "TokenResp",
    "CityItem",
    "FeedbackCreateReq",
    "HistoryItem", "HistoryListResp",
    "ItemCreateReq", "ItemDetail",
    "ItemCompletionOutput", "NormalizationOutput", "VLItem", "VLOutput",
    "RecognizeImageResp", "RecognizeTextReq",
]
