"""Alembic 迁移在内存 SQLite 上能 upgrade + downgrade。"""
import os
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import StaticPool

# 用文件绝对路径，无论 cwd 是 backend/ 还是项目根都能找到 alembic.ini
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def alembic_cfg():
    cfg = Config(os.path.join(BACKEND_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND_DIR, "alembic"))
    test_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    cfg.set_main_option("sqlalchemy.url", "sqlite:///:memory:")
    cfg.attributes["engine"] = test_engine
    return cfg


def test_upgrade_creates_all_9_tables(alembic_cfg):
    command.upgrade(alembic_cfg, "head")
    insp = inspect(alembic_cfg.attributes["engine"])
    # alembic 自己会建 alembic_version 表，所以是 10 张
    tables = set(insp.get_table_names())
    expected_app_tables = {
        "users", "admins", "cities", "categories", "items",
        "item_aliases", "histories", "feedbacks", "audit_logs",
    }
    assert expected_app_tables.issubset(tables), f"缺：{expected_app_tables - tables}"


def test_downgrade_drops_all_app_tables(alembic_cfg):
    # Alembic: "base" = 无迁移状态；用 "-1" 回滚一步到无迁移
    # 用 "base" 是 no-op（alembic 视当前为 base 即跳过）
    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "-1")
    insp = inspect(alembic_cfg.attributes["engine"])
    # alembic_version 表在 downgrade 后仍存在（系统表）
    app_tables = {t for t in insp.get_table_names() if t != "alembic_version"}
    assert app_tables == set(), f"残留应用表：{app_tables}"


def test_upgrade_includes_v11_fields(alembic_cfg):
    """v1.1: users.enabled / admins.enabled / feedbacks 全字段都在迁移里。"""
    command.upgrade(alembic_cfg, "head")
    insp = inspect(alembic_cfg.attributes["engine"])
    users_cols = {c["name"] for c in insp.get_columns("users")}
    assert "enabled" in users_cols
    admins_cols = {c["name"] for c in insp.get_columns("admins")}
    assert "enabled" in admins_cols
    fb_cols = {c["name"] for c in insp.get_columns("feedbacks")}
    assert {"image_urls", "reply", "reply_at", "replied_by_admin_id"}.issubset(fb_cols)