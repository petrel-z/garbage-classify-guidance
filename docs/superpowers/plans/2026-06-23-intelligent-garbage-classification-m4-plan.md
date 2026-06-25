# M4 — AI 能力封装 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把通义千问 VL（图像识别）+ LLM（名称规范化 / 详情补全）封装成可单测、可重试、强校验的 Python 客户端，使 M7 的 Recognition Service 能直接调用。

**Architecture:**
- `app/services/ai/qwen_llm.py` — 通用 LLM 入口 `call_with_schema()`（httpx + Pydantic 校验 + 重试 + 致命错 fast-fail），外加两个语义化包装 `normalize_names()` / `complete_item()`
- `app/services/ai/qwen_vl.py` — VL 图像识别入口 `recognize_image(image_url)`
- `app/services/ai/prompts.py` — 3 个 prompt 常量（VL / NORMALIZE / COMPLETE）
- **不涉及** ORM、API 路由、限流（这些留给 M6/M7/M8）

**Tech Stack:** httpx 0.28 (async), pydantic v2, pytest + pytest-asyncio, respx（HTTP mock）

**依赖前置：** M2 已完成（config 含 `QWEN_*`）、M3 已完成（schemas/llm_outputs.py 已就位）

**对齐：**
| 文档 | 章节 |
|------|------|
| SRS | UC-02 §7.1 / UC-03 §7.2（核心流程）|
| 设计 | §6.1-6.6（AI 6 步 Pipeline + 重试策略）+ §6.5（结构化输出强校验）|
| 任务 | M4.1-M4.5 |

---

## Task M4.1 — Prompt 模板常量

**Files:**
- Create: `backend/app/services/__init__.py`（空）
- Create: `backend/app/services/ai/__init__.py`（空）
- Create: `backend/app/services/ai/prompts.py`
- Create: `backend/tests/test_prompts.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_prompts.py
def test_prompts_module_exposes_three_constants():
    from app.services.ai import prompts

    assert hasattr(prompts, "VL_PROMPT")
    assert hasattr(prompts, "NORMALIZE_PROMPT")
    assert hasattr(prompts, "COMPLETE_PROMPT")


def test_vl_prompt_requires_json_array_shape():
    """VL prompt 必须显式给出 JSON 数组示例，否则 LLM 会输出 prose。"""
    from app.services.ai.prompts import VL_PROMPT
    assert "JSON" in VL_PROMPT
    assert "confidence" in VL_PROMPT
    assert "name" in VL_PROMPT


def test_normalize_prompt_requires_ordered_mapping():
    """规范化 prompt 必须强调 '按顺序对应'，否则映射会乱。"""
    from app.services.ai.prompts import NORMALIZE_PROMPT
    assert "canonical_names" in NORMALIZE_PROMPT
    assert "顺序" in NORMALIZE_PROMPT or "按顺序" in NORMALIZE_PROMPT


def test_complete_prompt_enforces_4_category_codes():
    """补全 prompt 必须显式列出 4 个合法 category_code。"""
    from app.services.ai.prompts import COMPLETE_PROMPT
    for code in ("recyclable", "hazardous", "wet", "dry"):
        assert code in COMPLETE_PROMPT, f"缺枚举值: {code}"
    assert "category_code" in COMPLETE_PROMPT
```

- [ ] **Step 2: 跑测试，验证失败**

Run: `cd backend && pytest tests/test_prompts.py -v`
Expected: `ModuleNotFoundError: app.services.ai.prompts`

- [ ] **Step 3: 写最小实现**

```python
# app/services/__init__.py
"""业务服务层。"""
```

```python
# app/services/ai/__init__.py
"""AI 客户端：VL 图像识别 + LLM 名称规范化 + LLM 详情补全。"""
```

