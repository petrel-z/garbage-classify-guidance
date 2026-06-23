# M2 — 后端基础设施 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 M3 起所有模块要复用的"配置加载 / 安全 / 异常 / 依赖 / 工具 / Schema / 日志"全部就位，让一个 `GET /api/v1/ping` 端点能完整跑通"认证 → 异常 → 日志 → Request-ID"整条链路。

**Architecture:** 在 M1 FastAPI 骨架之上，按设计文档 §3.1 的目录树填充 `backend/app/core/`（config、security、exceptions、deps）和 `backend/app/utils/`（oss、cache、throttle、logger）、`backend/app/schemas/`（7 个 Pydantic 文件）。`main.py` 在末尾注册全局异常处理器与 Request-ID 中间件，所有响应统一包成 `{code, message, request_id}`。

**Tech Stack:**
- 配置：pydantic-settings 2.7.1
- 安全：python-jose 3.3.0（JWT HS256）+ passlib[bcrypt] 1.7.4（cost=12）
- Redis：redis-py 5.2.1（同步客户端，M3 之后切 aiomysql 时再升级到 async）
- 日志：stdlib logging + 自写 JSON formatter
- Schema：pydantic 2.10.4（v2 `model_validate_json`）
- 测试：pytest 8.3.4 + fastapi.testclient.TestClient

---

## 工作约定（先读）

- 所有命令默认在仓库根目录 `/Users/petrel/Desktop/软件工程` 执行
- 后端代码全部在 `backend/`，依赖与虚拟环境与 M1 一致：`backend/.venv/`
- 提交粒度：每个 Task 一个 commit，commit message 用 `feat(m2): ...`
- 分支：本模块所有 commit 落在 **`feature/m2-backend-infra`** 分支（从 `feature/m1-scaffolding` 切出）
- 本模块**不写业务代码、不连真实 DB、不连真实 OSS**——所有外部依赖用 mock / 桩
- 凡是会跨模块复用的命名（`Settings`、`BizError`、`get_current_user` 等）必须与设计文档 §3.1 / §9.2 一字不差

---

## 前置（必做，不算 M2 commit）

执行 M2 之前，**先把 M1 残留的 3 个未提交改动收尾**（M1 联调时为修构建错就地改的 TS 配置）：

```bash
cd /Users/petrel/Desktop/软件工程
git status --short
# 应该看到（举例）：
#  M frontend-admin/components.d.ts
#  M frontend-admin/tsconfig.app.json
#  M frontend-user/tsconfig.app.json
```

把这 3 个文件作为单独的 M1 修补 commit（不在 M2 计划内）：

```bash
git add frontend-admin/components.d.ts frontend-admin/tsconfig.app.json frontend-user/tsconfig.app.json
git commit -m "fix(m1): add TS paths for @ alias (TS 6.0 deprecates baseUrl)"
```

然后切到新分支：

```bash
git checkout -b feature/m2-backend-infra
```

> **如果 M1 残留改动已被 commit / 已不存在**：跳过上一段，直接 `git checkout -b feature/m2-backend-infra`。

---

## Task 1: 配置加载（M2.1）

**Files:**
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Modify: `backend/tests/test_app.py`
- Create: `backend/tests/test_config.py`

### Step 1.1: 写失败测试 `backend/tests/test_config.py`

```python
"""配置加载测试：验证 Settings 能从 .env 读到所有字段、字段缺失会报错。"""

import pytest


def test_settings_loads_from_env(monkeypatch):
    """所有字段都通过环境变量注入时，Settings 实例化成功。"""
    monkeypatch.setenv("MYSQL_ROOT_PASSWORD", "root")
    monkeypatch.setenv("MYSQL_DATABASE", "garbage_classify")
    monkeypatch.setenv("MYSQL_USER", "app")
    monkeypatch.setenv("MYSQL_PASSWORD", "app")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_USER", "user-secret-32-chars-minimum-aaaa")
    monkeypatch.setenv("JWT_SECRET_ADMIN", "admin-secret-32-chars-minimum-bbb")
    monkeypatch.setenv("OSS_ACCESS_KEY_ID", "akid")
    monkeypatch.setenv("OSS_ACCESS_KEY_SECRET", "aksecret")
    monkeypatch.setenv("OSS_BUCKET", "garbage-classify-img")
    monkeypatch.setenv("OSS_ENDPOINT", "oss-cn-shanghai.aliyuncs.com")
    monkeypatch.setenv("QWEN_API_KEY", "qwen-key")

    from app.core.config import get_settings

    s = get_settings()

    assert s.MYSQL_ROOT_PASSWORD == "root"
    assert s.MYSQL_DATABASE == "garbage_classify"
    assert s.REDIS_URL == "redis://localhost:6379/0"
    assert s.JWT_SECRET_USER.startswith("user-secret")
    assert s.JWT_SECRET_ADMIN.startswith("admin-secret")
    assert s.JWT_ACCESS_TTL == 3600           # 默认值
    assert s.JWT_REFRESH_TTL == 2592000        # 默认值
    assert s.OSS_BUCKET == "garbage-classify-img"
    assert s.QWEN_VL_MODEL == "qwen-vl-plus"   # 默认值
    assert s.QWEN_LLM_MODEL == "qwen-plus"     # 默认值
    assert s.LOG_LEVEL == "INFO"               # 默认值


def test_settings_cached(monkeypatch):
    """get_settings() 返回单例（lru_cache）。"""
    monkeypatch.setenv("JWT_SECRET_USER", "u" * 32)
    monkeypatch.setenv("JWT_SECRET_ADMIN", "a" * 32)

    from app.core.config import get_settings

    assert get_settings() is get_settings()


def test_settings_missing_required_field(monkeypatch):
    """JWT_SECRET_USER 缺失时应该抛 ValidationError。"""
    monkeypatch.delenv("JWT_SECRET_USER", raising=False)
    monkeypatch.setenv("JWT_SECRET_ADMIN", "a" * 32)

    from app.core.config import get_settings

    # 重新构造 Settings（避开 lru_cache）
    with pytest.raises(Exception):  # pydantic.ValidationError
        from pydantic import ValidationError
        from app.core.config import Settings

        try:
            Settings()  # type: ignore[call-arg]
        except ValidationError:
            pass
        else:
            pytest.fail("expected ValidationError when JWT_SECRET_USER missing")
```

