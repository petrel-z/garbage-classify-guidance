"""后台管理 API：/api/v1/admin/*。

19 个端点：登录 + 城市 CRUD + 分类 CRUD + 条目 CRUD/审核/别名 + 反馈 + 统计 + 审计。
"""
import logging

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_admin, get_db
from app.core.exceptions import ConflictError, NotFoundError, ParamError
from app.core.security import create_access_token, verify_password
from app.repositories import (
    admin_repo,
    audit_log_repo,
    category_repo,
    city_repo,
    feedback_repo,
    item_alias_repo,
    item_repo,
    user_repo,
)
from app.schemas.admin import (
    AliasAddReq,
    FeedbackReplyReq,
    ItemVerifyReq,
    StatsOverview,
)
from app.schemas.auth import LoginReq, TokenResp
from app.schemas.city import CityCreateReq

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin", tags=["后台管理"])


# ── 辅助 ──────────────────────────────────────────────

def _ok(data=None, request_id: str = ""):
    return {"code": 2000, "message": "ok", "request_id": request_id, "data": data}


def _audit(db: Session, admin_id: int, action: str,
           target_type: str, target_id: int | None = None,
           payload: dict | None = None):
    """写审计日志，失败不阻塞主流程。"""
    try:
        audit_log_repo.create(
            db, admin_id=admin_id, action=action,
            target_type=target_type, target_id=target_id, payload=payload,
        )
    except Exception:
        logger.warning("audit_log 写入失败", exc_info=True)


# ── Auth ──────────────────────────────────────────────

@router.post("/auth/login")
def admin_login(body: LoginReq, request: Request, db: Session = Depends(get_db)):
    """管理员登录。"""
    admin = admin_repo.get_by_username(db, body.username)
    if admin is None or not verify_password(body.password, admin.password_hash):
        raise ParamError("用户名或密码错误")
    if not admin.enabled:
        raise ParamError("账号已被禁用")

    admin_repo.touch_last_login(db, admin)
    token = create_access_token(
        payload={"sub": str(admin.id), "username": admin.username, "is_admin": True},
        is_admin=True,
    )
    return _ok(
        {"access_token": token, "token_type": "bearer", "expires_in": 3600},
        getattr(request.state, "request_id", ""),
    )


@router.get("/auth/me")
def admin_me(request: Request, current_admin=Depends(get_current_admin)):
    """当前管理员信息。"""
    return _ok(
        {"id": current_admin.id, "username": current_admin.username, "role": current_admin.role},
        getattr(request.state, "request_id", ""),
    )


# ── Cities CRUD ───────────────────────────────────────

@router.get("/cities")
def list_cities(request: Request, db: Session = Depends(get_db)):
    cities = city_repo.list_all(db)
    return _ok(
        [{"id": c.id, "name": c.name, "code": c.code,
          "enabled": c.enabled, "sort_order": c.sort_order} for c in cities],
        getattr(request.state, "request_id", ""),
    )