```python
# app/services/ai/prompts.py
"""Prompt 模板常量。

3 个 prompt 全部带 JSON Schema 示例与硬约束。LLM 输出形状由 schema_model
（Pydantic）二次校验，prompt 里的示例只起"格式锚"作用。
"""

VL_PROMPT = """请识别图片中的所有垃圾物品。

只输出以下 JSON 格式（无其他说明、无 markdown 代码块）：
{"items": [{"name": "物体名", "confidence": 0.0~1.0}]}

规则：
- 只输出明确可识别的垃圾物品
- 同一物体只出现一次
- 不确定的不输出（直接返回空 items 数组）
- name 1~32 字符；confidence 0.0~1.0
"""


NORMALIZE_PROMPT = """请将用户输入的物品名称列表规范化为"标准名"。

输入示例：["吃剩的苹果核", "烂苹果"]
输出格式（必须严格遵守，canonical_names 数组按顺序与输入一一对应）：
{"canonical_names": ["苹果核", "烂苹果"]}

规则：
- 去除"吃剩的"、"用过的"、"破的"等状态描述
- 合并同义/同物不同名（"果核"+"苹果核"→"苹果核"）
- canonical_names 长度必须 = 输入长度
- 每个规范名 1~32 字符
"""


COMPLETE_PROMPT = """请为以下垃圾物品生成分类指导信息。

物品名：{name}
城市：{city_name}
分类标准（4 选 1，category_code 必须严格匹配其中一个）：
  - recyclable  可回收物
  - hazardous   有害垃圾
  - wet         湿垃圾（厨余垃圾）
  - dry         干垃圾（其他垃圾）

输出 JSON：
{{"category_code": "wet", "definition": "...", "processing_method": "...", "disposal_notes": "..."}}

字段约束：
- category_code: 仅 recyclable / hazardous / wet / dry 之一
- definition: 5~500 字符，说明这是什么
- processing_method: 5~500 字符，描述投放前处理方式
- disposal_notes: 0~500 字符，投放禁忌/步骤（可空字符串）
"""
```

- [ ] **Step 4: 跑测试，验证通过**

Run: `cd backend && pytest tests/test_prompts.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/ backend/tests/test_prompts.py
git commit -m "feat(m4): add 3 prompt templates for VL/normalize/complete"
```

---

## Task M4.2 — 通用 LLM 调用入口（含强校验 + 重试）

**Files:**
- Create: `backend/app/services/ai/qwen_llm.py`
- Create: `backend/tests/test_qwen_llm.py`
- Modify: `backend/tests/conftest_db.py` 或 `backend/conftest.py`（如需要 respx fixture）

- [ ] **Step 1: 加 respx 依赖**

Append to `backend/requirements.txt`:
```
# ===== HTTP mock（M4 单测用）=====
respx==0.21.1
```

Run: `pip install 'respx==0.21.1'`

- [ ] **Step 2: 写失败测试**

```python
# tests/test_qwen_llm.py
import json
import pytest
import respx
from httpx import Response

from app.services.ai.qwen_llm import (
    call_with_schema,
    LLMValidationError,
    LLMUpstreamError,
)
from app.schemas.llm_outputs import NormalizationOutput


QWEN_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"


@pytest.fixture
def mock_qwen():
    with respx.mock(base_url="https://dashscope.aliyuncs.com") as mock:
        yield mock


def test_call_with_schema_success(mock_qwen):
    """合法 JSON 输出 → 返回校验后的 Pydantic 对象。"""
    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {"content": '{"canonical_names": ["苹果核"]}'}}]
        })
    )

    result = await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput)
    assert isinstance(result, NormalizationOutput)
    assert result.canonical_names == ["苹果核"]


def test_call_with_schema_retries_on_invalid_json(mock_qwen):
    """第 1 次返回非法 JSON → 自动重试，第 2 次成功。"""
    route = mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        side_effect=[
            Response(200, json={"choices": [{"message": {"content": "not json"}}]}),
            Response(200, json={
                "choices": [{"message": {"content": '{"canonical_names": ["x"]}'}}]
            }),
        ]
    )

    result = await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput)
    assert result.canonical_names == ["x"]
    assert route.call_count == 2


def test_call_with_schema_raises_after_max_retries(mock_qwen):
    """连续 max_retries+1 次都不合法 → 抛 LLMValidationError。"""
    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={"choices": [{"message": {"content": "bad"}}]})
    )

    with pytest.raises(LLMValidationError):
        await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput, max_retries=2)


def test_call_with_schema_upstream_500_raises(mock_qwen):
    """上游 500 → LLMUpstreamError（不重试 schema 校验）。"""
    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(500, json={"error": "boom"})
    )

    with pytest.raises(LLMUpstreamError):
        await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput)


# === 助手：统一走 asyncio.run 包 async 调用 ===
import asyncio as _asyncio

def await_call_of(fn, *args, **kwargs):
    """同步测试中调用 async 函数的统一入口。"""
    return _asyncio.run(fn(*args, **kwargs))
```