### Step 1.2: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_config.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.core.config'`（3 个测试都红）

### Step 1.3: 写 `backend/app/core/__init__.py`

```python
```

### Step 1.4: 写 `backend/app/core/config.py`

```python
"""配置加载（pydantic-settings）。

所有环境变量集中在这里；其他地方只允许通过 get_settings() 取，
不允许直接 os.getenv()。这样测试可以 monkeypatch 覆盖，生产可以走 .env 文件。
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """强类型配置对象。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ===== MySQL =====
    MYSQL_ROOT_PASSWORD: str
    MYSQL_DATABASE: str
    MYSQL_USER: str
    MYSQL_PASSWORD: str
    DATABASE_URL: str = ""  # 由 main.py 在启动时根据以上 4 个字段拼出来

    # ===== Redis =====
    REDIS_URL: str

    # ===== JWT（前后台两套密钥隔离）=====
    JWT_SECRET_USER: str
    JWT_SECRET_ADMIN: str
    JWT_ACCESS_TTL: int = 3600            # 60 min
    JWT_REFRESH_TTL: int = 2592000        # 30 days

    # ===== 阿里云 OSS =====
    OSS_ACCESS_KEY_ID: str
    OSS_ACCESS_KEY_SECRET: str
    OSS_BUCKET: str
    OSS_ENDPOINT: str

    # ===== 通义千问 =====
    QWEN_API_KEY: str
    QWEN_VL_MODEL: str = "qwen-vl-plus"
    QWEN_LLM_MODEL: str = "qwen-plus"

    # ===== 日志 =====
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """单例 Settings；测试可以用 monkeypatch 改 env 后调用 get_settings.cache_clear()。"""
    return Settings()
```

### Step 1.5: 跑测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_config.py -v
```

Expected: 3 passed

### Step 1.6: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/app/core backend/tests/test_config.py
git commit -m "feat(m2): add pydantic-settings config loader with two JWT secrets"
```

---

## Task 2: 安全模块（M2.2）

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/tests/test_security.py`

### Step 2.1: 写失败测试 `backend/tests/test_security.py`

```python
"""安全模块测试：bcrypt cost=12 + JWT HS256 签发/解码。"""

import time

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
```

### Step 2.2: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_security.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.core.security'`（8 个测试都红）

### Step 2.3: 写 `backend/app/core/security.py`

```python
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
```

### Step 2.4: 跑测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_security.py -v
```

Expected: 8 passed

### Step 2.5: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/app/core/security.py backend/tests/test_security.py
git commit -m "feat(m2): add bcrypt + dual-secret JWT sign and decode"
```

---

## Task 3: 统一异常与错误码（M2.3）

**Files:**
- Create: `backend/app/core/exceptions.py`
- Create: `backend/tests/test_exceptions.py`
- Create: `backend/tests/test_error_handlers.py`

### Step 3.1: 写失败测试 `backend/tests/test_exceptions.py`

```python
"""自定义异常与错误码测试。"""

import pytest


def test_biz_error_attributes():
    """BizError 默认 code=2000 / http=200；message/detail 可覆盖。"""
    from app.core.exceptions import BizError

    e = BizError("默认业务错误", detail={"x": 1})
    assert e.code == 2000
    assert e.message == "默认业务错误"
    assert e.http_status == 200
    assert e.detail == {"x": 1}


def test_biz_error_subclass_overrides_code():
    """子类通过类属性覆盖 code/http_status（这是我们的设计）。"""
    from app.core.exceptions import NotFoundError

    e = NotFoundError("用户不存在")
    assert e.code == 4040
    assert e.http_status == 404
    assert e.message == "用户不存在"


def test_biz_error_to_response_shape():
    """to_dict() 返回 {code, message, request_id, detail}。"""
    from app.core.exceptions import BizError

    e = BizError(4040, "资源不存在", http_status=404)
    d = e.to_response(request_id="req-abc-123")
    assert d == {
        "code": 4040,
        "message": "资源不存在",
        "request_id": "req-abc-123",
        "detail": {},
    }


def test_param_error_subclass():
    """ParamError 默认 code=4000 / http=400。"""
    from app.core.exceptions import ParamError

    e = ParamError("name 不能为空")
    assert e.code == 4000
    assert e.http_status == 400
    assert e.message == "name 不能为空"


def test_auth_error_subclass():
    """AuthError 默认 code=4010 / http=401。"""
    from app.core.exceptions import AuthError

    e = AuthError()
    assert e.code == 4010
    assert e.http_status == 401


def test_forbidden_error_subclass():
    from app.core.exceptions import ForbiddenError

    assert ForbiddenError().code == 4030
    assert ForbiddenError().http_status == 403


def test_notfound_error_subclass():
    from app.core.exceptions import NotFoundError

    assert NotFoundError().code == 4040
    assert NotFoundError().http_status == 404


def test_conflict_error_subclass():
    from app.core.exceptions import ConflictError

    assert ConflictError().code == 4090
    assert ConflictError().http_status == 409


def test_rate_limit_error_subclass():
    from app.core.exceptions import RateLimitError

    assert RateLimitError().code == 4290
    assert RateLimitError().http_status == 429


def test_upstream_error_subclass():
    """5030 = 上游不可用（通义 / OSS）。"""
    from app.core.exceptions import UpstreamError

    assert UpstreamError().code == 5030
    assert UpstreamError().http_status == 503


def test_all_nine_codes_unique():
    """9 个业务码必须唯一，不能有重复。"""
    from app.core.exceptions import (
        BizError, ParamError, AuthError, ForbiddenError,
        NotFoundError, ConflictError, RateLimitError, UpstreamError,
    )

    subclasses = [ParamError, AuthError, ForbiddenError, NotFoundError,
                 ConflictError, RateLimitError, UpstreamError]
    codes = {c().code for c in subclasses}
    assert len(codes) == 7
    # 加上 BizError(2000) 成功位 = 8 个；5000 留给未捕获异常（未在此处定义为子类）
    assert 2000 not in codes
    assert 5000 not in codes
```

