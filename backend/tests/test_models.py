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
    # v1.1: feedbacks 状态时间索引
    fb_indexes = {ix["name"] for ix in insp.get_indexes("feedbacks")}
    assert "ix_feedbacks_status_time" in fb_indexes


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


# ===== v1.1 增量测试 =====

def test_users_enabled_default_true():
    """v1.1 SRS UC-11 用户启停字段。"""
    from app.models import User

    col = User.__table__.columns["enabled"]
    assert col.default.arg is True
    assert col.nullable is False


def test_admins_enabled_default_true():
    """v1.1 admins 对称字段。"""
    from app.models import Admin

    col = Admin.__table__.columns["enabled"]
    assert col.default.arg is True


def test_feedbacks_has_image_urls_reply_fields():
    """v1.1 SRS UC-07 + UC-13 反馈补全字段。"""
    from app.models import Feedback

    cols = {c.name for c in Feedback.__table__.columns}
    expected_extra = {"image_urls", "reply", "reply_at", "replied_by_admin_id"}
    assert expected_extra.issubset(cols), f"缺字段：{expected_extra - cols}"
    # status 默认 pending
    assert Feedback.__table__.columns["status"].default.arg == "pending"