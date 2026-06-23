from typing import Optional
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def create(db: Session, *, admin_id: int, action: str, target_type: str,
           target_id: int | None = None, payload: dict | None = None) -> AuditLog:
    log = AuditLog(
        admin_id=admin_id, action=action, target_type=target_type,
        target_id=target_id, payload=payload,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def list_by_admin(db: Session, admin_id: int,
                  *, page: int = 1, page_size: int = 20) -> tuple[list[AuditLog], int]:
    q = db.query(AuditLog).filter(AuditLog.admin_id == admin_id)
    total = q.count()
    items = (
        q.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size).limit(page_size).all()
    )
    return items, total


def list_all(db: Session, *, page: int = 1, page_size: int = 20) -> tuple[list[AuditLog], int]:
    q = db.query(AuditLog)
    total = q.count()
    items = (
        q.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size).limit(page_size).all()
    )
    return items, total