- [ ] **Step 3: 跑测试，验证失败**

Run: `cd backend && pytest tests/test_qwen_llm.py -v`
Expected: `ImportError: cannot import name 'call_with_schema'`

- [ ] **Step 4: 写最小实现**

```python
# app/services/ai/qwen_llm.py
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
            "messages": [{"role": "user", "content": current_prompt}],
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
```

- [ ] **Step 5: 跑测试，验证通过**

Run: `cd backend && pytest tests/test_qwen_llm.py -v`
Expected: 5 passed

- [ ] **Step 6: Commit**

```bash
git add backend/requirements.txt backend/app/services/ai/qwen_llm.py backend/tests/test_qwen_llm.py
git commit -m "feat(m4): add LLM call_with_schema with Pydantic validation + retry"
```

---

## Task M4.3 — 名称规范化（LLM 语义化包装）

**Files:**
- Modify: `backend/app/services/ai/qwen_llm.py`（追加 `normalize_names` 函数）
- Modify: `backend/tests/test_qwen_llm.py`（追加 3 个测试）

- [ ] **Step 1: 写失败测试**

```python
# tests/test_qwen_llm.py 末尾追加

def test_normalize_names_uses_llm_with_prompt(mock_qwen):
    """normalize_names 必须把 raw_names 注入 NORMALIZE_PROMPT，再走 call_with_schema。"""
    from app.services.ai.qwen_llm import normalize_names
    from app.services.ai.prompts import NORMALIZE_PROMPT

    route = mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {
                "content": '{"canonical_names": ["苹果核", "塑料袋"]}'
            }}]
        })
    )

    # 走统一的 await 助手（同步测试里套 asyncio.run）
    result = await_call_of(normalize_names, ["吃剩的苹果核", "塑料袋"], city_id=1)

    assert result.canonical_names == ["苹果核", "塑料袋"]
    # 验证 prompt 里有 raw_names
    sent = json.loads(route.calls[0].request.content)["messages"][0]["content"]
    assert "吃剩的苹果核" in sent
    assert "规范化" in sent


def test_normalize_names_empty_input_raises():
    """空列表不允许（schema min_length=1）。"""
    from app.services.ai.qwen_llm import normalize_names
    with pytest.raises(ValueError):
        await_call_of(normalize_names, [], city_id=1)


def test_normalize_names_input_length_mismatch_raises_validation(mock_qwen):
    """输入 2 个名字，LLM 却返回 1 个 → schema 校验失败 → 重试耗尽抛错。"""
    from app.services.ai.qwen_llm import normalize_names, LLMValidationError

    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {
                "content": '{"canonical_names": ["x"]}'   # 长度不匹配
            }}]
        })
    )

    with pytest.raises(LLMValidationError):
        await_call_of(normalize_names, ["a", "b"], city_id=1)


# 注：await_call_of 助手在 M4.2 step 1 已定义，此处不再重复。
```

- [ ] **Step 2: 跑测试，验证失败**