### Step 3.2: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_exceptions.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.core.exceptions'`（9 个测试都红）

### Step 3.3: 写 `backend/app/core/exceptions.py`

```python
"""统一异常与业务码。

业务码规则（CLAUDE.md）：4 位 = HTTP 码 + 末尾 0。
- 2000 成功（默认响应）
- 4000 参数
- 4010 未认证
- 4030 无权限
- 4040 不存在
- 4090 冲突
- 4290 限流
- 5000 内部错误（未捕获异常兜底）
- 5030 上游不可用
"""
from typing import Any


class BizError(Exception):
    """所有业务异常的基类。"""

    code: int = 2000          # 子类必须覆盖
    http_status: int = 200    # 子类必须覆盖

    def __init__(self, message: str | None = None, *, detail: dict[str, Any] | None = None):
        self.message = message or self.__class__.__name__
        self.detail = detail or {}
        super().__init__(self.message)

    def to_response(self, request_id: str) -> dict[str, Any]:
        """序列化到响应体。所有响应统一长这样：{code, message, request_id, detail}。"""
        return {
            "code": self.code,
            "message": self.message,
            "request_id": request_id,
            "detail": self.detail,
        }


class ParamError(BizError):
    code = 4000
    http_status = 400


class AuthError(BizError):
    code = 4010
    http_status = 401


class ForbiddenError(BizError):
    code = 4030
    http_status = 403


class NotFoundError(BizError):
    code = 4040
    http_status = 404


class ConflictError(BizError):
    code = 4090
    http_status = 409


class RateLimitError(BizError):
    code = 4290
    http_status = 429


class UpstreamError(BizError):
    """通义 / OSS 等第三方不可用。"""
    code = 5030
    http_status = 503
```

### Step 3.4: 跑测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_exceptions.py -v
```

Expected: 9 passed

### Step 3.5: 写失败测试 `backend/tests/test_error_handlers.py`

```python
"""异常处理器测试：把 BizError + 未捕获 Exception 都包成 {code, message, request_id}。"""


def _client_with_handlers():
    """构造一个装了异常处理器的最小 app。"""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.core.exceptions import BizError, NotFoundError, ParamError, register_exception_handlers

    app = FastAPI()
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

    return TestClient(app)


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
```

### Step 3.6: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_error_handlers.py -v
```

Expected: `AttributeError: module 'app.core.exceptions' has no attribute 'register_exception_handlers'`（4 个测试都红）

### Step 3.7: 扩展 `backend/app/core/exceptions.py`（追加 register_exception_handlers）

在文件末尾追加：

```python
"""统一异常处理（追加在文件末尾）。"""
import logging
from typing import TYPE_CHECKING

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = logging.getLogger(__name__)


def register_exception_handlers(app: "FastAPI") -> None:
    """注册全局异常处理器。所有响应统一为 {code, message, request_id, detail}。"""

    @app.exception_handler(BizError)
    async def _biz_handler(request: Request, exc: BizError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        return JSONResponse(
            status_code=exc.http_status,
            content=exc.to_response(request_id),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        """FastAPI / Starlette 自身抛的 HTTPException（如 405）也包成业务码。"""
        request_id = getattr(request.state, "request_id", "")
        code_map = {401: 4010, 403: 4030, 404: 4040}
        code = code_map.get(exc.status_code, 5000)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": code,
                "message": str(exc.detail),
                "request_id": request_id,
                "detail": {},
            },
        )

    @app.exception_handler(Exception)
    async def _unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
        """未捕获异常 = 5000。不暴露内部堆栈。"""
        request_id = getattr(request.state, "request_id", "")
        logger.exception("unhandled exception", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={
                "code": 5000,
                "message": "服务异常，请稍后重试",
                "request_id": request_id,
                "detail": {},
            },
        )
```

### Step 3.8: 跑测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_exceptions.py tests/test_error_handlers.py -v
```

Expected: 13 passed

### Step 3.9: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/app/core/exceptions.py backend/tests/test_exceptions.py backend/tests/test_error_handlers.py
git commit -m "feat(m2): add 9 business codes and unified exception envelope"
```

---

## Task 4: 公共依赖注入（M2.4）

**Files:**
- Create: `backend/app/core/deps.py`
- Create: `backend/tests/test_deps.py`

### Step 4.1: 写失败测试 `backend/tests/test_deps.py`

