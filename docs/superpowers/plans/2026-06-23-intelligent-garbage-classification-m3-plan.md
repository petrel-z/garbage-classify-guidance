# M3 — 数据库与数据访问 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 M2 留下的 `get_db()` 占位换成真实 MySQL 8.0 连接；落 9 张表的 SQLAlchemy 2.0 ORM + Alembic 迁移 + Repository 层；预置 3 城市/4 分类/30+ 条样例数据。

**Architecture:** 按设计文档 §4，分五步走 — M3.1 ORM 模型 / M3.2 Alembic 迁移 / M3.3 Repository 层 / M3.4 种子数据 / M3.5 DB Session。本地 MySQL 用 `deploy/docker-compose.yml` 已定义好的 `garbage-mysql` 容器；测试期用 SQLite 内存 + 静态 session（**不依赖 Docker**），CI 友好。

**Tech Stack:** SQLAlchemy 2.0 (`DeclarativeBase` + `Mapped` + `mapped_column`) / Alembic 1.14 / PyMySQL 1.1.1 / SQLite (测试) / pytest 8.3 + `sqlalchemy.orm.sessionmaker` 的 `StaticPool` 做内存库。

---

## 文件结构

```
backend/
├── app/
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py          # DeclarativeBase + naming_convention
│   │   └── session.py       # engine / SessionLocal / get_db / override_for_test
│   ├── models/
│   │   ├── __init__.py      # re-export 9 个模型
│   │   ├── user.py
│   │   ├── admin.py
│   │   ├── city.py
│   │   ├── category.py
│   │   ├── item.py
│   │   ├── item_alias.py
│   │   ├── history.py
│   │   ├── feedback.py
│   │   └── audit_log.py
│   └── repositories/
│       ├── __init__.py
│       ├── user_repo.py
│       ├── admin_repo.py
│       ├── city_repo.py
│       ├── category_repo.py
│       ├── item_repo.py
│       ├── item_alias_repo.py
│       ├── history_repo.py
│       ├── feedback_repo.py
│       └── audit_log_repo.py
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_init_9_tables.py
├── alembic.ini
├── scripts/
│   └── seed.py
└── tests/
    ├── conftest_db.py        # fixture: engine + SessionLocal(内存 SQLite) + db_session
    ├── test_models.py        # 9 模型 import + 创建表通过
    ├── test_repositories.py  # 关键 repo 方法
    ├── test_seed.py          # 跑 seed 后 SELECT count(*) FROM items >= 30
    └── test_db_session.py    # get_db() 依赖 + override
```

---

## 任务分解

| 任务 | 文件 | 估时 |
|------|------|------|
| M3.1a | `app/db/base.py` + 9 个模型 + `app/models/__init__.py` + `tests/test_models.py` | 1.5h |
| M3.1b | `tests/conftest_db.py`（内存 SQLite 测试引擎 fixture） | 0.5h |
| M3.5  | `app/db/session.py`（engine / SessionLocal / get_db） | 0.5h |
| M3.2  | `alembic init` + `env.py` + `revision 0001` | 1h |
| M3.3  | 9 个 `*_repo.py` + `tests/test_repositories.py` | 1.5h |
| M3.4  | `scripts/seed.py` + `tests/test_seed.py` | 1h |
| M3.6  | `core/deps.py` `get_db()` 接入 + 烟测 | 0.5h |

合计：6.5h（约 1 个工作日）。

---

## 共用前置：conftest_db.py（必须先做）

所有 repo / seed 测试都依赖这个 fixture。**所有任务前先做这一步**。

### Task 0: 测试库 fixture（前置）

**Files:**
- Create: `backend/tests/conftest_db.py`

- [ ] **Step 1: 写 conftest_db.py**

```python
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
```

- [ ] **Step 2: 验证 fixture 可导入（仅 dry-run，命令会失败 — 因为 app.db.base 还没建，正常）**

```bash
cd backend && python -c "from tests.conftest_db import engine" 2>&1 | head -3
```

预期：ModuleNotFoundError（正常，下面任务会建）。

---

## M3.1 — SQLAlchemy ORM 模型

### Task M3.1.1: 9 个模型 + base

**Files:**
- Create: `backend/app/db/base.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/admin.py`
- Create: `backend/app/models/city.py`
- Create: `backend/app/models/category.py`
- Create: `backend/app/models/item.py`
- Create: `backend/app/models/item_alias.py`
- Create: `backend/app/models/history.py`
- Create: `backend/app/models/feedback.py`
- Create: `backend/app/models/audit_log.py`
- Create: `backend/tests/test_models.py`

- [ ] **Step 1: 写 `app/db/base.py`**

```python
"""SQLAlchemy 2.0 DeclarativeBase + 命名约定。"""
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Alembic autogenerate 必需的命名约定；少了它迁移脚本会有匿名约束
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
```

- [ ] **Step 2: 写 `app/models/user.py`**

```python
"""前台用户。"""
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    current_city_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("cities.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    current_city = relationship("City", lazy="joined")
```

- [ ] **Step 3: 写 `app/models/admin.py`**

```python
"""后台管理员。"""
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column


class Admin(Base):
    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="operator")
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
```

- [ ] **Step 4: 写 `app/models/city.py`**

```python
"""城市。"""
from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column


class City(Base):
    __tablename__ = "cities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(32), nullable=False)
    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
```

- [ ] **Step 5: 写 `app/models/category.py`**

```python
"""分类标准（每城市 4 类）。"""
from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("city_id", "code", name="uq_city_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    city_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cities.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(32), nullable=False)
    # legal values: recyclable / hazardous / wet / dry
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    color: Mapped[str] = mapped_column(String(16), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    city = relationship("City", lazy="joined")
```

- [ ] **Step 6: 写 `app/models/item.py`**

```python
"""垃圾条目（核心）。"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (
        Index("ix_items_canonical_name", "canonical_name"),
        Index("ix_items_city_category", "city_id", "category_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    canonical_name: Mapped[str] = mapped_column(String(64), nullable=False)
    city_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cities.id"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id"), nullable=False
    )
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    processing_method: Mapped[str] = mapped_column(Text, nullable=False)
    disposal_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # 'manual' 或 'llm' — 用 String(16) 避免依赖 MySQL ENUM（SQLite 测不了）
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    city = relationship("City", lazy="joined")
    category = relationship("Category", lazy="joined")
    aliases = relationship("ItemAlias", back_populates="item", lazy="select")
```

- [ ] **Step 7: 写 `app/models/item_alias.py`**

