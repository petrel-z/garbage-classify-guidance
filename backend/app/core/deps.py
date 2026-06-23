"""公共依赖注入。

依赖方向（CLAUDE.md / 设计文档 §3.2）：
- api 层 → deps 层 → core / utils
- deps 层**不写业务**，只做"从请求里抽东西"
"""
from typing import Annotated

import redis
from fastapi import Depends, Header
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthError
from app.core.security import decode_token


# ===== 类型化的 Settings 依赖 =====

SettingsDep = Annotated[Settings, Depends(get_settings)]


# ===== 当前用户 / 管理员 =====

class CurrentUser(BaseModel):
    """从 user JWT 解出来的当前用户（M2 不查 DB）。"""
    id: int
    username: str | None = None
    current_city_id: int | None = None


class CurrentAdmin(BaseModel):
    """从 admin JWT 解出来的当前管理员。"""
    id: int
    username: str | None = None
    role: str | None = None


def _extract_bearer(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError("未登录或 token 缺失")
    return authorization.split(" ", 1)[1].strip()


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    """从 Authorization: Bearer <user_jwt> 里解出 CurrentUser。M3 之前不查 DB。"""
    token = _extract_bearer(authorization)
    payload = decode_token(token, is_admin=False)
    if payload.get("is_admin") is True:
        raise AuthError("token 类型错误：管理员 token 不能用于前台接口")
    if payload.get("typ") != "access":
        raise AuthError("token 类型错误：需要 access token")
    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError, TypeError) as e:
        raise AuthError("token 缺少 sub 字段") from e
    return CurrentUser(
        id=user_id,
        username=payload.get("username"),
        current_city_id=payload.get("current_city_id"),
    )


def get_current_admin(
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentAdmin:
    """从 Authorization: Bearer <admin_jwt> 里解出 CurrentAdmin。"""
    token = _extract_bearer(authorization)
    payload = decode_token(token, is_admin=True)
    if payload.get("is_admin") is not True:
        raise AuthError("token 类型错误：前台 token 不能用于后台接口")
    if payload.get("typ") != "access":
        raise AuthError("token 类型错误：需要 access token")
    try:
        admin_id = int(payload["sub"])
    except (KeyError, ValueError, TypeError) as e:
        raise AuthError("token 缺少 sub 字段") from e
    return CurrentAdmin(
        id=admin_id,
        username=payload.get("username"),
        role=payload.get("role"),
    )


# ===== Redis 客户端 =====

_redis_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    """同步 Redis 客户端（M3 / M8 之前先用 sync，M8 之后切 async）。"""
    global _redis_client
    if _redis_client is None:
        s = get_settings()
        _redis_client = redis.Redis.from_url(s.REDIS_URL, decode_responses=True)
    return _redis_client


def reset_redis_client() -> None:
    """测试用：清掉 singleton 客户端，便于切换 REDIS_URL。"""
    global _redis_client
    _redis_client = None


# ===== DB Session 占位（M3 替换）=====

def get_db():  # pragma: no cover
    """DB session 依赖。M3 会替换为真实的 SQLAlchemy Session。"""
    raise NotImplementedError("get_db() 由 M3 实现并替换")
