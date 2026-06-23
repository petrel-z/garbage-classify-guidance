"""通义千问 VL 图像识别测试。

覆盖：
- 合法输出 → VLOutput 实例
- 空 items → VLRecognitionError（语义错误）
- 必须用 QWEN_VL_MODEL（不是 QWEN_LLM_MODEL）
- 上游 5xx → LLMUpstreamError 透传

注：和 qwen_llm.py 用同一个 MockTransport 注入技巧。
"""
import asyncio
import json

import httpx
import pytest

from app.services.ai.qwen_vl import recognize_image, VLRecognitionError
from app.services.ai.qwen_llm import LLMUpstreamError


class _MockRouter:
    def __init__(self):
        self.calls: list[httpx.Request] = []
        self._transport: httpx.MockTransport | None = None

    def set_responses(self, responses: list[httpx.Response]) -> None:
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
    """给 httpx.AsyncClient 强制注入 MockTransport（独立于 test_qwen_llm）。"""
    router = _MockRouter()
    router.set_responses([httpx.Response(500, json={"error": "no mock registered"})])

    orig_init = httpx.AsyncClient.__init__

    def patched_init(self, **kwargs):
        kwargs["transport"] = router._transport
        orig_init(self, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "__init__", patched_init)
    yield router


# M4.5 走 asyncio.run 直接驱动（独立测试文件，不共享 await_call_of）


def test_recognize_image_returns_vloutput(mock_qwen):
    """合法输出 → VLOutput 实例。"""
    from app.schemas.llm_outputs import VLOutput

    mock_qwen.set_responses([httpx.Response(200, json={
        "choices": [{"message": {
            "content": json.dumps({
                "items": [
                    {"name": "苹果核", "confidence": 0.92},
                    {"name": "塑料袋", "confidence": 0.85},
                ]
            }, ensure_ascii=False)
        }}]
    })])

    result = asyncio.run(recognize_image("https://oss.example.com/x.jpg"))
    assert isinstance(result, VLOutput)
    assert len(result.items) == 2
    assert result.items[0].name == "苹果核"
    assert result.items[0].confidence == 0.92


def test_recognize_image_empty_items_raises_recognition_error(mock_qwen):
    """VL 返回空 items（未识别到垃圾）→ VLRecognitionError（语义错误，不是 schema 错）。"""
    # 3 次都返回空（避免重试后被认作上游错误）
    empty_payload = json.dumps({"choices": [{"message": {"content": '{"items": []}'}}]}, ensure_ascii=False)
    empty_resp = httpx.Response(200, content=empty_payload.encode(), headers={"content-type": "application/json"})
    mock_qwen.set_responses([empty_resp, empty_resp, empty_resp])

    with pytest.raises(VLRecognitionError):
        asyncio.run(recognize_image("https://oss.example.com/empty.jpg"))


def test_recognize_image_uses_vl_model(mock_qwen):
    """必须用 QWEN_VL_MODEL（不是 QWEN_LLM_MODEL）。"""
    from app.core.config import get_settings

    mock_qwen.set_responses([httpx.Response(200, json={
        "choices": [{"message": {
            "content": '{"items": [{"name": "x", "confidence": 0.9}]}'
        }}]
    })])

    asyncio.run(recognize_image("https://oss.example.com/x.jpg"))

    sent = json.loads(mock_qwen.calls[0].content)
    assert sent["model"] == get_settings().QWEN_VL_MODEL


def test_recognize_image_upstream_error_propagates(mock_qwen):
    """上游 500 → LLMUpstreamError 透传（让 M7 决定怎么降级）。"""
    mock_qwen.set_responses([httpx.Response(500, json={"error": "boom"})])

    with pytest.raises(LLMUpstreamError):
        asyncio.run(recognize_image("https://oss.example.com/x.jpg"))


def test_recognize_image_empty_url_raises():
    """image_url 空 → ValueError（前置校验）。"""
    with pytest.raises(ValueError):
        asyncio.run(recognize_image(""))