"""安全模块：bcrypt 密码哈希 + JWT HS256 签发/解码。

硬规则（来自 CLAUDE.md）：
- bcrypt cost = 12
- 前后台 JWT 密钥隔离（user 签的 token 不能用 admin 密钥解）
"""
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings
from app.core.exceptions import AuthError


# bcrypt cost=12（CLAUDE.md 硬规则）
_password_hash = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,
)


def hash_password(plain: str) -> str:
    """bcrypt(cost=12) 哈希明文密码。"""
    return _password_hash.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """验证明文密码是否匹配已存哈希。失败返回 False（不抛异常）。"""
    try:
        return _password_hash.verify(plain, hashed)
    except Exception:
        return False


def _secret(is_admin: bool) -> str:
    """根据 is_admin 选 user / admin 密钥。"""
    s = get_settings()
    return s.JWT_SECRET_ADMIN if is_admin else s.JWT_SECRET_USER


def _create_token(
    payload: dict[str, Any],
    *,
    is_admin: bool,
    typ: str,
    expires_seconds: int | None = None,
) -> str:
    """内部统一签发逻辑。"""
    s = get_settings()
    if expires_seconds is None:
        expires_seconds = s.JWT_REFRESH_TTL if typ == "refresh" else s.JWT_ACCESS_TTL
    now = datetime.now(timezone.utc)
    claims = {
        **payload,
        "typ": typ,
        "is_admin": is_admin,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_seconds)).timestamp()),
    }
    return jwt.encode(claims, _secret(is_admin), algorithm="HS256")


def create_access_token(
    payload: dict[str, Any],
    *,
    is_admin: bool = False,
    expires_seconds: int | None = None,
) -> str:
    """签发 access token（默认 60 分钟）。"""
    return _create_token(payload, is_admin=is_admin, typ="access", expires_seconds=expires_seconds)


def create_refresh_token(
    payload: dict[str, Any],
    *,
    is_admin: bool = False,
    expires_seconds: int | None = None,
) -> str:
    """签发 refresh token（默认 30 天）。"""
    return _create_token(payload, is_admin=is_admin, typ="refresh", expires_seconds=expires_seconds)


def decode_token(token: str, *, is_admin: bool) -> dict[str, Any]:
    """解码 JWT。失败一律抛 AuthError(4010)。"""
    try:
        payload = jwt.decode(token, _secret(is_admin), algorithms=["HS256"])
    except JWTError as e:
        raise AuthError(f"token 无效：{e.__class__.__name__}") from e
    return payload
