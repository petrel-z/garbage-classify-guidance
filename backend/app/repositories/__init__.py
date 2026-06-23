"""Repository 层 — 只做 CRUD + 拼查询，不写业务规则。"""
from app.repositories import (
    admin_repo,
    audit_log_repo,
    category_repo,
    city_repo,
    feedback_repo,
    history_repo,
    item_alias_repo,
    item_repo,
    user_repo,
)

__all__ = [
    "admin_repo",
    "audit_log_repo",
    "category_repo",
    "city_repo",
    "feedback_repo",
    "history_repo",
    "item_alias_repo",
    "item_repo",
    "user_repo",
]