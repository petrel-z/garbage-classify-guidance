"""DB 引擎、SessionLocal、get_db 依赖。

engine / SessionLocal 是 lazy 的 — 第一次 get_db() 才构建。
测试期通过 FastAPI dependency_overrides[get_db] 替换，无需触碰此模块。
"""
from __future__ import annotations

from typing import Iterator, Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


_engine: Optional[Engine] = None
_SessionLocal: Optional[sessionmaker] = None


def _mysql_url_from_parts(settings) -> str:
    """从 MYSQL_* 四个字段拼出 DATABASE_URL（部署期 docker-compose 已注入 DATABASE_URL 时不走这条）。"""
    return (
        f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
        f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DATABASE}"
        f"?charset=utf8mb4"
    )


def _build_engine() -> Engine:
    settings = get_settings()
    url = settings.DATABASE_URL or _mysql_url_from_parts(settings)
    return create_engine(
        url,
        pool_pre_ping=True,  # 防止 MySQL 8h 断连后 stale 连接
        pool_recycle=3600,
        future=True,
    )


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = _build_engine()
    return _engine


def get_session_factory() -> sessionmaker:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(), autoflush=False, autocommit=False, expire_on_commit=False
        )
    return _SessionLocal


def reset_engine() -> None:
    """测试用：清掉 singleton 引擎，便于切换 DATABASE_URL。"""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None


def get_db() -> Iterator[Session]:
    """FastAPI 依赖。每个请求一个 session，请求结束自动 close。"""
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()