```python
"""公共依赖注入测试：get_current_user / get_current_admin。"""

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

    from app.core.deps import get_current_user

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

    app = FastAPI()

    @app.get("/me")
    def me(_=Depends(get_current_user)):
        return {"ok": True}

    client = TestClient(app)
    r = client.get("/me")
    assert r.status_code == 401
    assert r.json()["code"] == 4010


def test_get_current_admin_uses_admin_secret():
    """admin token 用 admin 密钥签发时才能被 get_current_admin 解出来。"""
    import os
    from fastapi import FastAPI, Depends
    from fastapi.testclient import TestClient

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
    import os
    os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.core.deps import get_redis

    client = get_redis()
    # 不实际 ping（CI 没 redis）；只验类型与 host/port
    assert client.connection_pool.connection_kwargs.get("host") == "localhost"
    assert client.connection_pool.connection_kwargs.get("port") == 6379
```

### Step 4.2: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_deps.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.core.deps'`（4 个测试都红）

### Step 4.3: 写 `backend/app/core/deps.py`

```python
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
from app.core.exceptions import AuthError, NotFoundError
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
    if payload.get("is_admin") is not False:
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
```

### Step 4.4: 跑测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_deps.py -v
```

Expected: 4 passed

### Step 4.5: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/app/core/deps.py backend/tests/test_deps.py
git commit -m "feat(m2): add deps for current user, admin and redis client"
```

---

## Task 5: 工具层 — OSS / Cache / Throttle（M2.5）

**Files:**
- Create: `backend/app/utils/__init__.py`
- Create: `backend/app/utils/oss.py`
- Create: `backend/app/utils/cache.py`
- Create: `backend/app/utils/throttle.py`
- Create: `backend/tests/test_oss.py`
- Create: `backend/tests/test_cache.py`
- Create: `backend/tests/test_throttle.py`

### Step 5.1: 写 `backend/app/utils/__init__.py`

```python
```

### Step 5.2: 写失败测试 `backend/tests/test_oss.py`

```python
"""OSS 客户端测试：不连真 OSS，只验 URL 生成格式与 lazy 初始化。"""

import pytest


@pytest.fixture(autouse=True)
def _oss_env(monkeypatch):
    monkeypatch.setenv("OSS_ACCESS_KEY_ID", "test-akid")
    monkeypatch.setenv("OSS_ACCESS_KEY_SECRET", "test-aksecret")
    monkeypatch.setenv("OSS_BUCKET", "garbage-classify-img")
    monkeypatch.setenv("OSS_ENDPOINT", "oss-cn-shanghai.aliyuncs.com")
    from app.core.config import get_settings
    get_settings.cache_clear()
    yield


def test_oss_object_key_format():
    """key 形如 2026-06-22/<uuid>.jpg；按天分目录。"""
    from app.utils.oss import build_object_key

    key = build_object_key("jpg")
    assert key.startswith("2026-06-22/")
    assert key.endswith(".jpg")
    # uuid4().hex 长度 = 32
    assert len(key.split("/", 1)[1].split(".")[0]) == 32


def test_oss_public_url_format():
    """public_url(key) 返回 https://<bucket>.<endpoint>/<key>。"""
    from app.utils.oss import public_url

    url = public_url("2026-06-22/abc.jpg")
    assert url == "https://garbage-classify-img.oss-cn-shanghai.aliyuncs.com/2026-06-22/abc.jpg"


def test_oss_client_lazy_init():
    """get_oss_client() 首次调用才创建 bucket，重复调用返同一实例。"""
    from app.utils import oss

    # 重置 singleton
    oss._client = None

    c1 = oss.get_oss_client()
    c2 = oss.get_oss_client()
    assert c1 is c2
```

### Step 5.3: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_oss.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.utils'`（3 个测试都红）

### Step 5.4: 写 `backend/app/utils/oss.py`

```python
"""阿里云 OSS 客户端封装。

M2 只做 lazy 初始化 + URL/key 生成。真实 upload_bytes 在 M7 接入。
"""
import datetime as _dt
import uuid

import oss2

from app.core.config import get_settings

_client: oss2.Bucket | None = None


def get_oss_client() -> oss2.Bucket:
    """lazy 初始化 OSS Bucket 客户端；单例。"""
    global _client
    if _client is None:
        s = get_settings()
        auth = oss2.Auth(s.OSS_ACCESS_KEY_ID, s.OSS_ACCESS_KEY_SECRET)
        _client = oss2.Bucket(auth, s.OSS_ENDPOINT, s.OSS_BUCKET)
    return _client


def build_object_key(ext: str) -> str:
    """按天分目录生成对象 key：YYYY-MM-DD/<uuid4_hex>.<ext>。"""
    today = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")
    return f"{today}/{uuid.uuid4().hex}.{ext.lstrip('.')}"


def public_url(key: str) -> str:
    """拼出 OSS 公开访问 URL。"""
    s = get_settings()
    return f"https://{s.OSS_BUCKET}.{s.OSS_ENDPOINT}/{key}"


def reset_oss_client() -> None:
    """测试用：清 singleton。"""
    global _client
    _client = None
```

### Step 5.5: 跑测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_oss.py -v
```

Expected: 3 passed

### Step 5.6: 写失败测试 `backend/tests/test_cache.py`

```python
"""Redis 缓存 + 装饰器测试（用 fakeredis 桩，不连真实 Redis）。"""

import pytest


@pytest.fixture
def fake_redis(monkeypatch):
    """把 deps.get_redis() 替换成 fakeredis。"""
    try:
        import fakeredis
    except ImportError:
        pytest.skip("fakeredis 未安装，跳过本测试（M8 加）")
    fake = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("app.core.deps.get_redis", lambda: fake)
    return fake


def test_cached_decorator_stores_and_returns(fake_redis):
    """@cached 首次调用走函数，二次走缓存。"""
    from app.utils.cache import cached

    calls = {"n": 0}

    @cached(key="greet:{name}", ttl=60)
    def greet(name: str) -> str:
        calls["n"] += 1
        return f"hello {name}"

    assert greet("alice") == "hello alice"
    assert greet("alice") == "hello alice"
    assert greet("bob") == "hello bob"
    assert calls["n"] == 2  # alice 走 1 次 + bob 走 1 次