@router.post("/cities")
def create_city(body: CityCreateReq, request: Request,
                db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    if city_repo.get_by_code(db, body.code) is not None:
        raise ConflictError(f"城市 code={body.code!r} 已存在")
    city = city_repo.create(db, name=body.name, code=body.code)
    _audit(db, admin.id, "create", "city", city.id, {"name": body.name, "code": body.code})
    return _ok(
        {"id": city.id, "name": city.name, "code": city.code,
         "enabled": city.enabled, "sort_order": city.sort_order},
        getattr(request.state, "request_id", ""),
    )


@router.put("/cities/{city_id}")
def update_city(city_id: int, body: CityCreateReq, request: Request,
                db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    city = city_repo.get_by_id(db, city_id)
    if city is None:
        raise NotFoundError(f"城市 id={city_id} 不存在")
    city = city_repo.update(db, city, name=body.name, code=body.code)
    _audit(db, admin.id, "update", "city", city.id)
    return _ok(
        {"id": city.id, "name": city.name, "code": city.code,
         "enabled": city.enabled, "sort_order": city.sort_order},
        getattr(request.state, "request_id", ""),
    )


@router.delete("/cities/{city_id}")
def delete_city(city_id: int, request: Request,
                db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    city = city_repo.get_by_id(db, city_id)
    if city is None:
        raise NotFoundError(f"城市 id={city_id} 不存在")
    city_repo.delete(db, city)
    _audit(db, admin.id, "delete", "city", city_id)
    return _ok(None, getattr(request.state, "request_id", ""))


# ── Categories CRUD ───────────────────────────────────

@router.get("/categories")
def list_categories(request: Request, db: Session = Depends(get_db)):
    cats = category_repo.list_all(db)
    return _ok(
        [{"id": c.id, "city_id": c.city_id, "name": c.name,
          "code": c.code, "color": c.color, "sort_order": c.sort_order} for c in cats],
        getattr(request.state, "request_id", ""),
    )


@router.post("/categories")
def create_category(city_id: int, name: str, code: str, color: str,
                    sort_order: int = 0, request: Request = None,
                    db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    if city_repo.get_by_id(db, city_id) is None:
        raise NotFoundError(f"城市 id={city_id} 不存在")
    if category_repo.get_by_city_and_code(db, city_id=city_id, code=code) is not None:
        raise ConflictError(f"分类 code={code!r} 在该城市已存在")
    cat = category_repo.create(db, city_id=city_id, name=name, code=code,
                               color=color, sort_order=sort_order)
    _audit(db, admin.id, "create", "category", cat.id)
    return _ok(
        {"id": cat.id, "city_id": cat.city_id, "name": cat.name,
         "code": cat.code, "color": cat.color, "sort_order": cat.sort_order},
        getattr(request.state, "request_id", ""),
    )


@router.put("/categories/{cat_id}")
def update_category(cat_id: int, body: dict, request: Request,
                    db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    """更新分类（接收 JSON 请求体）。"""
    cat = category_repo.get_by_id(db, cat_id)
    if cat is None:
        raise NotFoundError(f"分类 id={cat_id} 不存在")

    fields = {}
    if "name" in body and body["name"] is not None:
        fields["name"] = body["name"]
    if "color" in body and body["color"] is not None:
        fields["color"] = body["color"]
    if "sort_order" in body and body["sort_order"] is not None:
        fields["sort_order"] = body["sort_order"]
    if fields:
        cat = category_repo.update(db, cat, **fields)
    _audit(db, admin.id, "update", "category", cat.id)
    return _ok(
        {"id": cat.id, "city_id": cat.city_id, "name": cat.name,
         "code": cat.code, "color": cat.color, "sort_order": cat.sort_order},
        getattr(request.state, "request_id", ""),
    )


@router.delete("/categories/{cat_id}")
def delete_category(cat_id: int, request: Request,
                    db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    cat = category_repo.get_by_id(db, cat_id)
    if cat is None:
        raise NotFoundError(f"分类 id={cat_id} 不存在")
    category_repo.delete(db, cat)
    _audit(db, admin.id, "delete", "category", cat_id)
    return _ok(None, getattr(request.state, "request_id", ""))


# ── Items CRUD + 审核 + 别名 ──────────────────────────

@router.get("/items")
def list_items(
    request: Request,
    city_id: int | None = None,
    category_id: int | None = None,
    keyword: str | None = None,
    verified: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = item_repo.list_filtered(
        db, city_id=city_id, category_id=category_id,
        keyword=keyword, verified=verified, page=page, page_size=page_size,
    )
    return _ok(
        {"total": total, "page": page, "page_size": page_size,
         "items": [{"id": i.id, "canonical_name": i.canonical_name,
                     "city_id": i.city_id, "category_id": i.category_id,
                     "source": i.source, "verified": i.verified,
                     "definition": i.definition,
                     "processing_method": i.processing_method,
                     "disposal_notes": i.disposal_notes} for i in items]},
        getattr(request.state, "request_id", ""),
    )


@router.get("/items/{item_id}")
def get_item(item_id: int, request: Request, db: Session = Depends(get_db)):
    """获取条目详情。"""
    item = item_repo.get_by_id(db, item_id)
    if item is None:
        raise NotFoundError(f"条目 id={item_id} 不存在")
    return _ok(
        {"id": item.id, "canonical_name": item.canonical_name,
         "city_id": item.city_id, "category_id": item.category_id,
         "source": item.source, "verified": item.verified,
         "definition": item.definition,
         "processing_method": item.processing_method,
         "disposal_notes": item.disposal_notes},
        getattr(request.state, "request_id", ""),
    )


@router.post("/items")
def create_item(
    request: Request,
    canonical_name: str = Query(..., min_length=1, max_length=64),
    city_id: int = Query(..., gt=0),
    category_id: int = Query(..., gt=0),
    definition: str = Query(..., min_length=1),
    processing_method: str = Query(..., min_length=1),
    disposal_notes: str = Query(""),
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
):
    if city_repo.get_by_id(db, city_id) is None:
        raise NotFoundError(f"城市 id={city_id} 不存在")
    if category_repo.get_by_id(db, category_id) is None:
        raise NotFoundError(f"分类 id={category_id} 不存在")
    item = item_repo.create(
        db, canonical_name=canonical_name, city_id=city_id,
        category_id=category_id, definition=definition,
        processing_method=processing_method, disposal_notes=disposal_notes,
        source="manual", verified=True,
    )
    _audit(db, admin.id, "create", "item", item.id, {"name": canonical_name})
    return _ok(
        {"id": item.id, "canonical_name": item.canonical_name,
         "city_id": item.city_id, "category_id": item.category_id,
         "verified": item.verified},
        getattr(request.state, "request_id", ""),
    )


@router.put("/items/{item_id}")
def update_item(item_id: int, request: Request,
                canonical_name: str | None = None,
                category_id: int | None = None,
                definition: str | None = None,
                processing_method: str | None = None,
                disposal_notes: str | None = None,
                db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = item_repo.get_by_id(db, item_id)
    if item is None:
        raise NotFoundError(f"条目 id={item_id} 不存在")
    fields = {}
    if canonical_name is not None:
        fields["canonical_name"] = canonical_name
    if category_id is not None:
        fields["category_id"] = category_id
    if definition is not None:
        fields["definition"] = definition
    if processing_method is not None:
        fields["processing_method"] = processing_method
    if disposal_notes is not None:
        fields["disposal_notes"] = disposal_notes
    if fields:
        item = item_repo.update(db, item, **fields)
    _audit(db, admin.id, "update", "item", item.id)
    return _ok(
        {"id": item.id, "canonical_name": item.canonical_name, "verified": item.verified},
        getattr(request.state, "request_id", ""),
    )


@router.delete("/items/{item_id}")
def delete_item(item_id: int, request: Request,
                db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = item_repo.get_by_id(db, item_id)
    if item is None:
        raise NotFoundError(f"条目 id={item_id} 不存在")
    item_repo.delete(db, item)
    _audit(db, admin.id, "delete", "item", item_id)
    return _ok(None, getattr(request.state, "request_id", ""))


@router.post("/items/{item_id}/verify")
def verify_item(item_id: int, body: ItemVerifyReq, request: Request,
                db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = item_repo.get_by_id(db, item_id)
    if item is None:
        raise NotFoundError(f"条目 id={item_id} 不存在")
    item = item_repo.set_verified(db, item, body.verified)
    action = "verify" if body.verified else "reject"
    _audit(db, admin.id, action, "item", item.id)
    return _ok(
        {"id": item.id, "verified": item.verified},
        getattr(request.state, "request_id", ""),
    )


@router.post("/items/{item_id}/aliases")
def add_alias(item_id: int, body: AliasAddReq, request: Request,
              db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    item = item_repo.get_by_id(db, item_id)
    if item is None:
        raise NotFoundError(f"条目 id={item_id} 不存在")
    alias = item_alias_repo.add_alias(db, item_id=item_id, alias_name=body.alias_name)
    _audit(db, admin.id, "add_alias", "item", item.id, {"alias": body.alias_name})
    return _ok(
        {"id": alias.id, "item_id": alias.item_id, "alias_name": alias.alias_name},
        getattr(request.state, "request_id", ""),
    )


# ── Feedbacks ─────────────────────────────────────────

@router.get("/feedbacks")
def list_feedbacks(
    request: Request,
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = feedback_repo.list_by_status(db, status=status, page=page, page_size=page_size)
    return _ok(
        {"total": total, "page": page, "page_size": page_size,
         "items": [{"id": f.id, "user_id": f.user_id, "content": f.content[:100],
                     "status": f.status, "contact": f.contact,
                     "reply": f.reply, "created_at": str(f.created_at)} for f in items]},
        getattr(request.state, "request_id", ""),
    )


@router.post("/feedbacks/{fb_id}/reply")
def reply_feedback(fb_id: int, body: FeedbackReplyReq, request: Request,
                   db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    fb = feedback_repo.get_by_id(db, fb_id)
    if fb is None:
        raise NotFoundError(f"反馈 id={fb_id} 不存在")
    fb = feedback_repo.add_reply(db, fb, admin_id=admin.id, reply=body.reply)
    _audit(db, admin.id, "reply", "feedback", fb.id)
    return _ok(
        {"id": fb.id, "status": fb.status, "reply": fb.reply},
        getattr(request.state, "request_id", ""),
    )


# ── Stats + Audit ─────────────────────────────────────

@router.get("/stats/overview")
def stats_overview(request: Request, db: Session = Depends(get_db)):
    """仪表盘统计：用户数、条目数、反馈数、待审核条目数。"""
    from app.models.feedback import Feedback
    from app.models.item import Item
    from app.models.user import User

    total_users = db.query(User).count()
    total_items = db.query(Item).count()
    total_feedbacks = db.query(Feedback).count()
    pending_items = db.query(Item).filter(Item.source == "llm", Item.verified.is_(False)).count()

    return _ok(
        StatsOverview(
            total_users=total_users,
            total_items=total_items,
            total_feedbacks=total_feedbacks,
            pending_items=pending_items,
        ).model_dump(),
        getattr(request.state, "request_id", ""),
    )


@router.get("/audit-logs")
def list_audit_logs(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = audit_log_repo.list_all(db, page=page, page_size=page_size)
    return _ok(
        {"total": total, "page": page, "page_size": page_size,
         "items": [{"id": log.id, "admin_id": log.admin_id,
                     "action": log.action, "target_type": log.target_type,
                     "target_id": log.target_id, "created_at": str(log.created_at)}
                    for log in items]},
        getattr(request.state, "request_id", ""),
    )
