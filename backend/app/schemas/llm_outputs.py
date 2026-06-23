"""LLM 输出强校验 Schema。

所有 LLM 调用点都用 call_with_schema(prompt, schema_model) 走 Pydantic 校验。
category_code 必须是合法 4 分类之一，越界直接抛错（CLAUDE.md 硬规则）。
"""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# ===== ① VL 图像识别 =====

class VLItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=32)
    confidence: float = Field(..., ge=0.0, le=1.0)


class VLOutput(BaseModel):
    """VL 识别输出：图里所有识别到的物体。

    items 允许为空（VL 客户端语义层会把空 list 转为 VLRecognitionError）。
    """
    items: list[VLItem] = Field(..., max_length=10)


# ===== ② 名称规范化 =====

class NormalizationOutput(BaseModel):
    """名称规范化输出：与输入等长，按顺序对应。"""
    canonical_names: list[str] = Field(..., min_length=1, max_length=10)

    @field_validator("canonical_names")
    @classmethod
    def _check_each_length(cls, v: list[str]) -> list[str]:
        for name in v:
            if not (1 <= len(name) <= 32):
                raise ValueError(f"规范名长度越界: {name!r}")
        return v


# ===== ④ 条目详情补全 =====

CATEGORY_CODES = ("recyclable", "hazardous", "wet", "dry")


class ItemCompletionOutput(BaseModel):
    """条目详情补全输出。"""
    category_code: Literal["recyclable", "hazardous", "wet", "dry"]
    definition: str = Field(..., min_length=5, max_length=500)
    processing_method: str = Field(..., min_length=5, max_length=500)
    disposal_notes: str = Field(default="", max_length=500)
