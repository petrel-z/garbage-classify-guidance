"""初始化数据：3 城市 + 4 分类 × 3 + 30+ 条样例条目 + 别名 + 默认 admin。

可重复跑（idempotent）：已存在的 city/category/item 跳过。
用法：cd backend && python -m scripts.seed

默认 admin 密码上线前必须改（见 README/CLAUDE.md）。
"""
from __future__ import annotations

from sqlalchemy.orm import sessionmaker

from app.db.session import get_engine
from app.repositories import (
    city_repo, category_repo, item_repo, item_alias_repo, admin_repo,
)
from app.core.security import hash_password


# 测试期可被 monkeypatch 覆盖
def _get_session_local():
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False)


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

# v1.1：占位符 — 上线前必须改
DEFAULT_ADMIN = {"username": "admin", "password": "CHANGE_ME_AFTER_SEED", "role": "super"}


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
    print(f"[seed] created default admin: {DEFAULT_ADMIN['username']}")


def run(SessionLocal=None) -> None:
    if SessionLocal is None:
        SessionLocal = _get_session_local()
    db = SessionLocal()
    try:
        _ensure_default_admin(db)

        cities = [_get_or_create_city(db, **c) for c in CITIES]

        city_categories: dict[int, dict[str, object]] = {}
        for c in cities:
            city_categories[c.id] = {
                t["code"]: _get_or_create_category(db, city_id=c.id, **t)
                for t in CATEGORY_TEMPLATES
            }

        for c in cities:
            cat_map = city_categories[c.id]
            for entry in SAMPLE_ITEMS:
                name, code, definition, processing, aliases = entry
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