"""通义千问 VL 客户端（图像识别）。

VL 模型使用多模态消息格式（content 数组），与普通 LLM 不同。
不能复用 call_with_schema，需要独立的 API 调用逻辑。
"""
from __future__ import annotations

import json
import logging
import re

import httpx
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.llm_outputs import VLOutput
from app.services.ai.prompts import VL_PROMPT

logger = logging.getLogger(__name__)


class VLRecognitionError(Exception):
    """VL 识别语义失败（如未识别到任何物体）。"""


class VLUpstreamError(Exception):
    """VL 上游 HTTP 错误。"""


async def recognize_image(image_url: str) -> VLOutput:
    """① VL 图像识别（设计文档 §6.2.①）。

    Args:
        image_url: 图片的 HTTP URL 或 base64 data URL

    Returns:
        VLOutput: 识别到的物品列表（items 可能为空）

    Raises:
        ValueError: image_url 为空
        VLRecognitionError: 识别失败
        VLUpstreamError: 上游 HTTP 错误
    """
    if not image_url or not image_url.strip():
        raise ValueError("image_url 不能为空")

    s = get_settings()
    url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {s.QWEN_API_KEY}",
        "Content-Type": "application/json",
    }

    # 多模态消息格式：content 是数组
    payload = {
        "model": s.QWEN_VL_MODEL,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": VL_PROMPT},
                {"type": "image_url", "image_url": {"url": image_url}},
            ],
        }],
        "temperature": 0.2,
        "max_tokens": 1000,
    }

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as e:
        raise VLUpstreamError(f"VL 网络异常: {e}") from e

    if resp.status_code >= 400:
        raise VLUpstreamError(f"VL upstream {resp.status_code}: {resp.text[:300]}")

    try:
        content = resp.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise VLUpstreamError(f"VL 响应结构异常: {e}") from e

    logger.info("VL raw response: %s", content[:500])

    # 从回复中提取 JSON（VL 模型可能返回带 markdown 代码块的文本）
    items = _parse_vl_response(content)

    logger.info("VL parsed items: %s", items)

    result = VLOutput(items=items)
    if not result.items:
        raise VLRecognitionError("VL 未识别到任何垃圾物品")

    return result


def _parse_vl_response(content: str) -> list:
    """从 VL 回复中提取 items 列表。

    VL 模型可能返回：
    1. 纯 JSON
    2. markdown 代码块包裹的 JSON
    3. 自然语言 + JSON
    """
    # 尝试直接解析
    try:
        data = json.loads(content)
        if isinstance(data, dict) and "items" in data:
            return data["items"]
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass

    # 尝试从 markdown 代码块中提取
    json_match = re.search(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", content, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group(1))
            if isinstance(data, dict) and "items" in data:
                return data["items"]
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass

    # 尝试提取任何 JSON 对象
    json_match = re.search(r"\{[^{}]*\"items\"\s*:\s*\[.*?\]\s*\}", content, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group(0))
            return data.get("items", [])
        except json.JSONDecodeError:
            pass

    # 全部失败，返回空列表
    logger.warning("VL 返回内容无法解析为 JSON: %s", content[:200])
    return []
