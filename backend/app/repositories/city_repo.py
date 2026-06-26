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


def list_all(db: Session) -> list[City]:
    """后台管理用：返回全部城市（含禁用）。"""
    return db.query(City).order_by(City.sort_order.asc(), City.id.asc()).all()


def update(db: Session, city: City, **fields) -> City:
    for k, v in fields.items():
        setattr(city, k, v)
    db.commit()
    db.refresh(city)
    return city


def delete(db: Session, city: City) -> None:
    db.delete(city)
    db.commit()