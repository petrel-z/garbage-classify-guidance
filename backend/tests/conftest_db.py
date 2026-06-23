"""内存 SQLite 测试引擎 fixture。

每个测试拿到一张干净的库表，用完后清掉。
不依赖 Docker / MySQL — 任何机器都能跑。
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
# 触发所有模型注册到 Base.metadata
from app import models  # noqa: F401


@pytest.fixture
def engine():
    """一张全新的内存 SQLite 表，跨线程/连接共享（StaticPool）。"""
    eng = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # SQLite 默认不开外键；测试要开，否则 FK 约束不生效
    @event.listens_for(eng, "connect")
    def _fk_on(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def db_session(engine) -> Session:
    """干净的 session，测试结束自动 rollback + close。"""
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    s = SessionLocal()
    try:
        yield s
    finally:
        s.rollback()
        s.close()