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