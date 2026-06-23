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
