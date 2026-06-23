"""垃圾条目（核心）。"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (
        Index("ix_items_canonical_name", "canonical_name"),
        Index("ix_items_city_category", "city_id", "category_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    canonical_name: Mapped[str] = mapped_column(String(64), nullable=False)
    city_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cities.id"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id"), nullable=False
    )
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    processing_method: Mapped[str] = mapped_column(Text, nullable=False)
    disposal_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # 'manual' 或 'llm' — 用 String(16) 避免依赖 MySQL ENUM（SQLite 测不了）
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    city = relationship("City", lazy="joined")
    category = relationship("Category", lazy="joined")
    aliases = relationship("ItemAlias", back_populates="item", lazy="select")