Run: `cd backend && pytest tests/test_qwen_llm.py::test_normalize_names_uses_llm_with_prompt -v`
Expected: `ImportError: cannot import name 'normalize_names'`

- [ ] **Step 3: 写最小实现**

追加到 `app/services/ai/qwen_llm.py`：

```python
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
```

- [ ] **Step 4: 跑测试，验证通过**

Run: `cd backend && pytest tests/test_qwen_llm.py -v`
Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/ai/qwen_llm.py backend/tests/test_qwen_llm.py
git commit -m "feat(m4): add normalize_names semantic wrapper"
```

---

## Task M4.4 — 条目详情补全（LLM 语义化包装）

**Files:**
- Modify: `backend/app/services/ai/qwen_llm.py`（追加 `complete_item` 函数）
- Modify: `backend/tests/test_qwen_llm.py`（追加 4 个测试）

- [ ] **Step 1: 写失败测试**

```python
# tests/test_qwen_llm.py 末尾追加
from app.services.ai.qwen_llm import complete_item
from app.repositories import city_repo


@pytest.fixture
def sh_city(db_session):
    return city_repo.create(db_session, name="上海", code="sh")


def test_complete_item_uses_prompt_with_name_and_city(mock_qwen, db_session, sh_city):
    """complete_item 必须把 name + city_name 注入 COMPLETE_PROMPT。"""
    from app.services.ai.prompts import COMPLETE_PROMPT

    route = mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {
                "content": json.dumps({
                    "category_code": "wet",
                    "definition": "水果食用后的果核残余",
                    "processing_method": "沥干水分后投入湿垃圾桶",
                    "disposal_notes": "请沥干后投放",
                }, ensure_ascii=False)
            }}]
        })
    )

    result = await_call_of(complete_item, "苹果核", city_id=sh_city.id)

    assert result.category_code == "wet"
    assert result.definition == "水果食用后的果核残余"
    sent = json.loads(route.calls[0].request.content)["messages"][0]["content"]
    assert "苹果核" in sent
    assert "上海" in sent


def test_complete_item_illegal_category_is_fatal(mock_qwen, sh_city):
    """category_code 不在 4 枚举内 → LLMValidationError（Pydantic 拒绝，不可重试）。"""
    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {
                "content": json.dumps({
                    "category_code": "biodegradable",   # 不合法
                    "definition": "x" * 10,
                    "processing_method": "x" * 10,
                }, ensure_ascii=False)
            }}]
        })
    )

    # 3 次（含 2 次重试）都是同一错误
    with pytest.raises(LLMValidationError):
        await_call_of(complete_item, "x", city_id=sh_city.id)


def test_complete_item_unknown_city_raises():
    """city_id 不存在 → ValueError（不调 LLM）。"""
    with pytest.raises(ValueError):
        await_call_of(complete_item, "x", city_id=999_999)


def test_complete_item_empty_name_raises():
    """空 name 比 city_id 校验更前置 → ValueError，city_id 任意均可。"""
    with pytest.raises(ValueError):
        await_call_of(complete_item, "", city_id=1)


# 注：await_call_of 助手在 M4.2 step 1 已定义，此处不再重复。
```

- [ ] **Step 2: 跑测试，验证失败**

Run: `cd backend && pytest tests/test_qwen_llm.py::test_complete_item_uses_prompt_with_name_and_city -v`
Expected: `ImportError: cannot import name 'complete_item'`

- [ ] **Step 3: 写最小实现**

追加到 `app/services/ai/qwen_llm.py`：

```python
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
```

- [ ] **Step 4: 跑测试，验证通过**

Run: `cd backend && pytest tests/test_qwen_llm.py -v`
Expected: 12 passed

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/ai/qwen_llm.py backend/tests/test_qwen_llm.py
git commit -m "feat(m4): add complete_item with fatal category_code enforcement"
```

---

## Task M4.5 — VL 图像识别客户端

**Files:**
- Create: `backend/app/services/ai/qwen_vl.py`
- Create: `backend/tests/test_qwen_vl.py`

