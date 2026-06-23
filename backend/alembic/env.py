"""Alembic 运行时 — 用 app.core.config 拿 DATABASE_URL。

优先级：测试或调用方 set_main_option("sqlalchemy.url", ...) > ini > settings。
"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.db.base import Base
from app import models  # noqa: F401  触发 9 张表注册

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 用 Settings 里的 DATABASE_URL 覆盖 alembic.ini 的占位（仅当 ini 里没设或还是占位值时）
ini_url = config.get_main_option("sqlalchemy.url", "")
if not ini_url or ini_url.startswith("driver://"):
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
    # 优先用调用方塞进 cfg.attributes 的 engine（测试用 — in-memory SQLite）
    external_engine = config.attributes.get("engine")
    if external_engine is not None:
        connectable = external_engine
    else:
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