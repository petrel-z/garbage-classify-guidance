"""用户反馈。

v1.1 字段对齐 SRS UC-07（≤3 张图片）+ UC-13（管理员回复）。
status 取值：pending / processing / resolved（M5 service 层 Literal 强校验）。
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Feedback(Base):
    __tablename__ = "feedbacks"
    __table_args__ = (Index("ix_feedbacks_status_time", "status", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    contact: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    # v1.1: SRS UC-07 — 最多 3 张图片 URL（OSS key）；用 JSON 而非 BLOB，存的是 URL 列表
    image_urls: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    # pending / processing / resolved — 由 M5 service 层 Pydantic Literal 校验
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    # v1.1: SRS UC-13 管理员回复
    reply: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reply_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    replied_by_admin_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("admins.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )