"""日志 + Request-ID 中间件测试。"""

import json
import logging


def test_request_id_middleware_generates_id():
    """无 X-Request-ID header 时，自动生成 uuid hex。"""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    r = client.get("/health")

    rid = r.headers.get("x-request-id")
    assert rid is not None
    assert len(rid) == 32  # uuid4().hex 长度


def test_request_id_middleware_respects_client_header():
    """客户端带了 X-Request-ID 时，原样回传。"""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    r = client.get("/health", headers={"X-Request-ID": "req-fixed-abc-123"})

    assert r.headers["x-request-id"] == "req-fixed-abc-123"


def test_request_id_echoed_on_error():
    """BizError 响应里 request_id 等于响应头 X-Request-ID。"""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.core.exceptions import NotFoundError, register_exception_handlers
    from app.utils.logger import RequestIDMiddleware

    app = FastAPI()
    app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(app)

    @app.get("/x")
    def x():
        raise NotFoundError("没了")

    client = TestClient(app)
    r = client.get("/x")

    assert r.status_code == 404
    assert r.json()["request_id"] == r.headers["x-request-id"]


def test_json_log_formatter_outputs_valid_json():
    """JSONFormatter 把 LogRecord 序列化成合法 JSON（带 ts/level/msg 字段）。"""
    from app.utils.logger import JSONFormatter

    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="x", level=logging.INFO, pathname="x.py", lineno=1,
        msg="hello %s", args=("world",), exc_info=None,
    )
    output = formatter.format(record)
    data = json.loads(output)

    assert data["level"] == "INFO"
    assert data["msg"] == "hello world"
    assert "ts" in data