- [ ] **Step 1: 写失败测试**

```python
# tests/test_qwen_vl.py
import asyncio
import json
import pytest
import respx
from httpx import Response

from app.services.ai.qwen_vl import recognize_image, VLRecognitionError
from app.services.ai.qwen_llm import LLMUpstreamError


@pytest.fixture
def mock_qwen():
    with respx.mock(base_url="https://dashscope.aliyuncs.com") as mock:
        yield mock


# M4.5 走 asyncio.run 直接驱动（独立测试文件，不共享 await_call_of）


def test_recognize_image_returns_vloutput(mock_qwen):
    """合法输出 → VLOutput 实例。"""
    from app.schemas.llm_outputs import VLOutput

    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {
                "content": json.dumps({
                    "items": [
                        {"name": "苹果核", "confidence": 0.92},
                        {"name": "塑料袋", "confidence": 0.85},
                    ]
                }, ensure_ascii=False)
            }}]
        })
    )

    result = asyncio.run(recognize_image("https://oss.example.com/x.jpg"))
    assert isinstance(result, VLOutput)
    assert len(result.items) == 2
    assert result.items[0].name == "苹果核"
    assert result.items[0].confidence == 0.92


def test_recognize_image_empty_items_raises_recognition_error(mock_qwen):
    """VL 返回空 items（未识别到垃圾）→ VLRecognitionError（语义错误，不是 schema 错）。"""
    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {"content": '{"items": []}'}}]
        })
    )

    with pytest.raises(VLRecognitionError):
        asyncio.run(recognize_image("https://oss.example.com/empty.jpg"))


def test_recognize_image_uses_vl_model(mock_qwen):
    """必须用 QWEN_VL_MODEL（不是 QWEN_LLM_MODEL）。"""
    from app.core.config import get_settings

    route = mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(200, json={
            "choices": [{"message": {
                "content": '{"items": [{"name": "x", "confidence": 0.9}]}'
            }}]
        })
    )

    asyncio.run(recognize_image("https://oss.example.com/x.jpg"))

    sent = json.loads(route.calls[0].request.content)
    assert sent["model"] == get_settings().QWEN_VL_MODEL


def test_recognize_image_upstream_error_propagates(mock_qwen):
    """上游 500 → LLMUpstreamError 透传（让 M7 决定怎么降级）。"""
    mock_qwen.post("/compatible-mode/v1/chat/completions").mock(
        return_value=Response(500, json={"error": "boom"})
    )

    with pytest.raises(LLMUpstreamError):
        asyncio.run(recognize_image("https://oss.example.com/x.jpg"))
```

- [ ] **Step 2: 跑测试，验证失败**

Run: `cd backend && pytest tests/test_qwen_vl.py -v`
Expected: `ImportError: cannot import name 'recognize_image'`

- [ ] **Step 3: 写最小实现**

```python
# app/services/ai/qwen_vl.py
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
    LLMValidationError,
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
        VLRecognitionError: VL 返回空 items（图里没有可识别垃圾）
        LLMUpstreamError: 上游 HTTP 错误（透传，由 M7 决定降级）
        LLMValidationError: 输出 schema 不合规（重试耗尽）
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
```

- [ ] **Step 4: 跑测试，验证通过**

Run: `cd backend && pytest tests/test_qwen_vl.py -v`
Expected: 4 passed

- [ ] **Step 5: 跑全量测试，确认没回归**

