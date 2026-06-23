"""安全模块测试：bcrypt cost=12 + JWT HS256 签发/解码。"""

import pytest


def test_hash_and_verify_password():
    """同一明文能 hash + verify；不同明文 verify 失败。"""
    from app.core.security import hash_password, verify_password

    h = hash_password("hunter2-secret")
    assert h != "hunter2-secret"
    assert verify_password("hunter2-secret", h) is True
    assert verify_password("wrong-password", h) is False


def test_hash_uses_bcrypt_cost_12():
    """bcrypt cost 必须是 12（CLAUDE.md 硬规则）。"""
    from app.core.security import _password_hash  # 内部实现细节

    h = _password_hash.hash("x")
    # bcrypt hash 形如 $2b$12$...
    assert h.startswith("$2b$12$") or h.startswith("$2a$12$") or h.startswith("$2y$12$")


def test_create_and_decode_access_token_user():
    """user JWT 签发与解码。"""
    from app.core.security import create_access_token, decode_token

    token = create_access_token({"sub": "42", "username": "alice"}, is_admin=False)
    payload = decode_token(token, is_admin=False)

    assert payload["sub"] == "42"
    assert payload["username"] == "alice"
    assert payload["typ"] == "access"
    assert payload["is_admin"] is False


def test_create_and_decode_refresh_token_user():
    """refresh token typ 必须是 refresh。"""
    from app.core.security import create_refresh_token, decode_token

    token = create_refresh_token({"sub": "42"}, is_admin=False)
    payload = decode_token(token, is_admin=False)

    assert payload["typ"] == "refresh"
    assert payload["sub"] == "42"


def test_decode_admin_token_with_user_secret_raises_auth_error():
    """用 user 密钥签的 token，用 admin 密钥解码必须抛 AuthError（密钥隔离硬规则）。"""
    from app.core.security import create_access_token, decode_token
    from app.core.exceptions import AuthError

    user_token = create_access_token({"sub": "1"}, is_admin=False)
    with pytest.raises(AuthError):
        decode_token(user_token, is_admin=True)


def test_decode_expired_token_raises_auth_error():
    """过期 token 必须抛 AuthError。"""
    from app.core.security import create_access_token, decode_token
    from app.core.exceptions import AuthError

    token = create_access_token({"sub": "1"}, is_admin=False, expires_seconds=-1)
    with pytest.raises(AuthError):
        decode_token(token, is_admin=False)


def test_decode_garbage_token_raises_auth_error():
    """非法字符串必须抛 AuthError（不能泄露内部异常）。"""
    from app.core.security import decode_token
    from app.core.exceptions import AuthError

    with pytest.raises(AuthError):
        decode_token("not.a.valid.jwt", is_admin=False)


def test_decode_admin_token_round_trip():
    """admin token 用 admin 密钥签发/解码。"""
    from app.core.security import create_access_token, decode_token

    token = create_access_token({"sub": "1", "role": "super"}, is_admin=True)
    payload = decode_token(token, is_admin=True)

    assert payload["is_admin"] is True
    assert payload["role"] == "super"
