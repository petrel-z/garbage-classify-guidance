"""get_db() 依赖 + 测试期可被 override。"""


def test_get_db_yields_session_and_closes():
    """get_db() 必须 yield 一个 Session，结束后关闭。

    用 in-memory SQLite 构造一个 SessionLocal，把它的 generator 行为
    喂给 get_db 内部逻辑以验证 yield + finally close 顺序。
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    import app.db.session as sess_mod

    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False)
    # monkeypatch get_session_factory 返回我们的 test factory
    sess_mod.get_session_factory = lambda: TestSessionLocal  # type: ignore[assignment]
    sess_mod.reset_engine()

    from app.db.session import get_db

    gen = get_db()
    s = next(gen)
    assert s.__class__.__name__ == "Session"
    try:
        next(gen)
    except StopIteration:
        pass  # 正常结束

    # session 已 close：内部 transaction 应被关闭（_is_clean / _close_state 检查）
    # SA 2.0 在 close() 后 _transaction 会被设回 None
    assert s._transaction is None

    # 清理 monkeypatch
    sess_mod.reset_engine()

    # 清理 monkeypatch
    sess_mod.reset_engine()


def test_get_db_overridable_via_dependency_overrides():
    """FastAPI 的 app.dependency_overrides[get_db] 必须能换 session（测试期必用）。"""
    from app.db.session import get_db
    from app.db.base import Base
    from app import models  # noqa: F401
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from fastapi import FastAPI, Depends
    from fastapi.testclient import TestClient
    from app.models import City

    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    TestSession = sessionmaker(bind=test_engine, autoflush=False)

    app = FastAPI()

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    @app.get("/count")
    def count(db=Depends(get_db)):
        return db.query(City).count()

    client = TestClient(app)
    assert client.get("/count").json() == 0
    with TestSession() as s:
        s.add(City(name="上海", code="sh"))
        s.commit()
    assert client.get("/count").json() == 1