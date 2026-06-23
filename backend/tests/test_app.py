"""冒烟测试：FastAPI 应用启动 + 健康检查 + ping 走通整条链路。"""


def test_app_creates():
    from app.main import app

    assert app is not None


def test_health_endpoint():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    resp = client.get("/health")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    assert "x-request-id" in resp.headers


def test_ping_returns_request_id():
    """ping 必须返回 request_id（整条链路验证：中间件 + 异常处理器）。"""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    resp = client.get("/api/v1/ping")

    assert resp.status_code == 200
    body = resp.json()
    assert body["message"] == "pong"
    assert len(body["request_id"]) == 32
    # 响应头与 body 一致
    assert resp.headers["x-request-id"] == body["request_id"]
