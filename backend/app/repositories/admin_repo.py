from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models.admin import Admin


def get_by_id(db: Session, admin_id: int) -> Optional[Admin]:
    return db.get(Admin, admin_id)


def get_by_username(db: Session, username: str) -> Optional[Admin]:
    return db.query(Admin).filter(Admin.username == username).one_or_none()


def create(db: Session, *, username: str, password_hash: str,
           role: str = "operator") -> Admin:
    a = Admin(username=username, password_hash=password_hash, role=role)
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def touch_last_login(db: Session, admin: Admin) -> None:
    admin.last_login_at = datetime.utcnow()
    db.commit()


# v1.1: 对称方法
def set_enabled(db: Session, admin: Admin, enabled: bool) -> Admin:
    admin.enabled = enabled
    db.commit()
    db.refresh(admin)
    return admin