"""公共依赖注入测试：get_current_user / get_current_admin / get_redis。"""

import os

import pytest


@pytest.fixture
def fake_token(monkeypatch):
    """签发一个 user JWT 供测试用。"""
    monkeypatch.setenv("JWT_SECRET_USER", "u" * 32)
    monkeypatch.setenv("JWT_SECRET_ADMIN", "a" * 32)
    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.core.security import create_access_token
    return create_access_token(
        {"sub": "42", "username": "alice", "current_city_id": 2},
        is_admin=False,
    )


def test_get_current_user_returns_principal(fake_token):
    """带正确 user JWT → 返回 CurrentUser(id=42, username=alice, current_city_id=2)。"""
    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    from app.core.deps import CurrentUser, get_current_user

    app = FastAPI()

    @app.get("/me")
    def me(user: CurrentUser = Depends(get_current_user)) -> dict:
        return {"id": user.id, "username": user.username, "city": user.current_city_id}

    client = TestClient(app)
    r = client.get("/me", headers={"Authorization": f"Bearer {fake_token}"})

    assert r.status_code == 200
    assert r.json() == {"id": 42, "username": "alice", "city": 2}


def test_get_current_user_missing_header_raises_auth_error():
    """没带 Authorization → AuthError(4010)。"""
    from fastapi import FastAPI, Depends
    from fastapi.testclient import TestClient

    from app.core.deps import get_current_user
    from app.core.exceptions import register_exception_handlers
    from app.utils.logger import RequestIDMiddleware

    app = FastAPI()
    app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(app)

    @app.get("/me")
    def me(_=Depends(get_current_user)):
        return {"ok": True}

    client = TestClient(app)
    r = client.get("/me")
    assert r.status_code == 401
    assert r.json()["code"] == 4010


def test_get_current_admin_uses_admin_secret():
    """admin token 用 admin 密钥签发时才能被 get_current_admin 解出来。"""
    os.environ["JWT_SECRET_USER"] = "u" * 32
    os.environ["JWT_SECRET_ADMIN"] = "a" * 32
    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.core.security import create_access_token
    from app.core.deps import get_current_admin

    admin_token = create_access_token(
        {"sub": "1", "username": "root", "role": "super"},
        is_admin=True,
    )

    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()

    @app.get("/admin/me")
    def admin_me(admin=Depends(get_current_admin)):
        return {"id": admin.id, "role": admin.role}

    client = TestClient(app)
    r = client.get("/admin/me", headers={"Authorization": f"Bearer {admin_token}"})

    assert r.status_code == 200
    assert r.json() == {"id": 1, "role": "super"}


def test_get_redis_returns_redis_client():
    """get_redis() 返回同步 Redis 客户端实例（连本地 redis://localhost:6379/0 不强求可达）。"""
    os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.core.deps import get_redis, reset_redis_client

    reset_redis_client()
    client = get_redis()
    # 不实际 ping（CI 没 redis）；只验类型与 host/port
    assert client.connection_pool.connection_kwargs.get("host") == "localhost"
    assert client.connection_pool.connection_kwargs.get("port") == 6379