def test_cached_key_format_with_kwargs(fake_redis):
    """key 模板里的 {name} 会被 kwargs 替换。"""
    from app.utils.cache import cached

    @cached(key="city:{city_id}:hot", ttl=60)
    def hot_items(city_id: int) -> str:
        return f"hot for {city_id}"

    assert hot_items(city_id=2) == "hot for 2"
    assert fake_redis.get("city:2:hot") == "hot for 2"


def test_invalidate(fake_redis):
    """invalidate(key) 删除指定 key。"""
    from app.utils.cache import cached, invalidate

    @cached(key="x:{n}", ttl=60)
    def f(n: int) -> int:
        return n * 10

    assert f(3) == 30
    assert fake_redis.get("x:3") == "30"
    invalidate("x:3")
    assert fake_redis.get("x:3") is None
```

### Step 5.7: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_cache.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.utils.cache'`（3 个测试跳过或红）

> 如果本机没装 fakeredis（`pip install fakeredis`），3 个测试会被 skip，属于预期。

### Step 5.8: 写 `backend/app/utils/cache.py`

```python
"""Redis 缓存装饰器 + 失效工具。"""
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from app.core.deps import get_redis

P = ParamSpec("P")
R = TypeVar("R")


def cached(key: str, ttl: int = 3600) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Redis 缓存装饰器。

    用法：
        @cached(key="city:{city_id}:categories", ttl=7*24*3600)
        async def get_categories(city_id: int) -> list[Category]:
            ...

    key 模板中的 {name} 会被函数 kwargs 替换。
    """
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            redis_key = _render_key(key, kwargs)
            r = get_redis()
            cached_value = r.get(redis_key)
            if cached_value is not None:
                return cached_value  # type: ignore[return-value]
            result = func(*args, **kwargs)
            r.set(redis_key, result, ex=ttl)
            return result
        return wrapper
    return decorator


def invalidate(*keys: str) -> int:
    """删除一个或多个 cache key，返回实际删除条数。"""
    r = get_redis()
    return r.delete(*keys)


def _render_key(template: str, params: dict) -> str:
    """把 key 模板里的 {name} 用 params 替换；缺字段原样保留。"""
    try:
        return template.format(**params)
    except KeyError:
        return template
```

### Step 5.9: 跑测试，确认通过或 skip

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_cache.py -v
```

Expected: 3 passed 或 3 skipped（取决于是否装了 fakeredis）。两种结果都接受。

### Step 5.10: 写失败测试 `backend/tests/test_throttle.py`

```python
"""限流测试（用 fakeredis 桩）：N 次内通过，第 N+1 次拒绝。"""

import pytest


@pytest.fixture
def fake_redis(monkeypatch):
    try:
        import fakeredis
    except ImportError:
        pytest.skip("fakeredis 未安装，跳过本测试")
    fake = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("app.core.deps.get_redis", lambda: fake)
    return fake


def test_under_limit_passes(fake_redis):
    """3 次请求在 limit=5 窗口内，全部通过。"""
    from app.utils.throttle import check_rate_limit

    for _ in range(3):
        ok, remaining = check_rate_limit("user:1:recognize", limit=5, window_seconds=60)
        assert ok is True
    assert fake_redis.get("ratelimit:user:1:recognize") == "3"


def test_over_limit_rejects(fake_redis):
    """达到 limit 后，下一次直接拒绝。"""
    from app.utils.throttle import check_rate_limit

    for _ in range(5):
        check_rate_limit("ip:1.2.3.4:login", limit=5, window_seconds=60)
    ok, remaining = check_rate_limit("ip:1.2.3.4:login", limit=5, window_seconds=60)

    assert ok is False
    assert remaining == 0


def test_separate_keys_are_independent(fake_redis):
    """不同 key 限流互不影响。"""
    from app.utils.throttle import check_rate_limit

    for _ in range(5):
        check_rate_limit("user:1:recognize", limit=5, window_seconds=60)

    # 另一个用户不受影响
    ok, _ = check_rate_limit("user:2:recognize", limit=5, window_seconds=60)
    assert ok is True
```

### Step 5.11: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_throttle.py -v
```

Expected: skip 或红。

### Step 5.12: 写 `backend/app/utils/throttle.py`

```python
"""Redis 限流（token bucket 简化版）。

用法：
    ok, remaining = check_rate_limit(
        key=f"user:{user_id}:recognize",
        limit=10,
        window_seconds=60,
    )
    if not ok:
        raise RateLimitError()

策略：固定窗口。key 形如 `ratelimit:{action_key}`。
"""
from app.core.deps import get_redis


def check_rate_limit(
    action_key: str,
    *,
    limit: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """原子地"递增+读+置 TTL"。

    返回 (是否允许, 剩余配额)。
    - ok=True：还在配额内
    - ok=False：已达上限
    """
    r = get_redis()
    redis_key = f"ratelimit:{action_key}"
    pipe = r.pipeline()
    pipe.incr(redis_key)
    pipe.expire(redis_key, window_seconds, nx=True)  # 仅首次设 TTL
    pipe.get(redis_key)
    results = pipe.execute()
    current = int(results[2] or 0)

    if current > limit:
        return False, 0
    return True, limit - current
```

### Step 5.13: 跑测试，确认通过或 skip

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_throttle.py -v
```

Expected: 3 passed 或 3 skipped。

### Step 5.14: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/app/utils backend/tests/test_oss.py backend/tests/test_cache.py backend/tests/test_throttle.py
git commit -m "feat(m2): add OSS client, Redis cache decorator and throttle"
```

