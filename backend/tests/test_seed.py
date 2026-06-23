"""seed.py 跑完后数据完整性测试。"""
import pytest

from app.repositories import city_repo, category_repo, item_repo, admin_repo


@pytest.fixture
def seed_db(engine):
    """建表后跑 seed（注入测试 SessionLocal）。"""
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    import scripts.seed as seed_mod
    seed_mod.run(SessionLocal=Session)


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
        assert a.enabled is True  # v1.1
        assert verify_password("CHANGE_ME_AFTER_SEED", a.password_hash) is True


def test_seed_is_idempotent(engine):
    """跑两次不会重复插入。"""
    from sqlalchemy.orm import sessionmaker
    from scripts.seed import run, SAMPLE_ITEMS
    S = sessionmaker(bind=engine)
    run(SessionLocal=S)
    run(SessionLocal=S)  # 第二次不应报错，也不应翻倍

    with S() as s:
        # 任意一个城市（city_id=1 即上海）应有 len(SAMPLE_ITEMS) 条
        items, total = item_repo.list_by_city(s, city_id=1, page=1, page_size=100)
        assert total == len(SAMPLE_ITEMS)