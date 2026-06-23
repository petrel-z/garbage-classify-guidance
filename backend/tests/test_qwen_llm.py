"""通义千问 LLM 客户端测试。

覆盖：
- 合法 JSON 输出 → Pydantic 校验后返回
- 重试：第 1 次非法 → 第 2 次成功
- 致命重试：连续 3 次都不合法 → LLMValidationError
- 上游 5xx → LLMUpstreamError（不进入 schema 重试）

注：用 httpx.MockTransport 拦截（httpx 0.28 内置），比 respx 更稳。
"""
import asyncio
import json

import httpx
import pytest

from app.services.ai.qwen_llm import (
    call_with_schema,
    LLMValidationError,
    LLMUpstreamError,
)
from app.schemas.llm_outputs import NormalizationOutput


# === httpx.MockTransport 注入 helper ===

class _MockRouter:
    """可注册多个 (path, side_effect_or_response) 的 mock 路由器。

    用 httpx.MockTransport 拦截。fixture 自动 monkeypatch httpx.AsyncClient。
    """

    def __init__(self):
        self.calls: list[httpx.Request] = []
        self._transport: httpx.MockTransport | None = None

    def set_responses(self, responses: list[httpx.Response]) -> None:
        """注册响应序列（按调用顺序消费）。"""
        idx = [0]

        def handler(request: httpx.Request) -> httpx.Response:
            self.calls.append(request)
            if idx[0] < len(responses):
                resp = responses[idx[0]]
                idx[0] += 1
                return resp
            return httpx.Response(500, json={"error": "no more mock responses"})

        self._transport = httpx.MockTransport(handler)


@pytest.fixture
def mock_qwen(monkeypatch):
    """给 httpx.AsyncClient 强制注入 MockTransport。"""
    router = _MockRouter()
    # 默认 transport：未注册 → 500
    router.set_responses([httpx.Response(500, json={"error": "no mock registered"})])

    orig_init = httpx.AsyncClient.__init__

    def patched_init(self, **kwargs):
        kwargs["transport"] = router._transport
        orig_init(self, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "__init__", patched_init)
    yield router


def await_call_of(fn, *args, **kwargs):
    """同步测试中调用 async 函数的统一入口。"""
    return asyncio.run(fn(*args, **kwargs))


# === 测试用例 ===

def test_call_with_schema_success(mock_qwen):
    """合法 JSON 输出 → 返回校验后的 Pydantic 对象。"""
    mock_qwen.set_responses([httpx.Response(200, json={
        "choices": [{"message": {"content": '{"canonical_names": ["苹果核"]}'}}]
    })])

    result = await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput)
    assert isinstance(result, NormalizationOutput)
    assert result.canonical_names == ["苹果核"]


def test_call_with_schema_retries_on_invalid_json(mock_qwen):
    """第 1 次返回非法 JSON → 自动重试，第 2 次成功。"""
    mock_qwen.set_responses([
        httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]}),
        httpx.Response(200, json={
            "choices": [{"message": {"content": '{"canonical_names": ["x"]}'}}]
        }),
    ])

    result = await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput)
    assert result.canonical_names == ["x"]
    assert len(mock_qwen.calls) == 2


def test_call_with_schema_raises_after_max_retries(mock_qwen):
    """连续 max_retries+1 次都不合法 → 抛 LLMValidationError。"""
    mock_qwen.set_responses([
        httpx.Response(200, json={"choices": [{"message": {"content": "bad"}}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": "bad"}}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": "bad"}}]}),
    ])

    with pytest.raises(LLMValidationError):
        await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput, max_retries=2)


def test_call_with_schema_upstream_500_raises(mock_qwen):
    """上游 500 → LLMUpstreamError（不重试 schema 校验）。"""
    mock_qwen.set_responses([httpx.Response(500, json={"error": "boom"})])

    with pytest.raises(LLMUpstreamError):
        await_call_of(call_with_schema, prompt="x", schema_model=NormalizationOutput)


# ===== M4.3 normalize_names =====

from app.services.ai.qwen_llm import normalize_names


def test_normalize_names_uses_llm_with_prompt(mock_qwen):
    """normalize_names 必须把 raw_names 注入 NORMALIZE_PROMPT，再走 call_with_schema。"""
    from app.services.ai.prompts import NORMALIZE_PROMPT

    mock_qwen.set_responses([httpx.Response(200, json={
        "choices": [{"message": {
            "content": '{"canonical_names": ["苹果核", "塑料袋"]}'
        }}]
    })])

    # 走统一的 await 助手（同步测试里套 asyncio.run）
    result = await_call_of(normalize_names, ["吃剩的苹果核", "塑料袋"], city_id=1)

    assert result.canonical_names == ["苹果核", "塑料袋"]
    # 验证 prompt 里有 raw_names
    sent = json.loads(mock_qwen.calls[0].content)["messages"][0]["content"]
    assert "吃剩的苹果核" in sent
    assert "规范化" in sent


def test_normalize_names_empty_input_raises():
    """空列表不允许（schema min_length=1）。"""
    with pytest.raises(ValueError):
        await_call_of(normalize_names, [], city_id=1)


def test_normalize_names_too_long_input_raises():
    """raw_names > 10 触发 ValueError（schema 上限）。"""
    with pytest.raises(ValueError):
        await_call_of(normalize_names, [f"x{i}" for i in range(11)], city_id=1)