---

## Task 6: Pydantic Schema（M2.6）

**Files:**
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/auth.py`
- Create: `backend/app/schemas/recognition.py`
- Create: `backend/app/schemas/history.py`
- Create: `backend/app/schemas/city.py`
- Create: `backend/app/schemas/item.py`
- Create: `backend/app/schemas/feedback.py`
- Create: `backend/app/schemas/llm_outputs.py`
- Create: `backend/tests/test_schemas.py`

### Step 6.1: 写 `backend/app/schemas/__init__.py`

```python
"""Schema 聚合导出。"""
from app.schemas.auth import LoginReq, RegisterReq, TokenResp
from app.schemas.city import CityItem
from app.schemas.feedback import FeedbackCreateReq
from app.schemas.history import HistoryItem, HistoryListResp
from app.schemas.item import ItemCreateReq, ItemDetail
from app.schemas.llm_outputs import (
    ItemCompletionOutput,
    NormalizationOutput,
    VLItem,
    VLOutput,
)
from app.schemas.recognition import RecognizeImageResp, RecognizeTextReq

__all__ = [
    "LoginReq", "RegisterReq", "TokenResp",
    "CityItem",
    "FeedbackCreateReq",
    "HistoryItem", "HistoryListResp",
    "ItemCreateReq", "ItemDetail",
    "ItemCompletionOutput", "NormalizationOutput", "VLItem", "VLOutput",
    "RecognizeImageResp", "RecognizeTextReq",
]
```

### Step 6.2: 写 `backend/app/schemas/auth.py`

```python
"""认证相关 schema。"""
from pydantic import BaseModel, Field


class RegisterReq(BaseModel):
    """注册请求。"""
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=64)
    phone: str | None = Field(None, pattern=r"^1[3-9]\d{9}$")
    email: str | None = Field(None, pattern=r"^[^@]+@[^@]+\.[^@]+$")


class LoginReq(BaseModel):
    """登录请求。"""
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=1, max_length=64)


class TokenResp(BaseModel):
    """登录/刷新响应。"""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = 3600
```

### Step 6.3: 写 `backend/app/schemas/recognition.py`

```python
"""识别接口 schema（请求/响应外壳）。"""
from pydantic import BaseModel, Field


class RecognizeTextReq(BaseModel):
    """文字查询请求。"""
    text: str = Field(..., min_length=1, max_length=20)
    city_id: int = Field(..., gt=0)


class RecognizeImageResp(BaseModel):
    """拍照识别响应（M7 会接真实 Pipeline，这里只是外壳）。"""
    query_type: str = "photo"
    city: str
    items: list[dict] = Field(default_factory=list)
    recognition_time_ms: int = 0
    history_id: int | None = None
```

### Step 6.4: 写 `backend/app/schemas/history.py`

```python
"""历史记录 schema。"""
from pydantic import BaseModel, Field


class HistoryItem(BaseModel):
    """历史列表中的一条。"""
    id: int
    query_type: str           # 'photo' | 'text'
    thumbnail: str | None = None
    preview: str = ""
    created_at: str           # ISO 8601


class HistoryListResp(BaseModel):
    """历史列表响应。"""
    total: int
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    items: list[HistoryItem] = Field(default_factory=list)
```

### Step 6.5: 写 `backend/app/schemas/city.py`

```python
"""城市 schema。"""
from pydantic import BaseModel


class CityItem(BaseModel):
    """一个城市的最小信息。"""
    id: int
    name: str
    code: str          # 'sh' / 'bj' / 'gz'
    enabled: bool = True
```

### Step 6.6: 写 `backend/app/schemas/item.py`

```python
"""垃圾条目 schema。"""
from pydantic import BaseModel, Field


class ItemCreateReq(BaseModel):
    """后台新建条目请求。"""
    canonical_name: str = Field(..., min_length=1, max_length=64)
    city_id: int = Field(..., gt=0)
    category_id: int = Field(..., gt=0)
    definition: str = Field(..., min_length=5, max_length=500)
    processing_method: str = Field(..., min_length=5, max_length=500)
    disposal_notes: str = Field(default="", max_length=500)
    aliases: list[str] = Field(default_factory=list)


class ItemDetail(BaseModel):
    """前台返回的条目详情。"""
    id: int
    canonical_name: str
    city: str
    category: str
    category_color: str
    definition: str
    processing_method: str
    disposal_notes: str = ""
```

### Step 6.7: 写 `backend/app/schemas/feedback.py`

```python
"""反馈 schema。"""
from pydantic import BaseModel, Field


class FeedbackCreateReq(BaseModel):
    """前台提交反馈。"""
    content: str = Field(..., min_length=1, max_length=500)
    contact: str | None = Field(None, max_length=64)
```

### Step 6.8: 写 `backend/app/schemas/llm_outputs.py`（关键单列）

```python
"""LLM 输出强校验 Schema。

所有 LLM 调用点都用 call_with_schema(prompt, schema_model) 走 Pydantic 校验。
category_code 必须是合法 4 分类之一，越界直接抛错（CLAUDE.md 硬规则）。
"""
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# ===== ① VL 图像识别 =====

class VLItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=32)
    confidence: float = Field(..., ge=0.0, le=1.0)


class VLOutput(BaseModel):
    """VL 识别输出：图里所有识别到的物体。"""
    items: list[VLItem] = Field(..., min_length=1, max_length=10)


# ===== ② 名称规范化 =====

