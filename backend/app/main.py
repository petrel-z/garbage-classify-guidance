"""FastAPI 入口（M1 骨架）。"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def create_app() -> FastAPI:
    """工厂函数，方便测试与未来多实例。"""
    app = FastAPI(
        title="智能垃圾分类指导系统",
        version="0.1.0",
        description="拍照/文字查垃圾分类 — M1 脚手架",
    )

    # CORS：开发期全放开；M8 会收紧到白名单
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 健康检查（Docker Compose healthcheck 用到）
    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    # 占位 ping 端点（M2 起会接真实业务）
    @app.get("/api/v1/ping")
    def ping() -> dict:
        return {"message": "pong"}

    return app


app = create_app()