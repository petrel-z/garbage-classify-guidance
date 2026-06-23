from typing import Optional
from sqlalchemy.orm import Session

from app.models.history import History


def create(db: Session, *, user_id: int, query_type: str,
           query_text: str | None = None, image_url: str | None = None,
           result_json: dict) -> History:
    h = History(
        user_id=user_id, query_type=query_type,
        query_text=query_text, image_url=image_url,
        result_json=result_json,
    )
    db.add(h)
    db.commit()
    db.refresh(h)
    return h


def get_by_id(db: Session, hist_id: int) -> Optional[History]:
    return db.get(History, hist_id)


def list_by_user(db: Session, user_id: int,
                 *, page: int = 1, page_size: int = 20) -> tuple[list[History], int]:
    q = db.query(History).filter(History.user_id == user_id)
    total = q.count()
    items = (
        q.order_by(History.created_at.desc(), History.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def delete_by_id(db: Session, hist_id: int, *, user_id: int) -> bool:
    """返回是否真的删了（鉴权用）。"""
    h = db.query(History).filter(History.id == hist_id, History.user_id == user_id).one_or_none()
    if h is None:
        return False
    db.delete(h)
    db.commit()
    return True