class NormalizationOutput(BaseModel):
    """名称规范化输出：与输入等长，按顺序对应。"""
    canonical_names: list[str] = Field(..., min_length=1, max_length=10)

    @field_validator("canonical_names")
    @classmethod
    def _check_each_length(cls, v: list[str]) -> list[str]:
        for name in v:
            if not (1 <= len(name) <= 32):
                raise ValueError(f"规范名长度越界: {name!r}")
        return v


# ===== ④ 条目详情补全 =====

CATEGORY_CODES = ("recyclable", "hazardous", "wet", "dry")


class ItemCompletionOutput(BaseModel):
    """条目详情补全输出。"""
    category_code: Literal["recyclable", "hazardous", "wet", "dry"]
    definition: str = Field(..., min_length=5, max_length=500)
    processing_method: str = Field(..., min_length=5, max_length=500)
    disposal_notes: str = Field(default="", max_length=500)
```

### Step 6.9: 写失败测试 `backend/tests/test_schemas.py`

```python
"""Schema 强校验测试：尤其是 LLM 输出的 category_code 枚举。"""

import pytest


def test_recognize_text_req_too_long():
    from pydantic import ValidationError
    from app.schemas.recognition import RecognizeTextReq

    with pytest.raises(ValidationError):
        RecognizeTextReq(text="x" * 21, city_id=1)


def test_item_completion_output_accepts_legal_category():
    from app.schemas.llm_outputs import ItemCompletionOutput

    o = ItemCompletionOutput(
        category_code="wet",
        definition="水果食用后的果核残余",
        processing_method="沥干水分后投入湿垃圾桶",
    )
    assert o.category_code == "wet"


def test_item_completion_output_rejects_illegal_category():
    """category_code 不在 4 个合法值内 → 致命错（不重试）。"""
    from pydantic import ValidationError
    from app.schemas.llm_outputs import ItemCompletionOutput

    with pytest.raises(ValidationError):
        ItemCompletionOutput(
            category_code="unknown",
            definition="x" * 10,
            processing_method="x" * 10,
        )


def test_normalization_output_validates_each_length():
    from pydantic import ValidationError
    from app.schemas.llm_outputs import NormalizationOutput

    with pytest.raises(ValidationError):
        NormalizationOutput(canonical_names=["x" * 100])


def test_vl_output_confidence_out_of_range():
    from pydantic import ValidationError
    from app.schemas.llm_outputs import VLOutput

    with pytest.raises(ValidationError):
        VLOutput(items=[{"name": "x", "confidence": 1.5}])


def test_register_req_password_too_short():
    from pydantic import ValidationError
    from app.schemas.auth import RegisterReq

    with pytest.raises(ValidationError):
        RegisterReq(username="alice", password="short")


def test_token_resp_defaults():
    from app.schemas.auth import TokenResp

    t = TokenResp(access_token="a", refresh_token="b")
    assert t.token_type == "Bearer"
    assert t.expires_in == 3600


def test_history_list_resp_pagination_defaults():
    from app.schemas.history import HistoryListResp

    h = HistoryListResp(total=0)
    assert h.page == 1
    assert h.page_size == 20
    assert h.items == []
```

### Step 6.10: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_schemas.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.schemas'`（8 个测试都红）

### Step 6.11: 跑测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_schemas.py -v
```

Expected: 8 passed

### Step 6.12: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/app/schemas backend/tests/test_schemas.py
git commit -m "feat(m2): add Pydantic schemas including LLM outputs with category enum"
```

---

## Task 7: 日志与 Request-ID（M2.7）

**Files:**
- Create: `backend/app/utils/logger.py`
- Modify: `backend/app/main.py`
- Modify: `backend/tests/test_app.py`
- Create: `backend/tests/test_logger.py`

### Step 7.1: 写失败测试 `backend/tests/test_logger.py`

```python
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
```

### Step 7.2: 跑测试，确认失败

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/test_logger.py -v
```

Expected: `ModuleNotFoundError: No module named 'app.utils.logger'`（4 个测试都红）

### Step 7.3: 写 `backend/app/utils/logger.py`

```python
"""结构化 JSON 日志 + Request-ID 中间件。

日志格式（一行 JSON）：
{"ts": "2026-06-22T10:30:00.123+08:00", "level": "INFO", "msg": "...", "request_id": "..."}

中间件职责：
1. 从 header X-Request-ID 读；没有就生成 uuid4().hex
2. 塞到 request.state.request_id
3. 响应头 X-Request-ID 回传
"""
import datetime as _dt
import json
import logging
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class JSONFormatter(logging.Formatter):
    """输出单行 JSON，方便 Docker / Loki / 答辩演示时 jq 解析。"""

    DEFAULT_KEYS = {
        "name", "msg", "args", "levelname", "levelno", "pathname",
        "filename", "module", "exc_info", "exc_text", "stack_info",
        "lineno", "funcName", "created", "msecs", "relativeCreated",
        "thread", "threadName", "processName", "process", "message",
        "asctime",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "ts": _dt.datetime.fromtimestamp(
                record.created, tz=_dt.timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "msg": record.getMessage(),
            "logger": record.name,
        }
        # 把 extra 字段拼进去（request_id / user_id / method / path 等）
        for key, value in record.__dict__.items():
            if key not in self.DEFAULT_KEYS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str = "INFO") -> None:
    """初始化 root logger：JSON formatter + stdout。

    调用一次即可（main.py 启动时调）。
    """
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())

    root = logging.getLogger()
    # 清掉 uvicorn 默认 handler，避免重复输出
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())


