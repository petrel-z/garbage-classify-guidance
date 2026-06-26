from typing import Optional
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
    """别名命中：返回 Item 或 None。"""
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
    """M5.7 待审核列表。"""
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
    """M5.7 审核通过 / 驳回。"""
    item.verified = verified
    db.commit()
    db.refresh(item)
    return item


def list_filtered(
    db: Session,
    *,
    city_id: int | None = None,
    category_id: int | None = None,
    keyword: str | None = None,
    verified: bool | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Item], int]:
    """后台管理用：多条件组合筛选 + 分页。"""
    q = db.query(Item)
    if city_id is not None:
        q = q.filter(Item.city_id == city_id)
    if category_id is not None:
        q = q.filter(Item.category_id == category_id)
    if keyword:
        q = q.filter(Item.canonical_name.ilike(f"%{keyword}%"))
    if verified is not None:
        q = q.filter(Item.verified.is_(verified))
    total = q.count()
    items = (
        q.order_by(Item.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total