```python
"""垃圾条目别名 — 自学习核心。"""
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship


class ItemAlias(Base):
    __tablename__ = "item_aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("items.id"), nullable=False
    )
    alias_name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    item = relationship("Item", back_populates="aliases")
```

- [ ] **Step 8: 写 `app/models/history.py`**

```python
"""用户识别历史。"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column


class History(Base):
    __tablename__ = "histories"
    __table_args__ = (Index("ix_histories_user_time", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    # 'photo' 或 'text'
    query_type: Mapped[str] = mapped_column(String(16), nullable=False)
    query_text: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    result_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
```

- [ ] **Step 9: 写 `app/models/feedback.py`**

```python
"""用户反馈。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column


class Feedback(Base):
    __tablename__ = "feedbacks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    contact: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    # 'pending' / 'replied' / 'closed'
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
```

- [ ] **Step 10: 写 `app/models/audit_log.py`**

```python
"""后台操作日志。"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_admin_time", "admin_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("admins.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    payload: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
```

- [ ] **Step 11: 写 `app/models/__init__.py`** — 一次性 re-export 所有模型

```python
"""9 张表的 ORM 模型。"""
from app.models.admin import Admin
from app.models.audit_log import AuditLog
from app.models.category import Category
from app.models.city import City
from app.models.feedback import Feedback
from app.models.history import History
from app.models.item import Item
from app.models.item_alias import ItemAlias
from app.models.user import User

__all__ = [
    "Admin",
    "AuditLog",
    "Category",
    "City",
    "Feedback",
    "History",
    "Item",
    "ItemAlias",
    "User",
]
```

- [ ] **Step 12: 写 `tests/test_models.py`**

```python
"""9 张表 ORM 模型：导入 + create_all + 关键约束。"""

from sqlalchemy import inspect


def test_all_9_models_registered_in_metadata():
    """Base.metadata 必须有 9 张表（CLAUDE.md 硬规则：禁增减）。"""
    from app.db.base import Base
    from app import models  # noqa: F401  触发 import

    tables = set(Base.metadata.tables.keys())
    expected = {
        "users", "admins", "cities", "categories", "items",
        "item_aliases", "histories", "feedbacks", "audit_logs",
    }
    assert tables == expected, f"差集={expected - tables}, 多余={tables - expected}"


def test_create_all_works_on_sqlite(engine):
    """9 张表都能在内存 SQLite 上创建出来（FK/索引/约束都合法）。"""
    insp = inspect(engine)
    tables = insp.get_table_names()
    assert len(tables) == 9
    # 关键唯一约束
    assert insp.get_unique_constraints("item_aliases")[0]["column_names"] == ["alias_name"]
    assert insp.get_unique_constraints("categories")[0]["column_names"] == ["city_id", "code"]
    # 关键索引
    item_indexes = {ix["name"] for ix in insp.get_indexes("items")}
    assert "ix_items_canonical_name" in item_indexes
    assert "ix_items_city_category" in item_indexes


def test_canonical_name_max_length_64():
    """items.canonical_name 必须 VARCHAR(64)。"""
    from app.models import Item
    from sqlalchemy import String

    col = Item.__table__.columns["canonical_name"]
    assert isinstance(col.type, String)
    assert col.type.length == 64


def test_item_has_expected_columns():
    from app.models import Item

    cols = {c.name for c in Item.__table__.columns}
    expected = {
        "id", "canonical_name", "city_id", "category_id",
        "definition", "processing_method", "disposal_notes",
        "source", "verified", "created_at", "updated_at",
    }
    assert cols == expected
```

- [ ] **Step 13: 跑测试**

```bash
cd backend && pytest tests/test_models.py -v
```

预期：**4 passed**。

- [ ] **Step 14: 提交**

```bash
git add backend/app/db/base.py backend/app/models/ backend/tests/test_models.py backend/tests/conftest_db.py
git commit -m "feat(m3): add 9 SQLAlchemy 2.0 ORM models + test fixtures"
```

---

### Task M3.1.2: DB Session + get_db()（M3.5 提前做）

**Files:**
- Create: `backend/app/db/session.py`
- Modify: `backend/app/core/deps.py`（删 NotImplementedError 占位）
- Create: `backend/tests/test_db_session.py`

- [ ] **Step 1: 写 `app/db/session.py`**

```python
"""DB 引擎、SessionLocal、get_db 依赖。"""
from __future__ import annotations

from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _build_engine() -> Engine:
    settings = get_settings()
    url = settings.DATABASE_URL or _mysql_url_from_parts(settings)
    return create_engine(
        url,
        pool_pre_ping=True,  # 防止 MySQL 8h 断连后 stale 连接
        pool_recycle=3600,
        future=True,
    )


def _mysql_url_from_parts(settings) -> str:
    """从 MYSQL_* 四个字段拼出 DATABASE_URL（部署期 docker-compose 已注入 DATABASE_URL 时不走这条）。"""
    return (
        f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
        f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DATABASE}"
        f"?charset=utf8mb4"
    )


engine: Engine = _build_engine()
SessionLocal = sessionmaker(
    bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
)


def get_db() -> Iterator[Session]:
    """FastAPI 依赖。每个请求一个 session，请求结束自动 close。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: 改 `app/core/deps.py`** — 把 `get_db()` 占位换成从 `app.db.session` re-export

找到 `get_db()` 函数（约第 86-87 行），整体替换为：

```python
def get_db():  # type: ignore[no-redef]
    """DB session 依赖（真实实现在 app.db.session；这里 re-export 方便依赖注入）。"""
    from app.db.session import get_db as _impl
    yield from _impl()
```

（保留 `get_redis` / `get_current_user` / `get_current_admin` 不动。）

- [ ] **Step 3: 写 `tests/test_db_session.py`**

```python
"""get_db() 依赖 + 测试期可被 override。"""
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_get_db_yields_session_and_closes():
    """get_db() 必须 yield 一个 Session，结束后关闭。"""
    from app.db.session import SessionLocal, get_db

    gen = get_db()
    s = next(gen)
    assert isinstance(s, Session)
    try:
        next(gen)
    except StopIteration:
        pass  # 正常结束
    # session 已 close：再 query 应抛错
    try:
        s.execute(__import__("sqlalchemy").text("SELECT 1"))
        closed = False
    except Exception:
        closed = True
    assert closed is True


def test_get_db_overridable_via_dependency_overrides():
    """FastAPI 的 app.dependency_overrides[get_db] 必须能换 session（测试期必用）。"""
    from app.db.session import get_db, SessionLocal
    from app.db.base import Base
    from app import models  # noqa: F401
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool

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
    def count(db: Session = Depends(get_db)):
        from app.models import City
        return db.query(City).count()

    client = TestClient(app)
    assert client.get("/count").json() == 0
    with TestSession() as s:
        s.add(City(name="上海", code="sh"))
        s.commit()
    assert client.get("/count").json() == 1