class RequestIDMiddleware(BaseHTTPMiddleware):
    """每个请求注入 X-Request-ID 到 request.state 与响应头。"""

    async def dispatch(self, request: Request, call_next) -> Response:
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response
```

### Step 7.4: 改 `backend/app/main.py`

完整覆盖为：

```python
"""FastAPI 入口。"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.utils.logger import RequestIDMiddleware, configure_logging


def create_app() -> FastAPI:
    """工厂函数。"""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    logger = logging.getLogger(__name__)

    app = FastAPI(
        title="智能垃圾分类指导系统",
        version="0.2.0",
        description="拍照/文字查垃圾分类 — M2 后端基础设施",
    )

    # CORS：开发期全放开；M8 会收紧到白名单
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Request-ID 必须在 CORS 之后注册（中间件执行顺序 = 后注册先执行）
    app.add_middleware(RequestIDMiddleware)

    # 统一异常响应
    register_exception_handlers(app)

    # ===== 路由 =====

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/v1/ping")
    def ping() -> dict:
        """M2 ping 端点：返回 server 时间 + request_id，验证整条链路。"""
        return {
            "message": "pong",
            "request_id": __import__("uuid").uuid4().hex,
        }

    logger.info("app ready", extra={"version": "0.2.0"})
    return app


app = create_app()
```

### Step 7.5: 更新 `backend/tests/test_app.py`

把原来的 `test_api_v1_router_mounted` 改为更精确的检查（response 里有 request_id）：

完整覆盖为：

```python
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
```

### Step 7.6: 跑所有 M2 测试，确认通过

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/ -v
```

Expected: 全部通过。粗算：

| Task | 通过数 | 备注 |
|------|--------|------|
| M2.1 config | 3 | |
| M2.2 security | 8 | |
| M2.3 exceptions + handlers | 13 | |
| M2.4 deps | 4 | |
| M2.5 oss / cache / throttle | 3 + 3(skip?) + 3(skip?) | 取决于 fakeredis |
| M2.6 schemas | 8 | |
| M2.7 logger | 4 + 3（原 app 测试更新） | |
| **合计** | **49+** | |

### Step 7.7: 启动 dev server 手验

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

另开终端：

```bash
# 1. 健康检查 → 应看到 X-Request-ID 响应头 + JSON 一行日志
curl -i http://localhost:8000/health
# Expected: HTTP/1.1 200 OK + X-Request-ID: <32 chars>
# Expected body: {"status":"ok"}

# 2. ping → 返回 request_id
curl -s http://localhost:8000/api/v1/ping | python3 -m json.tool
# Expected: { "message": "pong", "request_id": "..." }

# 3. 客户端带 X-Request-ID → 服务端原样回传
curl -i -H "X-Request-ID: my-test-001" http://localhost:8000/health
# Expected: X-Request-ID: my-test-001

# 4. 不存在的路径 → 4040 + envelope
curl -i http://localhost:8000/no-such-path
# Expected: HTTP/1.1 404 + body {"code":4040,"message":"Not Found","request_id":"...","detail":{}}

# 5. 浏览器访问 http://localhost:8000/docs → 看到 Swagger UI
```

Ctrl+C 关掉 dev server。

### Step 7.8: Commit

```bash
cd /Users/petrel/Desktop/软件工程
git add backend/app/utils/logger.py backend/app/main.py backend/tests/test_logger.py backend/tests/test_app.py
git commit -m "feat(m2): add JSON logging and request-id middleware with envelope"
```

---

## Self-Review（写完后必跑）

执行人对照 M2 验收清单自查（不必提交，仅个人核对）：

- [ ] **9 个业务码全部定义且唯一**：`tests/test_exceptions.py::test_all_nine_codes_unique` 通过
- [ ] **响应统一信封 `{code, message, request_id, detail}`**：`tests/test_error_handlers.py` 4 个测试通过
- [ ] **bcrypt cost = 12**：`tests/test_security.py::test_hash_uses_bcrypt_cost_12` 通过
- [ ] **JWT 前后台密钥隔离**：`tests/test_security.py::test_decode_admin_token_with_user_secret_raises_auth_error` 通过
- [ ] **Request-ID 进响应头 + body**：`tests/test_logger.py::test_request_id_echoed_on_error` 通过
- [ ] **所有 schema 强校验**：`tests/test_schemas.py` 8 个通过（特别：`test_item_completion_output_rejects_illegal_category` 必须红-绿）
- [ ] **限流 / cache 装饰器能用**：`tests/test_throttle.py` 与 `tests/test_cache.py` 至少不红（fakeredis 缺失则 skip）
- [ ] **dev server 手验 5 步全过**

---

## 验收（端到端）

按 `tasks.md` M2 验收口径：

> 手写一个 `GET /api/v1/ping` 走通整条链路（认证 / 异常 / 日志 / request_id）。

实际验证清单：

```bash
cd /Users/petrel/Desktop/软件工程/backend
source .venv/bin/activate
pytest tests/ -v                                   # 全部通过
uvicorn app.main:app --reload --port 8000 &        # dev server
sleep 2
curl -s -i http://localhost:8000/health            # 200 + X-Request-ID
curl -s -i http://localhost:8000/api/v1/ping       # 200 + request_id in body
curl -s -i http://localhost:8000/no-such-path      # 404 + envelope
kill %1
```

**M2 收官**：`feature/m2-backend-infra` 分支上 7 个 commit，main.py 装载 RequestIDMiddleware + register_exception_handlers，dev server 验证 4 个 curl 全过。

---

## 后续（M3 预告）

M2 完成后，下列桩需由 M3 替换：
- `app/core/deps.py::get_db()` → 真实 SQLAlchemy Session
- `app/core/deps.py::get_current_user()` → 当前不查 DB；M3 起要按 token.sub 查 users 表确认账号仍存在
- `app/core/config.py::DATABASE_URL` → 由启动脚本拼出来（M3 写 alembic 时一并）

---

**计划结束**
