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
