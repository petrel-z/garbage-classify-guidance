from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models.feedback import Feedback


# v1.1 合法 status 值（M5 service 层会再 Pydantic Literal 校验）
LEGAL_STATUS = {"pending", "processing", "resolved"}


def create(db: Session, *, user_id: int, content: str,
           contact: str = "",
           image_urls: list[str] | None = None) -> Feedback:
    """v1.1: image_urls 参数对齐 SRS UC-07 ≤3 张图片。"""
    f = Feedback(
        user_id=user_id, content=content, contact=contact,
        image_urls=image_urls,
    )
    db.add(f)
    db.commit()
    db.refresh(f)
    return f


def get_by_id(db: Session, fid: int) -> Optional[Feedback]:
    return db.get(Feedback, fid)


def list_by_status(db: Session, status: str | None = None,
                   *, page: int = 1, page_size: int = 20) -> tuple[list[Feedback], int]:
    q = db.query(Feedback)
    if status is not None:
        q = q.filter(Feedback.status == status)
    total = q.count()
    items = (
        q.order_by(Feedback.created_at.desc(), Feedback.id.desc())
        .offset((page - 1) * page_size).limit(page_size).all()
    )
    return items, total


def update_status(db: Session, fb: Feedback, status: str) -> Feedback:
    """M5 调用前请确认 status in LEGAL_STATUS。"""
    fb.status = status
    db.commit()
    db.refresh(fb)
    return fb


# v1.1: SRS UC-13 管理员回复
def add_reply(db: Session, fb: Feedback, *, admin_id: int, reply: str) -> Feedback:
    fb.reply = reply
    fb.reply_at = datetime.utcnow()
    fb.replied_by_admin_id = admin_id
    if fb.status == "pending":
        fb.status = "resolved"  # 默认回复即视为已处理
    db.commit()
    db.refresh(fb)
    return fb