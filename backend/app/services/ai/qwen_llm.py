"""通义千问 LLM 客户端。

调用方式：
    result = await call_with_schema(prompt, SchemaModel)

强校验：
    1. 强制 response_format={"type": "json_object"}
    2. 解析 + Pydantic model_validate_json 校验
    3. 失败时把错误信息追加到 prompt，重试 max_retries 次

致命错：
    category_code 越界 → 直接抛（设计文档 §6.6：不重试）
"""
from __future__ import annotations

import json
import logging
from typing import Type

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class LLMValidationError(Exception):
    """LLM 输出经 N 次重试仍不合 schema。"""


class LLMUpstreamError(Exception):
    """上游 HTTP 错误（4xx/5xx/网络）。"""


async def call_with_schema(
    prompt: str,
    schema_model: Type[BaseModel],
    *,
    max_retries: int = 2,
    model: str | None = None,
    temperature: float = 0.2,
) -> BaseModel:
    """调通义 LLM → 解析 JSON → Pydantic 校验 → 失败则重试。

    Args:
        prompt: 用户提示词（不含 JSON 约束；约束已含在 prompt 模板中）
        schema_model: 期望返回的 Pydantic 模型类
        max_retries: 校验失败时的重试次数（默认 2，共 3 次）
        model: 覆盖默认模型（默认走配置 QWEN_LLM_MODEL）
        temperature: LLM 采样温度（默认 0.2，更稳定）

    Returns:
        schema_model 的实例（已校验）

    Raises:
        LLMUpstreamError: HTTP 4xx/5xx/网络异常
        LLMValidationError: 连续 max_retries+1 次输出都不合 schema
    """
    s = get_settings()
    used_model = model or s.QWEN_LLM_MODEL
    url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {s.QWEN_API_KEY}",
        "Content-Type": "application/json",
    }

    last_err: Exception | None = None
    current_prompt = prompt

    for attempt in range(max_retries + 1):
        payload = {
            "model": used_model,
            "messages": [
                {"role": "system", "content": "You are a helpful assistant. Always respond with valid JSON."},
                {"role": "user", "content": current_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": temperature,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise LLMUpstreamError(f"LLM 网络异常: {e}") from e

        if resp.status_code >= 400:
            raise LLMUpstreamError(
                f"LLM upstream {resp.status_code}: {resp.text[:200]}"
            )

        try:
            content = resp.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            raise LLMUpstreamError(f"LLM 响应结构异常: {e}") from e

        try:
            return schema_model.model_validate_json(content)
        except ValidationError as e:
            last_err = e
            logger.warning(
                "llm_validation_failed",
                extra={"attempt": attempt + 1, "errors": str(e)[:300]},
            )
            if attempt < max_retries:
                # 把上次错误反馈追加到 prompt，重试
                current_prompt = (
                    current_prompt
                    + f"\n\n[重试提示 {attempt + 1}/{max_retries}] "
                    + f"上次输出未通过校验：{e}。"
                    + "请重新生成，严格符合 JSON 格式与字段约束。"
                )
                continue
            break

    raise LLMValidationError(
        f"LLM 输出经 {max_retries + 1} 次校验仍不合格: {last_err}"
    )


from app.services.ai.prompts import NORMALIZE_PROMPT
from app.schemas.llm_outputs import NormalizationOutput


async def normalize_names(
    raw_names: list[str], city_id: int
) -> NormalizationOutput:
    """② 名称规范化（设计文档 §6.2.②）。

    输入：用户原文（或 VL 识别结果）的物品名列表
    输出：与输入等长的 canonical_names

    注：city_id 当前未注入 prompt（M3 schema 不依赖城市）。
    留参是为 M7 将来按城市做差异化规范化（如方言）预留接口。
    """
    if not raw_names:
        raise ValueError("raw_names 不能为空")
    if len(raw_names) > 10:
        raise ValueError("raw_names 最多 10 个（schema 上限）")

    user_block = "\n".join(f"- {name}" for name in raw_names)
    prompt = NORMALIZE_PROMPT + f"\n\n本次输入：\n{user_block}"

    return await call_with_schema(prompt, NormalizationOutput)


from app.services.ai.prompts import COMPLETE_PROMPT
from app.schemas.llm_outputs import ItemCompletionOutput


async def complete_item(name: str, city_id: int) -> ItemCompletionOutput:
    """④ LLM 详情补全（设计文档 §6.2.④）。

    输入：物品名 + 城市 ID（用于拉城市名注入 prompt）
    输出：ItemCompletionOutput（含 category_code 强校验）

    Raises:
        ValueError: name 为空 / city_id 不存在
        LLMValidationError: category_code 越界（致命，不重试）
    """
    if not name or not name.strip():
        raise ValueError("name 不能为空")
    if len(name) > 32:
        raise ValueError("name 长度超过 32")

    # 拉城市名注入 prompt（避免依赖 session 在 service 层到处传）
    from app.repositories import city_repo
    from app.db.session import get_session_factory

    SessionLocal = get_session_factory()
    with SessionLocal() as s:
        city = city_repo.get_by_id(s, city_id)
        if city is None:
            raise ValueError(f"city_id={city_id} 不存在")
        city_name = city.name

    prompt = COMPLETE_PROMPT.format(name=name, city_name=city_name)
    return await call_with_schema(prompt, ItemCompletionOutput)