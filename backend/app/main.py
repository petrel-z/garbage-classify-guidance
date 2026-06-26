"""FastAPI 入口。"""
import logging

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.db.session import get_db
from app.api.admin import router as admin_router
from app.api.recognition import router as recognition_router
from app.api.v1.frontend import router as frontend_router
from app.repositories import city_repo
from app.utils.logger import RequestIDMiddleware, configure_logging


def create_app() -> FastAPI:
    """工厂函数。"""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    logger = logging.getLogger(__name__)

    app = FastAPI(
        title="智能垃圾分类指导系统",
        version="0.3.0",
        description="拍照/文字查垃圾分类 — M3 数据库与数据访问",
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
    app.include_router(admin_router)
    app.include_router(recognition_router)
    app.include_router(frontend_router)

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

    @app.get("/api/v1/cities")
    def list_cities(
        request: Request,
        db: Session = Depends(get_db),
    ) -> dict:
        """M3 烟测端点：返回 enabled 城市列表（分页交给 M5）。"""
        return {
            "code": 2000,
            "message": "ok",
            "request_id": getattr(request.state, "request_id", ""),
            "data": [
                {"id": c.id, "name": c.name, "code": c.code}
                for c in city_repo.list_enabled(db)
            ],
        }

    logger.info("app ready", extra={"version": "0.3.0"})
    return app


app = create_app()
