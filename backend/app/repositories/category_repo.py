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


def list_all(db: Session) -> list[Category]:
    """后台管理用：返回全部分类。"""
    return db.query(Category).order_by(Category.city_id, Category.sort_order.asc()).all()


def update(db: Session, cat: Category, **fields) -> Category:
    for k, v in fields.items():
        setattr(cat, k, v)
    db.commit()
    db.refresh(cat)
    return cat


def delete(db: Session, cat: Category) -> None:
    db.delete(cat)
    db.commit()