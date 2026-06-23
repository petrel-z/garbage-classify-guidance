"""FastAPI 入口。"""
import logging

from fastapi import FastAPI, Request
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
    def ping(request: Request) -> dict:
        """M2 ping 端点：把 RequestIDMiddleware 注入的 request_id 回吐给客户端。"""
        return {
            "message": "pong",
            "request_id": request.state.request_id,
        }

    logger.info("app ready", extra={"version": "0.2.0"})
    return app


app = create_app()