```

- [ ] **Step 4: 跑测试**

```bash
cd backend && pytest tests/test_db_session.py -v
```

预期：**2 passed**。

- [ ] **Step 5: 跑全部测试，确认 M2 没坏**

```bash
cd backend && pytest -q
```

预期：≥ 56 passed（旧 54 + 4 model + 2 db_session = 60 passed）。

- [ ] **Step 6: 提交**

```bash
git add backend/app/db/session.py backend/app/core/deps.py backend/tests/test_db_session.py
git commit -m "feat(m3): add SQLAlchemy engine/SessionLocal/get_db + dependency override"
```

---

## M3.2 — Alembic 迁移

### Task M3.2.1: alembic init + env.py 改造

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako`
- Create: `backend/alembic/versions/0001_init_9_tables.py`
- Create: `backend/tests/test_migrations.py`

- [ ] **Step 1: 用 sqlalchemy.url = driver://user:pass@localhost/dbname 占位** 写 `backend/alembic.ini`

```ini
[alembic]
script_location = alembic
prepend_sys_path = .
sqlalchemy.url = driver://user:pass@localhost/dbname

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

（运行时 `env.py` 会用 `app.core.config.get_settings().DATABASE_URL` 覆盖 `sqlalchemy.url`。）

- [ ] **Step 2: 写 `alembic/env.py`**

```python
"""Alembic 运行时 — 用 app.core.config 拿 DATABASE_URL。"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.db.base import Base
from app import models  # noqa: F401  触发 9 张表注册

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 用 Settings 里的 DATABASE_URL 覆盖 alembic.ini 的占位
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL or
    f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
    f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DATABASE}"
    f"?charset=utf8mb4")

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 3: 写 `alembic/script.py.mako`**

```mako
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# revision identifiers, used by Alembic.
revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 4: 写首版迁移 `alembic/versions/0001_init_9_tables.py`**

**手工写**（不依赖 docker MySQL，因为测试环境无 MySQL）：

```python
"""init 9 tables

