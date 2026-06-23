"""Repository 层 CRUD 测试。"""
import pytest

from app.repositories import (
    user_repo, admin_repo, city_repo, category_repo,
    item_repo, item_alias_repo, history_repo, feedback_repo, audit_log_repo,
)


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
    assert fetched.enabled is True  # v1.1


def test_user_set_enabled_v11(db_session):
    """v1.1 SRS UC-11：管理员可启停用户。"""
    u = user_repo.create(db_session, username="bob", password_hash="h")
    user_repo.set_enabled(db_session, u, False)
    assert user_repo.get_by_id(db_session, u.id).enabled is False


def test_admin_create_and_touch_last_login(db_session):
    a = admin_repo.create(db_session, username="root", password_hash="h")
    assert a.last_login_at is None
    admin_repo.touch_last_login(db_session, a)
    assert a.last_login_at is not None
    assert a.enabled is True  # v1.1


def test_admin_set_enabled_v11(db_session):
    a = admin_repo.create(db_session, username="a", password_hash="h")
    admin_repo.set_enabled(db_session, a, False)
    assert admin_repo.get_by_id(db_session, a.id).enabled is False


def test_city_list_enabled_orders_by_sort(db_session):
    city_repo.create(db_session, name="B", code="b", sort_order=2)
    city_repo.create(db_session, name="A", code="a", sort_order=1)
    city_repo.create(db_session, name="C", code="c", sort_order=3, enabled=False)
    cities = city_repo.list_enabled(db_session)
    assert [c.code for c in cities] == ["a", "b"]  # disabled=排除


def test_category_unique_per_city(db_session, sh_city):
    """unique 约束测试（防止 fixture 写错）。"""
    from sqlalchemy.exc import IntegrityError
    category_repo.create(db_session, city_id=sh_city.id, name="A",
                         code="recyclable", color="#000")
    with pytest.raises(IntegrityError):
        category_repo.create(db_session, city_id=sh_city.id, name="B",
                             code="recyclable", color="#fff")
        db_session.commit()


def test_item_create_and_find_by_canonical(db_session, sh_city, sh_categories):
    item = item_repo.create(
        db_session, canonical_name="苹果核", city_id=sh_city.id,
        category_id=sh_categories[2].id,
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
    oldest = items[-1]
    assert history_repo.delete_by_id(db_session, oldest.id, user_id=user.id) is True
    assert history_repo.delete_by_id(db_session, oldest.id, user_id=user.id) is False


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


def test_audit_log_create_and_list(db_session):
    a = admin_repo.create(db_session, username="admin", password_hash="h")
    audit_log_repo.create(db_session, admin_id=a.id, action="CREATE",
                          target_type="item", target_id=42)
    items, total = audit_log_repo.list_all(db_session)
    assert total == 1
    assert items[0].action == "CREATE"


# ===== v1.1 反馈增量测试 =====

def test_feedback_create_with_image_urls_v11(db_session):
    """v1.1: 反馈可附 ≤3 张图片 URL。"""
    user = user_repo.create(db_session, username="u", password_hash="h")
    fb = feedback_repo.create(
        db_session, user_id=user.id, content="图标错位",
        image_urls=["oss://a/1.jpg", "oss://a/2.jpg"],
    )
    assert fb.image_urls == ["oss://a/1.jpg", "oss://a/2.jpg"]
    assert fb.status == "pending"
    assert fb.reply is None


def test_feedback_add_reply_v11(db_session):
    """v1.1: SRS UC-13 管理员回复。"""
    user = user_repo.create(db_session, username="u", password_hash="h")
    admin = admin_repo.create(db_session, username="a", password_hash="h")
    fb = feedback_repo.create(db_session, user_id=user.id, content="x")
    feedback_repo.add_reply(db_session, fb, admin_id=admin.id, reply="已修复")
    assert fb.reply == "已修复"
    assert fb.replied_by_admin_id == admin.id
    assert fb.reply_at is not None
    assert fb.status == "resolved"


def test_feedback_add_reply_keeps_status_if_processing(db_session):
    """v1.1: status=processing 时回复不应强行改为 resolved。"""
    user = user_repo.create(db_session, username="u", password_hash="h")
    admin = admin_repo.create(db_session, username="a", password_hash="h")
    fb = feedback_repo.create(db_session, user_id=user.id, content="x")
    feedback_repo.update_status(db_session, fb, "processing")
    feedback_repo.add_reply(db_session, fb, admin_id=admin.id, reply="临时回复")
    assert fb.status == "processing"


def test_feedback_filter_by_status_v11(db_session):
    user = user_repo.create(db_session, username="u", password_hash="h")
    feedback_repo.create(db_session, user_id=user.id, content="a")
    fb2 = feedback_repo.create(db_session, user_id=user.id, content="b")
    feedback_repo.update_status(db_session, fb2, "resolved")
    items, total = feedback_repo.list_by_status(db_session, "resolved")
    assert total == 1
    assert items[0].id == fb2.id