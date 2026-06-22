"""冒烟测试：验证 FastAPI 应用能启动、健康检查和占位端点可用。"""


def test_app_creates():
    """应用实例能创建不报错。"""
    from app.main import app

    assert app is not None


def test_health_endpoint():
    """GET /health 返回 200 + status=ok。"""
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    resp = client.get("/health")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_api_v1_router_mounted():
    """GET /api/v1/ping 返回 200（占位端点，M2 起会替换为 ping 业务）。"""
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    resp = client.get("/api/v1/ping")

    assert resp.status_code == 200
    assert resp.json() == {"message": "pong"}