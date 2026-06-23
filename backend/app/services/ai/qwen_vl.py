"""通义千问 VL 客户端（图像识别）。

调用方式：
    out = await recognize_image(image_url)
    for item in out.items:
        print(item.name, item.confidence)

与 LLM 客户端的区别：
- 用 QWEN_VL_MODEL（默认 qwen-vl-plus）
- prompt 是固定的 VL_PROMPT（不允许外部注入）
- 输入是 image_url，输出是 VLOutput（不是文本）
"""
from __future__ import annotations

from app.core.config import get_settings
from app.schemas.llm_outputs import VLOutput
from app.services.ai.qwen_llm import (
    call_with_schema,
    LLMUpstreamError,
)
from app.services.ai.prompts import VL_PROMPT


class VLRecognitionError(Exception):
    """VL 识别语义失败（如未识别到任何物体）。"""


async def recognize_image(image_url: str) -> VLOutput:
    """① VL 图像识别（设计文档 §6.2.①）。

    Args:
        image_url: 已上传到 OSS 的图片公开 URL

    Returns:
        VLOutput: 识别到的物品列表（items 非空）

    Raises:
        ValueError: image_url 为空
        VLRecognitionError: VL 返回空 items（图里没有可识别垃圾）
        LLMUpstreamError: 上游 HTTP 错误（透传，由 M7 决定降级）
    """
    if not image_url or not image_url.strip():
        raise ValueError("image_url 不能为空")

    s = get_settings()
    prompt = f"{VL_PROMPT}\n\n图片 URL: {image_url}"

    result = await call_with_schema(
        prompt,
        VLOutput,
        model=s.QWEN_VL_MODEL,
    )

    if not result.items:
        raise VLRecognitionError("VL 未识别到任何垃圾物品")

    return result