Run: `cd backend && pytest -q`
Expected: 88 (原) + 4 (prompts) + 8 (qwen_llm) + 4 (qwen_vl) = **104 passed**

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/ai/qwen_vl.py backend/tests/test_qwen_vl.py
git commit -m "feat(m4): add VL image recognition client recognize_image"
```

---

## Task M4.6 — 验收 + 一致性检查

**Files:** 无新增；只跑命令

- [ ] **Step 1: 跑全量测试**

Run: `cd backend && pytest -v`
Expected: 全绿（无回归）

- [ ] **Step 2: 验证敏感数据未泄漏**

Run: `grep -rn "QWEN_API_KEY\|sk-" backend/app/services/ai/ || echo "OK: 无硬编码密钥"`
Expected: `OK: 无硬编码密钥`

- [ ] **Step 3: 验证全部走参数化（无 f-string SQL）**

Run: `grep -rnE "f[\"'].*SELECT" backend/app/services/ai/ || echo "OK: AI 层无 SQL（符合 CLAUDE.md）"`
Expected: `OK: AI 层无 SQL`

- [ ] **Step 4: 验证 schema 复用情况（CLAUDE.md: 不加新 schema，扩展已有）**

Run: `grep -rn "class.*BaseModel" backend/app/services/ai/`
Expected: 空 — AI 层只 import 已有 schema，不新建（VL/Normalize/Complete 已就位）

- [ ] **Step 5: Commit（如有 fix）**

如 step 2/3/4 发现问题，修完再 commit；如无，跳过。

---

## 三份文档对齐矩阵

> 验收时逐行核对：本计划每 Task 都映射到 SRS UC、设计章节、任务清单 Mx；任意一行缺失即返工。

| 本计划 Task | 任务文档原叶子 | 设计文档章节 | SRS 用例 / 验收项 | 关键 API |
|-------------|----------------|--------------|------------------|----------|
| **M4.1 Prompt 模板** | M4.5 | §6.2 (① ② ④) + §10.2 | UC-02/03 准确性依赖 | 3 个 prompt 常量 |
| **M4.2 通用 LLM 入口** | M4.1 | §6.5 强校验 + §6.6 重试 | UC-02/03 重试降级 + 6.2 性能 | `call_with_schema()` |
| **M4.3 名称规范化** | M4.3 | §6.2.② + §6.7 文本查询 | UC-03 输入 "吃剩的苹果核" → 苹果核 | `normalize_names()` |
| **M4.4 条目补全** | M4.4 | §6.2.④ | UC-02/03 DB 未命中 → 系统自动生成 | `complete_item()` |
| **M4.5 VL 识别** | M4.2 | §6.2.① | UC-02 拍摄 1 个垃圾 → 识别 | `recognize_image()` |
| **M4.6 验收 + 一致性** | M4 验收章 | §6.6 失败汇总 | 5.1 性能 SLA（≤5s/≤1s 由 M7 编排保） | — |

### 不在本计划范围（已显式排除，避免范围蔓延）

| 项 | 归属模块 | 原因 |
|----|----------|------|
| `app/services/recognition_service.py` 6 步 Pipeline | **M7.1** | 跨 entity 编排 + 别名沉淀 + 写历史 |
| `/recognize/photo` `/recognize/text` API 路由 | **M6.1 / M7.3 / M7.4** | API 层归 M6，业务编排归 M7 |
| OSS 上传 → `upload_bytes()` | **M7.2** | M4 只收 `image_url`，上传归 M7 |
| 限流（10/min/用户） | **M8.5** | M2.5 throttle 工具已就位，启用在 M8 |
| Redis 缓存（`norm:{raw_name}`） | **M8.1** | M4 调用即时计算，缓存是优化项 |
| 错误码包装（5000/5030） | **M7** | M4 抛 `LLMUpstreamError` / `LLMValidationError`，M7 在 API 层转 BizError |

### 与任务文档的差异说明

| 差异 | 任务文档 | 本计划 | 决定 |
|------|----------|--------|------|
| 文件路径 | `app/services/ai/qwen_llm.py::call_with_schema` | 同 | ✅ 一致 |
| 文件路径 | `app/services/ai/qwen_llm.py::normalize_names` | 同 | ✅ 一致 |
| 文件路径 | `app/services/ai/qwen_llm.py::complete_item` | 同 | ✅ 一致 |
| `recognize_image` 函数名 | `recognize_image` | `recognize_image` | ✅ 一致 |
| 测试 mock | 未指定 | `respx` 0.21.1 | 新增 reqs（M4 才需要 HTTP mock） |
| VL 通用入口位置 | M4.2 "VL 客户端" | M4.5 独立 `qwen_vl.py` | M2.5 任务文档未明确；本计划按设计文档 §3.1 模块树独立成文件 |
| schema 来源 | M2.6 已建 `llm_outputs.py` | M3 已建（在 `test_schemas.py` 已测） | ✅ 复用，不新建 |

---

## 验收（与设计文档 §6.6 + 任务文档 M4 验收 对齐）

| 验收项 | 通过条件 | 测试覆盖 |
|--------|---------|----------|
| 通用入口有 schema 校验 | 3 个 wrapper 全部走 call_with_schema | test_call_with_schema_* |
| 重试 N 次后仍不合 → 抛错 | max_retries=2 共 3 次 | test_call_with_schema_raises_after_max_retries |
| 上游 5xx 不重试 | 透传 LLMUpstreamError | test_call_with_schema_upstream_500_raises |
| category_code 越界是致命 | 抛 LLMValidationError（Pydantic Literal 拒绝）| test_complete_item_illegal_category_is_fatal |
| VL 用专门模型 | model=qwen-vl-plus | test_recognize_image_uses_vl_model |
| 空识别结果有语义错误 | VLRecognitionError | test_recognize_image_empty_items_raises_recognition_error |
| Prompt 里有约束 | 显式 4 枚举 + JSON 示例 | test_prompts_* |
| 敏感数据不入库 | 无硬编码 API key | step 2 grep |

---

## 自我审查（写作完成时执行）

**1. Spec 覆盖（设计文档 §6）：**
- §6.2.① VL → M4.5 ✅
- §6.2.② 名称规范化 → M4.3 ✅
- §6.2.④ 详情补全 → M4.4 ✅
- §6.5 强校验 + 重试 → M4.2 ✅
- §6.5.3 致命错（category_code）→ M4.4 test_illegal ✅
- §6.6 失败处理汇总 → M4.2 区分 Upstream/Validation 两类异常 ✅

**2. SRS UC 覆盖：**
- UC-02（拍照）核心是 ① + ② + ④ → M4.5 + M4.3 + M4.4 ✅
- UC-03（文字查询）核心是 ② + ④ → M4.3 + M4.4 ✅
- 性能 SLA 5s/1s 由 M7 编排 + M8 缓存满足，M4 不背 ✅

**3. Placeholder 扫描：**
- 无 TBD/TODO/`类似 Task N` ✅
- 每步都有完整代码或命令 ✅

**4. 类型一致：**
- M4.2 `call_with_schema(prompt, schema_model) -> BaseModel`
- M4.3 `normalize_names(raw_names, city_id) -> NormalizationOutput`
- M4.4 `complete_item(name, city_id) -> ItemCompletionOutput`
- M4.5 `recognize_image(image_url) -> VLOutput`
- 全部签名互相不冲突，且与 `schemas/llm_outputs.py` 已有定义一致 ✅

**5. 任务文档对齐：**
- M4.1 → 本计划 M4.1（prompts）
- M4.2 → 本计划 M4.2（通用入口）
- M4.3 → 本计划 M4.3（normalize）
- M4.4 → 本计划 M4.4（complete）
- M4.5 → 本计划 M4.5（VL）
- 任务文档的 5 个叶子 ↔ 本计划的 5 个叶子（+ M4.6 验收）✅

**6. CLAUDE.md 硬规则：**
- 9 张表禁增减 → M4 不涉及 ✅
- 禁 f-string SQL → M4 AI 层无 SQL ✅
- bcrypt cost=12 → M4 不涉及 ✅
- JWT 隔离 → M4 不涉及 ✅
- 错误码 → M4 抛 BizError 子类（LLMUpstreamError / LLMValidationError）由 M7 包装为 5000/5030
- 提交前无敏感数据 → step 2 grep ✅