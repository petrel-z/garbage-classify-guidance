"""异常处理器测试：把 BizError + 未捕获 Exception 都包成 {code, message, request_id}。"""


def _client_with_handlers():
    """构造一个装了异常处理器的最小 app。"""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.core.exceptions import BizError, NotFoundError, ParamError, register_exception_handlers
    from app.utils.logger import RequestIDMiddleware

    app = FastAPI()
    app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(app)

    @app.get("/boom-notfound")
    def boom_notfound():
        raise NotFoundError("用户不存在")

    @app.get("/boom-param")
    def boom_param():
        raise ParamError("name 不能为空", detail={"field": "name"})

    @app.get("/boom-unknown")
    def boom_unknown():
        raise RuntimeError("数据库连接失败")

    # raise_server_exceptions=False：模拟生产环境，让未捕获异常走 handler 而不是再抛给测试
    return TestClient(app, raise_server_exceptions=False)


def test_notfound_returns_404_with_envelope():
    client = _client_with_handlers()
    r = client.get("/boom-notfound")
    assert r.status_code == 404
    body = r.json()
    assert body["code"] == 4040
    assert body["message"] == "用户不存在"
    assert "request_id" in body and len(body["request_id"]) > 0


def test_param_returns_400_with_detail():
    client = _client_with_handlers()
    r = client.get("/boom-param")
    assert r.status_code == 400
    body = r.json()
    assert body["code"] == 4000
    assert body["detail"] == {"field": "name"}


def test_unknown_exception_returns_5000():
    """未捕获异常统一包成 5000（不泄露内部堆栈）。"""
    client = _client_with_handlers()
    r = client.get("/boom-unknown")
    assert r.status_code == 500
    body = r.json()
    assert body["code"] == 5000
    assert "RuntimeError" not in body["message"]  # 不暴露异常类名


def test_response_includes_request_id_header():
    """响应头 X-Request-ID 必须存在（与 body.request_id 一致）。"""
    client = _client_with_handlers()
    r = client.get("/boom-notfound")
    assert "x-request-id" in r.headers
    assert r.headers["x-request-id"] == r.json()["request_id"]
