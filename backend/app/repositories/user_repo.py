from typing import Optional
from sqlalchemy.orm import Session

from app.models.user import User


def get_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.get(User, user_id)


def get_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).one_or_none()


def create(db: Session, *, username: str, password_hash: str,
           phone: str | None = None, email: str | None = None,
           current_city_id: int | None = None) -> User:
    u = User(
        username=username,
        password_hash=password_hash,
        phone=phone,
        email=email,
        current_city_id=current_city_id,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# v1.1: SRS UC-11 用户启停
def set_enabled(db: Session, user: User, enabled: bool) -> User:
    user.enabled = enabled
    db.commit()
    db.refresh(user)
    return user