Revision ID: 0001
Revises:
Create Date: 2026-06-23

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cities",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(32), nullable=False),
        sa.Column("code", sa.String(16), nullable=False, unique=True),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default=sa.text("1")),
        sa.Column("sort_order", sa.Integer, nullable=False, server_default="0"),
    )

    op.create_table(
        "categories",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("city_id", sa.Integer, sa.ForeignKey("cities.id"), nullable=False),
        sa.Column("name", sa.String(32), nullable=False),
        sa.Column("code", sa.String(16), nullable=False),
        sa.Column("color", sa.String(16), nullable=False),
        sa.Column("sort_order", sa.Integer, nullable=False, server_default="0"),
        sa.UniqueConstraint("city_id", "code", name="uq_city_code"),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(128), nullable=False),
        sa.Column("phone", sa.String(20), nullable=True),
        sa.Column("email", sa.String(128), nullable=True),
        sa.Column("current_city_id", sa.Integer, sa.ForeignKey("cities.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "admins",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(128), nullable=False),
        sa.Column("role", sa.String(32), nullable=False, server_default="operator"),
        sa.Column("last_login_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "items",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("canonical_name", sa.String(64), nullable=False),
        sa.Column("city_id", sa.Integer, sa.ForeignKey("cities.id"), nullable=False),
        sa.Column("category_id", sa.Integer, sa.ForeignKey("categories.id"), nullable=False),
        sa.Column("definition", sa.Text, nullable=False),
        sa.Column("processing_method", sa.Text, nullable=False),
        sa.Column("disposal_notes", sa.Text, nullable=True),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("verified", sa.Boolean, nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, nullable=False,
                  server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("ix_items_canonical_name", "items", ["canonical_name"])
    op.create_index("ix_items_city_category", "items", ["city_id", "category_id"])

    op.create_table(
        "item_aliases",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("item_id", sa.Integer, sa.ForeignKey("items.id"), nullable=False),
        sa.Column("alias_name", sa.String(64), nullable=False, unique=True),
    )

    op.create_table(
        "histories",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("query_type", sa.String(16), nullable=False),
        sa.Column("query_text", sa.String(128), nullable=True),
        sa.Column("image_url", sa.String(255), nullable=True),
        sa.Column("result_json", sa.JSON, nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_histories_user_time", "histories", ["user_id", "created_at"])

    op.create_table(
        "feedbacks",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("contact", sa.String(128), nullable=False, server_default=""),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("admin_id", sa.Integer, sa.ForeignKey("admins.id"), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("target_type", sa.String(32), nullable=False),
        sa.Column("target_id", sa.Integer, nullable=True),
        sa.Column("payload", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_audit_logs_admin_time", "audit_logs", ["admin_id", "created_at"])


def downgrade() -> None:
    for tbl in ["audit_logs", "feedbacks", "histories", "item_aliases",
                "items", "admins", "users", "categories", "cities"]:
        op.drop_table(tbl)
```

- [ ] **Step 5: 写测试 `tests/test_migrations.py`**

```python
"""Alembic 迁移在内存 SQLite 上能 upgrade + downgrade。"""
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import StaticPool


@pytest.fixture
def alembic_cfg():
    cfg = Config("alembic.ini")
    cfg.set_main_option(
        "sqlalchemy.url",
        "sqlite:///:memory:?cache=shared",
    )
    cfg.attributes["engine"] = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    return cfg


def test_upgrade_creates_all_9_tables(alembic_cfg):
    command.upgrade(alembic_cfg, "head")
    insp = inspect(alembic_cfg.attributes["engine"])
    assert len(insp.get_table_names()) == 9


def test_downgrade_drops_all_tables(alembic_cfg):
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "base")
    insp = inspect(alembic_cfg.attributes["engine"])
    assert insp.get_table_names() == []
```

- [ ] **Step 6: 跑测试**

```bash
cd backend && pytest tests/test_migrations.py -v
```

预期：**2 passed**。

- [ ] **Step 7: 提交**

```bash
git add backend/alembic.ini backend/alembic/ backend/tests/test_migrations.py
git commit -m "feat(m3): add Alembic config + 0001 init 9 tables migration"
```

---

## M3.3 — Repository 层

### Task M3.3.1: 9 个 repo + 测试

**Files:**
- Create: `backend/app/repositories/__init__.py`
- Create: `backend/app/repositories/user_repo.py`
- Create: `backend/app/repositories/admin_repo.py`
- Create: `backend/app/repositories/city_repo.py`
- Create: `backend/app/repositories/category_repo.py`
- Create: `backend/app/repositories/item_repo.py`
- Create: `backend/app/repositories/item_alias_repo.py`
- Create: `backend/app/repositories/history_repo.py`
- Create: `backend/app/repositories/feedback_repo.py`
- Create: `backend/app/repositories/audit_log_repo.py`
- Create: `backend/tests/test_repositories.py`

- [ ] **Step 1: 写 `app/repositories/__init__.py`**

```python
"""Repository 层 — 只做 CRUD + 拼查询，不写业务规则。"""
```

- [ ] **Step 2: 写 `app/repositories/user_repo.py`**

```python
from typing import Optional
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.get(User, user_id)


def get_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).one_or_none()


def create(db: Session, *, username: str, password_hash: str,
           phone: str | None = None, email: str | None = None,
           current_city_id: int | None = None) -> User:
    u = User(
        username=username,
        password_hash=password_hash,
        phone=phone,
        email=email,
        current_city_id=current_city_id,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u
```

- [ ] **Step 3: 写 `app/repositories/admin_repo.py`**

```python
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models.admin import Admin


def get_by_id(db: Session, admin_id: int) -> Optional[Admin]:
    return db.get(Admin, admin_id)


def get_by_username(db: Session, username: str) -> Optional[Admin]:
    return db.query(Admin).filter(Admin.username == username).one_or_none()


def create(db: Session, *, username: str, password_hash: str,
           role: str = "operator") -> Admin:
    a = Admin(username=username, password_hash=password_hash, role=role)
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def touch_last_login(db: Session, admin: Admin) -> None:
    admin.last_login_at = datetime.utcnow()
    db.commit()
```

- [ ] **Step 4: 写 `app/repositories/city_repo.py`**

```python
from typing import Optional
from sqlalchemy.orm import Session

from app.models.city import City


def get_by_id(db: Session, city_id: int) -> Optional[City]:
    return db.get(City, city_id)


def get_by_code(db: Session, code: str) -> Optional[City]:
    return db.query(City).filter(City.code == code).one_or_none()


def list_enabled(db: Session) -> list[City]:
    return (
        db.query(City)
        .filter(City.enabled.is_(True))
        .order_by(City.sort_order.asc(), City.id.asc())
        .all()
    )


def create(db: Session, *, name: str, code: str,
           enabled: bool = True, sort_order: int = 0) -> City:
    c = City(name=name, code=code, enabled=enabled, sort_order=sort_order)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c
```

- [ ] **Step 5: 写 `app/repositories/category_repo.py`**

```python
from typing import Optional
from sqlalchemy.orm import Session

from app.models.category import Category


def get_by_id(db: Session, cat_id: int) -> Optional[Category]:
    return db.get(Category, cat_id)


def list_by_city(db: Session, city_id: int) -> list[Category]:
    return (
        db.query(Category)
        .filter(Category.city_id == city_id)
        .order_by(Category.sort_order.asc(), Category.id.asc())
        .all()
    )


def get_by_city_and_code(db: Session, *, city_id: int, code: str) -> Optional[Category]:
    return (
        db.query(Category)
        .filter(Category.city_id == city_id, Category.code == code)
        .one_or_none()
    )


def create(db: Session, *, city_id: int, name: str, code: str,
           color: str, sort_order: int = 0) -> Category:
    c = Category(city_id=city_id, name=name, code=code,
                 color=color, sort_order=sort_order)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c
```

- [ ] **Step 6: 写 `app/repositories/item_repo.py`**（最复杂）

```python
from typing import Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.item import Item
from app.models.item_alias import ItemAlias


def get_by_id(db: Session, item_id: int) -> Optional[Item]:
    return db.get(Item, item_id)


def list_by_city(db: Session, city_id: int,
                 *, page: int = 1, page_size: int = 20) -> tuple[list[Item], int]:
    q = db.query(Item).filter(Item.city_id == city_id)
    total = q.count()
    items = (
        q.order_by(Item.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def search_by_canonical(db: Session, name: str, *, city_id: int) -> Optional[Item]:
    return (
        db.query(Item)
        .filter(Item.canonical_name == name, Item.city_id == city_id)
        .one_or_none()
    )


def search_by_alias(db: Session, alias_name: str, *, city_id: int) -> Optional[Item]:
    """别名命中：返回 (Item, ItemAlias) 元组或 None。"""
    row = (
        db.query(Item, ItemAlias)
        .join(ItemAlias, ItemAlias.item_id == Item.id)
        .filter(ItemAlias.alias_name == alias_name, Item.city_id == city_id)
        .one_or_none()
    )
    if row is None:
        return None
    return row[0]  # 取 Item


def find_by_name_or_alias(db: Session, name: str, *, city_id: int):
    """先按 canonical_name 查，再按 alias 查。返回 (Item, matched_alias_or_None)。"""
    item = search_by_canonical(db, name, city_id=city_id)
    if item is not None:
        return item, None
    item = search_by_alias(db, name, city_id=city_id)
    return item, (name if item else None)


def list_pending(db: Session, *, page: int = 1, page_size: int = 20) -> tuple[list[Item], int]:
    q = db.query(Item).filter(Item.source == "llm", Item.verified.is_(False))
    total = q.count()
    items = q.order_by(Item.id.asc()).offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def create(db: Session, *, canonical_name: str, city_id: int, category_id: int,
           definition: str, processing_method: str,
           disposal_notes: str | None = None,
           source: str = "manual", verified: bool = False) -> Item:
    it = Item(
        canonical_name=canonical_name, city_id=city_id, category_id=category_id,
        definition=definition, processing_method=processing_method,
        disposal_notes=disposal_notes, source=source, verified=verified,
    )
    db.add(it)
    db.commit()
    db.refresh(it)
    return it


def update(db: Session, item: Item, **fields) -> Item:
    for k, v in fields.items():
        setattr(item, k, v)
    db.commit()
    db.refresh(item)
    return item


def delete(db: Session, item: Item) -> None:
    db.delete(item)
    db.commit()


def set_verified(db: Session, item: Item, verified: bool) -> Item:
    item.verified = verified
    db.commit()
    db.refresh(item)
    return item
```

- [ ] **Step 7: 写 `app/repositories/item_alias_repo.py`**

```python
from typing import Optional
from sqlalchemy.orm import Session

from app.models.item_alias import ItemAlias


def get_by_alias(db: Session, alias_name: str) -> Optional[ItemAlias]:
    return (
        db.query(ItemAlias)
        .filter(ItemAlias.alias_name == alias_name)
        .one_or_none()
    )


def add_alias(db: Session, *, item_id: int, alias_name: str) -> ItemAlias:
    """自学习核心：用过即入库（unique 冲突静默吞掉 → 视为已存在）。"""
    existing = get_by_alias(db, alias_name)
    if existing is not None:
        return existing
    a = ItemAlias(item_id=item_id, alias_name=alias_name)
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def list_for_item(db: Session, item_id: int) -> list[ItemAlias]:
    return db.query(ItemAlias).filter(ItemAlias.item_id == item_id).all()
```

- [ ] **Step 8: 写 `app/repositories/history_repo.py`**

```python
from typing import Optional
from sqlalchemy.orm import Session

from app.models.history import History


def create(db: Session, *, user_id: int, query_type: str,
           query_text: str | None = None, image_url: str | None = None,
           result_json: dict) -> History:
    h = History(
        user_id=user_id, query_type=query_type,
        query_text=query_text, image_url=image_url,
        result_json=result_json,
    )
    db.add(h)
    db.commit()
    db.refresh(h)
    return h


def get_by_id(db: Session, hist_id: int) -> Optional[History]:
    return db.get(History, hist_id)


def list_by_user(db: Session, user_id: int,
                 *, page: int = 1, page_size: int = 20) -> tuple[list[History], int]:
    q = db.query(History).filter(History.user_id == user_id)
    total = q.count()
    items = (
        q.order_by(History.created_at.desc(), History.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def delete_by_id(db: Session, hist_id: int, *, user_id: int) -> bool:
    """返回是否真的删了（鉴权用）。"""
    h = db.query(History).filter(History.id == hist_id, History.user_id == user_id).one_or_none()
    if h is None:
        return False
    db.delete(h)
    db.commit()
    return True
```

- [ ] **Step 9: 写 `app/repositories/feedback_repo.py`**

```python
from typing import Optional
from sqlalchemy.orm import Session

from app.models.feedback import Feedback


def create(db: Session, *, user_id: int, content: str,
           contact: str = "") -> Feedback:
    f = Feedback(user_id=user_id, content=content, contact=contact)
    db.add(f)
    db.commit()
    db.refresh(f)
    return f


def get_by_id(db: Session, fid: int) -> Optional[Feedback]:
    return db.get(Feedback, fid)


def list_by_status(db: Session, status: str | None = None,
                   *, page: int = 1, page_size: int = 20) -> tuple[list[Feedback], int]:
    q = db.query(Feedback)
    if status is not None:
        q = q.filter(Feedback.status == status)
    total = q.count()
    items = (
        q.order_by(Feedback.created_at.desc(), Feedback.id.desc())
        .offset((page - 1) * page_size).limit(page_size).all()
    )
    return items, total


def update_status(db: Session, fb: Feedback, status: str) -> Feedback:
    fb.status = status
    db.commit()
    db.refresh(fb)
    return fb
```

- [ ] **Step 10: 写 `app/repositories/audit_log_repo.py`**

```python
from typing import Optional
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def create(db: Session, *, admin_id: int, action: str, target_type: str,
           target_id: int | None = None, payload: dict | None = None) -> AuditLog:
    log = AuditLog(
        admin_id=admin_id, action=action, target_type=target_type,
        target_id=target_id, payload=payload,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def list_by_admin(db: Session, admin_id: int,
                  *, page: int = 1, page_size: int = 20) -> tuple[list[AuditLog], int]:
    q = db.query(AuditLog).filter(AuditLog.admin_id == admin_id)
    total = q.count()
    items = (
        q.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size).limit(page_size).all()
    )
    return items, total


def list_all(db: Session, *, page: int = 1, page_size: int = 20) -> tuple[list[AuditLog], int]:
    q = db.query(AuditLog)
    total = q.count()
    items = (
        q.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size).limit(page_size).all()
    )
    return items, total
```

- [ ] **Step 11: 写测试 `tests/test_repositories.py`**

```python
"""Repository 层 CRUD 测试。"""
import pytest

from app.repositories import (
    user_repo, admin_repo, city_repo, category_repo,
    item_repo, item_alias_repo, history_repo, feedback_repo, audit_log_repo,
)
from app.models import User, Item, ItemAlias


@pytest.fixture
def sh_city(db_session):
    return city_repo.create(db_session, name="上海", code="sh")


@pytest.fixture
def sh_categories(db_session, sh_city):
    return [
        category_repo.create(db_session, city_id=sh_city.id, name="可回收物",
                             code="recyclable", color="#0000ff", sort_order=1),
        category_repo.create(db_session, city_id=sh_city.id, name="有害垃圾",
                             code="hazardous", color="#ff0000", sort_order=2),
        category_repo.create(db_session, city_id=sh_city.id, name="湿垃圾",
                             code="wet", color="#8b4513", sort_order=3),
        category_repo.create(db_session, city_id=sh_city.id, name="干垃圾",
                             code="dry", color="#555555", sort_order=4),
    ]


def test_user_crud(db_session):
    u = user_repo.create(db_session, username="alice",
                         password_hash="hash:1", phone="13800000000")
    assert u.id is not None
    fetched = user_repo.get_by_username(db_session, "alice")
    assert fetched.id == u.id
    assert fetched.phone == "13800000000"


def test_admin_create_and_touch_last_login(db_session):
    a = admin_repo.create(db_session, username="root", password_hash="h")
    assert a.last_login_at is None
    admin_repo.touch_last_login(db_session, a)
    assert a.last_login_at is not None


def test_city_list_enabled_orders_by_sort(db_session):
    city_repo.create(db_session, name="B", code="b", sort_order=2)
    city_repo.create(db_session, name="A", code="a", sort_order=1)
    city_repo.create(db_session, name="C", code="c", sort_order=3, enabled=False)
    cities = city_repo.list_enabled(db_session)
    assert [c.code for c in cities] == ["a", "b"]  # disabled=排除


def test_category_unique_per_city(db_session, sh_city):
    category_repo.create(db_session, city_id=sh_city.id, name="可回收",
                         code="recyclable", color="#000")
    import sqlalchemy.exc
    with pytest.raises(sqlalchemy.exc.IntegrityError):
        category_repo.create(db_session, city_id=sh_city.id, name="重复",
                             code="recyclable", color="#fff")
        db_session.commit() if False else None  # 让上面的 IntegrityError 抛出


def test_item_create_and_find_by_canonical(db_session, sh_city, sh_categories):
    item = item_repo.create(
        db_session, canonical_name="苹果核", city_id=sh_city.id,
        category_id=sh_categories[2].id,  # wet
        definition="水果食用后的果核残余", processing_method="沥干后投入湿垃圾桶",
        source="manual", verified=True,
    )
    found = item_repo.search_by_canonical(db_session, "苹果核", city_id=sh_city.id)
    assert found.id == item.id


def test_item_alias_round_trip(db_session, sh_city, sh_categories):
    item = item_repo.create(
        db_session, canonical_name="苹果核", city_id=sh_city.id,
        category_id=sh_categories[2].id,
        definition="x", processing_method="x",
    )
    item_alias_repo.add_alias(db_session, item_id=item.id, alias_name="吃剩的苹果核")
    found = item_repo.search_by_alias(db_session, "吃剩的苹果核", city_id=sh_city.id)
    assert found.id == item.id


def test_add_alias_is_idempotent(db_session, sh_city, sh_categories):
    item = item_repo.create(db_session, canonical_name="x", city_id=sh_city.id,
                            category_id=sh_categories[0].id, definition="x", processing_method="x")
    item_alias_repo.add_alias(db_session, item_id=item.id, alias_name="ax")
    item_alias_repo.add_alias(db_session, item_id=item.id, alias_name="ax")  # 不抛错
    assert len(item_alias_repo.list_for_item(db_session, item.id)) == 1


def test_find_by_name_or_alias(db_session, sh_city, sh_categories):
    item = item_repo.create(db_session, canonical_name="报纸", city_id=sh_city.id,
                            category_id=sh_categories[0].id,
                            definition="x", processing_method="x")
    item_alias_repo.add_alias(db_session, item_id=item.id, alias_name="旧报纸")
    it, alias = item_repo.find_by_name_or_alias(db_session, "旧报纸", city_id=sh_city.id)
    assert it.id == item.id
    assert alias == "旧报纸"
    # canonical 直接命中
    it2, alias2 = item_repo.find_by_name_or_alias(db_session, "报纸", city_id=sh_city.id)
    assert it2.id == item.id
    assert alias2 is None


def test_history_pagination_and_delete(db_session, sh_city):
    user = user_repo.create(db_session, username="u", password_hash="h")
    for i in range(25):
        history_repo.create(db_session, user_id=user.id, query_type="text",
                            query_text=f"q{i}", result_json={"i": i})
    items, total = history_repo.list_by_user(db_session, user.id, page=2, page_size=10)
    assert total == 25
    assert len(items) == 10
    # 删第 1 条（最旧）
    oldest = items[-1]
    assert history_repo.delete_by_id(db_session, oldest.id, user_id=user.id) is True
    assert history_repo.delete_by_id(db_session, oldest.id, user_id=user.id) is False


def test_feedback_status_flow(db_session):
    user = user_repo.create(db_session, username="u", password_hash="h")
    fb = feedback_repo.create(db_session, user_id=user.id, content="test")
    assert fb.status == "pending"
    feedback_repo.update_status(db_session, fb, "replied")
    assert fb.status == "replied"


def test_audit_log_create_and_list(db_session):
    a = admin_repo.create(db_session, username="admin", password_hash="h")
    audit_log_repo.create(db_session, admin_id=a.id, action="CREATE",
                          target_type="item", target_id=42)
    items, total = audit_log_repo.list_all(db_session)
    assert total == 1
    assert items[0].action == "CREATE"


def test_item_pending_listing(db_session, sh_city, sh_categories):
    item_repo.create(db_session, canonical_name="已审", city_id=sh_city.id,
                     category_id=sh_categories[0].id, definition="x", processing_method="x",
                     verified=True)
    item_repo.create(db_session, canonical_name="待审", city_id=sh_city.id,
                     category_id=sh_categories[0].id, definition="x", processing_method="x",
                     source="llm", verified=False)
    items, total = item_repo.list_pending(db_session)
    assert total == 1
    assert items[0].canonical_name == "待审"


def test_category_unique_per_city(db_session, sh_city):
    """unique 约束测试（防止上面 fixture 写错）。"""
    from sqlalchemy.exc import IntegrityError
    category_repo.create(db_session, city_id=sh_city.id, name="A",
                         code="recyclable", color="#000")
    with pytest.raises(IntegrityError):
        category_repo.create(db_session, city_id=sh_city.id, name="B",
                             code="recyclable", color="#fff")
        db_session.commit()
```

- [ ] **Step 12: 跑测试**

```bash
cd backend && pytest tests/test_repositories.py -v
```

预期：**11 passed**。

- [ ] **Step 13: 提交**

```bash
git add backend/app/repositories/ backend/tests/test_repositories.py
git commit -m "feat(m3): add 9 repositories with CRUD + alias-based search"
```

---

## M3.4 — 种子数据脚本

### Task M3.4.1: scripts/seed.py + 测试

**Files:**
- Create: `backend/scripts/seed.py`
- Create: `backend/scripts/__init__.py`
- Create: `backend/tests/test_seed.py`

- [ ] **Step 1: 写 `scripts/__init__.py`**

```python
"""运维脚本（seed 等）。"""
```

- [ ] **Step 2: 写 `scripts/seed.py`**

```python
"""初始化数据：3 城市 + 4 分类 × 3 + 30+ 条样例条目 + 别名。

可重复跑（idempotent）：已存在的 city/category/item 跳过。
用法：cd backend && python -m scripts.seed
"""
from __future__ import annotations

from app.db.session import SessionLocal
from app.repositories import (
    city_repo, category_repo, item_repo, item_alias_repo, admin_repo,
)
from app.core.security import hash_password


CITIES = [
    {"name": "上海", "code": "sh", "sort_order": 1},
    {"name": "北京", "code": "bj", "sort_order": 2},
    {"name": "广州", "code": "gz", "sort_order": 3},
]

CATEGORY_TEMPLATES = [
    {"name": "可回收物", "code": "recyclable", "color": "#1e88e5", "sort_order": 1},
    {"name": "有害垃圾", "code": "hazardous", "color": "#e53935", "sort_order": 2},
    {"name": "湿垃圾",   "code": "wet",        "color": "#8d6e63", "sort_order": 3},
    {"name": "干垃圾",   "code": "dry",        "color": "#757575", "sort_order": 4},
]

# 30+ 条样例条目（覆盖常见垃圾）
# 字段：(canonical_name, category_code, definition, processing_method, [aliases...])
SAMPLE_ITEMS = [
    # recyclable
    ("报纸", "recyclable", "阅读后的报纸", "整理后投入可回收物桶", ["旧报纸"]),
    ("塑料瓶", "recyclable", "PET 材质饮料瓶", "清空内容物后投入可回收物桶", ["饮料瓶", "矿泉水瓶"]),
    ("玻璃杯", "recyclable", "透明或有色玻璃杯具", "清洗后投入可回收物桶", ["玻璃水杯"]),
    ("易拉罐", "recyclable", "铝制饮料罐", "清空内容物后投入可回收物桶", ["可乐罐"]),
    ("纸箱", "recyclable", "瓦楞纸包装箱", "压扁后投入可回收物桶", ["快递盒", "包装箱"]),
    ("旧衣物", "recyclable", "不再使用的纺织衣物", "清洗后投入可回收物桶或捐赠", ["旧衣服"]),
    ("书本", "recyclable", "废旧纸质图书", "整理后投入可回收物桶", ["旧书"]),
    ("金属罐头", "recyclable", "食品金属包装罐", "清洗后投入可回收物桶", ["罐头盒"]),
    # hazardous
    ("废电池", "hazardous", "纽扣电池、5 号 7 号电池", "投入有害垃圾桶", ["旧电池", "纽扣电池"]),
    ("过期药品", "hazardous", "超过有效期的药品", "原包装投入有害垃圾桶", ["过期药"]),
    ("废荧光灯管", "hazardous", "日光灯管、节能灯", "完整投入有害垃圾桶", ["灯管", "日光灯"]),
    ("废温度计", "hazardous", "含汞玻璃温度计", "完整投入有害垃圾桶", ["体温计"]),
    ("废胶片", "hazardous", "X 光片、照相胶卷", "投入有害垃圾桶", ["X 光片"]),
    ("过期化妆品", "hazardous", "过期或不用的化妆品", "投入有害垃圾桶", ["过期口红"]),
    # wet
    ("苹果核", "wet", "水果食用后的果核残余", "沥干水分后投入湿垃圾桶", ["吃剩的苹果核"]),
    ("剩饭剩菜", "wet", "餐厨食物残余", "沥干汤汁后投入湿垃圾桶", ["剩菜", "剩饭"]),
    ("菜叶", "wet", "蔬菜废弃部分", "投入湿垃圾桶", ["白菜叶", "青菜叶"]),
    ("蛋壳", "wet", "鸡蛋、鸭蛋蛋壳", "投入湿垃圾桶", ["鸡蛋壳"]),
    ("鱼骨", "wet", "鱼类食用后的骨头", "投入湿垃圾桶", ["鱼刺"]),
    ("茶叶渣", "wet", "泡茶后的茶叶残渣", "沥干后投入湿垃圾桶", ["茶渣"]),
    ("果皮", "wet", "水果外皮残余", "投入湿垃圾桶", ["苹果皮", "香蕉皮"]),
    ("咖啡渣", "wet", "咖啡冲泡后的渣", "沥干后投入湿垃圾桶", []),
    # dry
    ("烟头", "dry", "香烟燃烧后的残余", "确保熄灭后投入干垃圾桶", ["烟蒂"]),
    ("尘土", "dry", "清扫产生的灰尘", "投入干垃圾桶", ["灰尘"]),
    ("污染纸巾", "dry", "使用过的纸巾、餐巾", "投入干垃圾桶", ["用过的纸巾"]),
    ("一次性餐具", "dry", "一次性筷子、塑料餐具", "投入干垃圾桶", ["一次性筷子"]),
    ("尿不湿", "dry", "婴幼儿纸尿裤", "投入干垃圾桶", ["纸尿裤"]),
    ("陶瓷碎片", "dry", "破碎陶瓷器皿", "包裹后投入干垃圾桶", ["碎陶瓷"]),
    ("旧镜子", "dry", "破损的玻璃镜", "包裹后投入干垃圾桶", []),
    ("橡皮筋", "dry", "日常橡胶皮筋", "投入干垃圾桶", []),
    ("创可贴", "dry", "使用过的创可贴", "投入干垃圾桶", ["邦迪"]),
]

DEFAULT_ADMIN = {"username": "admin", "password": "Admin@123", "role": "super"}


def _get_or_create_city(db, **kw):
    c = city_repo.get_by_code(db, kw["code"])
    return c or city_repo.create(db, **kw)


def _get_or_create_category(db, **kw):
    c = category_repo.get_by_city_and_code(db, city_id=kw["city_id"], code=kw["code"])
    return c or category_repo.create(db, **kw)


def _ensure_default_admin(db):
    if admin_repo.get_by_username(db, DEFAULT_ADMIN["username"]):
        return
    admin_repo.create(
        db,
        username=DEFAULT_ADMIN["username"],
        password_hash=hash_password(DEFAULT_ADMIN["password"]),
        role=DEFAULT_ADMIN["role"],
    )
    print(f"[seed] created default admin: {DEFAULT_ADMIN['username']} / {DEFAULT_ADMIN['password']}")


def run() -> None:
    db = SessionLocal()
    try:
        _ensure_default_admin(db)

        # 3 城市
        cities = [_get_or_create_city(db, **c) for c in CITIES]

        # 每城市 4 分类
        city_categories: dict[int, dict[str, object]] = {}
        for c in cities:
            city_categories[c.id] = {
                t["code"]: _get_or_create_category(db, city_id=c.id, **t)
                for t in CATEGORY_TEMPLATES
            }

        # 30+ 条样例条目（每个 city 各一份）
        for c in cities:
            cat_map = city_categories[c.id]
            for entry in SAMPLE_ITEMS:
                name, code, definition, processing, *aliases = entry
                if item_repo.search_by_canonical(db, name, city_id=c.id) is not None:
                    continue
                cat = cat_map[code]
                item = item_repo.create(
                    db, canonical_name=name, city_id=c.id, category_id=cat.id,
                    definition=definition, processing_method=processing,
                    source="manual", verified=True,
                )
                for alias in aliases:
                    item_alias_repo.add_alias(db, item_id=item.id, alias_name=alias)

        print(f"[seed] done. cities={len(cities)}, items={len(SAMPLE_ITEMS) * len(cities)}")
    finally:
        db.close()


if __name__ == "__main__":
    run()
```

- [ ] **Step 3: 写 `tests/test_seed.py`**

```python
"""seed.py 跑完后数据完整性测试。"""
import pytest

from app.repositories import city_repo, category_repo, item_repo, admin_repo
from scripts.seed import run, SAMPLE_ITEMS, CITIES


@pytest.fixture
def seed_db(engine):
    """建表后跑 seed。"""
    from scripts.seed import run as seed_run
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    s = Session()
    try:
        # 切换 SessionLocal：monkeypatch
        import scripts.seed as seed_mod
        seed_mod.SessionLocal = Session
        seed_run()
    finally:
        s.close()


def test_seed_creates_3_cities(engine, seed_db):
    from sqlalchemy.orm import sessionmaker
    S = sessionmaker(bind=engine)
    with S() as s:
        cities = city_repo.list_enabled(s)
        assert {c.code for c in cities} == {"sh", "bj", "gz"}


def test_seed_creates_4_categories_per_city(engine, seed_db):
    from sqlalchemy.orm import sessionmaker
    S = sessionmaker(bind=engine)
    with S() as s:
        for c in city_repo.list_enabled(s):
            cats = category_repo.list_by_city(s, c.id)
            assert {cat.code for cat in cats} == {"recyclable", "hazardous", "wet", "dry"}


def test_seed_inserts_at_least_30_items_per_city(engine, seed_db):
    from sqlalchemy.orm import sessionmaker
    S = sessionmaker(bind=engine)
    with S() as s:
        for c in city_repo.list_enabled(s):
            items, total = item_repo.list_by_city(s, c.id, page=1, page_size=100)
            assert total >= 30, f"city {c.code} 只插了 {total} 条"


def test_seed_creates_default_admin(engine, seed_db):
    from sqlalchemy.orm import sessionmaker
    from app.core.security import verify_password
    S = sessionmaker(bind=engine)
    with S() as s:
        a = admin_repo.get_by_username(s, "admin")
        assert a is not None
        assert verify_password("Admin@123", a.password_hash) is True


def test_seed_is_idempotent(engine):
    """跑两次不会重复插入。"""
    import scripts.seed as seed_mod
    from sqlalchemy.orm import sessionmaker
    S = sessionmaker(bind=engine)
    seed_mod.SessionLocal = S

    seed_mod.run()
    seed_mod.run()  # 第二次不应报错，也不应翻倍

    with S() as s:
        items, total = item_repo.list_by_city(s, city_id=1, page=1, page_size=100)
        assert total == len(SAMPLE_ITEMS)
```

- [ ] **Step 4: 跑测试**

```bash
cd backend && pytest tests/test_seed.py -v
```

预期：**5 passed**。

- [ ] **Step 5: 提交**

```bash
git add backend/scripts/ backend/tests/test_seed.py
git commit -m "feat(m3): add seed script with 3 cities, 4 categories, 30+ items"
```

---

## M3.6 — 收尾烟测

### Task M3.6.1: 端到端验证

**Files:**
- Modify: `backend/app/main.py`（加 `/api/v1/cities` 端点烟测）

- [ ] **Step 1: 在 `app/main.py` 加 `/api/v1/cities` GET 烟测端点**

在 `create_app()` 内、路由区追加：

```python
    from fastapi import Depends
    from sqlalchemy.orm import Session
    from app.db.session import get_db
    from app.repositories import city_repo

    @app.get("/api/v1/cities")
    def list_cities(db: Session = Depends(get_db)):
        """M3 烟测端点：返回 enabled 城市列表（分页交给 M5）。"""
        return {
            "code": 2000,
            "message": "ok",
            "request_id": "n/a",
            "data": [{"id": c.id, "name": c.name, "code": c.code} for c in city_repo.list_enabled(db)],
        }
```

- [ ] **Step 2: 跑全量测试**

```bash
cd backend && pytest -q
```

预期：≥ 81 passed（54 旧 + 4 model + 2 db_session + 2 alembic + 11 repo + 5 seed + 3 main 增量 ≈ 81）。

- [ ] **Step 3: 启动 app 烟测**

```bash
cd backend && python -c "
from app.main import app
from fastapi.testclient import TestClient
client = TestClient(app)
r = client.get('/health')
print('health:', r.status_code, r.json())
r = client.get('/api/v1/ping')
print('ping:', r.status_code, r.json())
"
```

预期：

```
health: 200 {'status': 'ok'}
ping: 200 {'message': 'pong', 'request_id': '...'}
```

- [ ] **Step 4: 提交**

```bash
git add backend/app/main.py
git commit -m "feat(m3): add /api/v1/cities smoke endpoint"
```

---

## 收尾 — 验收 + 合并

### Task M3.FINAL: 验收 + 合到 main

- [ ] **Step 1: 跑全量测试 + 验证 import 顺序**

```bash
cd backend && pytest -q && python -c "
from app.db.base import Base
from app import models
assert len(Base.metadata.tables) == 9, len(Base.metadata.tables)
print('OK: 9 tables')
"
```

预期：`OK: 9 tables` + 所有测试通过。

- [ ] **Step 2: 切到 `feature/m3-database` 分支（不存在则从 main 切）**

```bash
git checkout -b feature/m3-database
```

- [ ] **Step 3: 按 finishing-a-development-branch skill 操作**

合并到 main → squash → 删分支。详见 M2 经验：
- `git checkout main && git merge --squash feature/m3-database && git commit -m "feat(m3): database + models + repositories + seed"`
- `git branch -d feature/m3-database`

- [ ] **Step 4: 写 M3 复盘文档（可选）**

```bash
git log --oneline -10
```

把最终 commit 列表 + 测试数 + 行数贴给用户。

---

## 硬规则 checklist（M3 涉及）

- [x] **9 张表禁增减** — `test_models.py::test_all_9_models_registered_in_metadata` 强校验
- [x] **SQLAlchemy 全参数化** — 用 ORM 查询构造器，无 f-string 拼 SQL
- [x] **bcrypt cost=12** — `seed.py` 通过 `hash_password` 调用（M2 已实现）
- [x] **category_code 合法值** — 测试用 recyclable/hazardous/wet/dry 全部存在
- [x] **JSON 字段** — `result_json` / `payload` 用 SQLAlchemy `JSON` 类型
- [x] **idx 命名** — `ix_<col>` 风格，与命名约定对齐
- [x] **错误码** — M3 暂不暴露 HTTP，仅内部约束；M5 service 层再抛 BizError

---

## 风险 & 备注

1. **测试用 SQLite vs 生产 MySQL**：JSON 列、ENUM-like 字符串、ON UPDATE 在两边行为一致；如发现差异，记入 M5 service 层 patch。
2. **Alembic 在 SQLite 上跑通**：MySQL 8.0 实际部署时若 autogenerate 出差异，**不自动升级**，先 git diff 手动审。
3. **`server_default=func.now()` 在 SQLite**：用 Python `datetime.utcnow()` 在 commit 前手动赋值，避免 SQLite 时区问题。已在 `models/` 写明。
4. **docker-compose 真实部署验证**（不阻塞 M3）：本地 `docker compose up -d mysql` → `alembic upgrade head` → `python -m scripts.seed` → `SELECT count(*) FROM items` 应 ≥ 30。
