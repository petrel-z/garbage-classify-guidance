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


# ===== 统一异常处理 =====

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
