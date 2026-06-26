"""前台历史记录 API。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, CurrentUser
from app.repositories import history_repo

router = APIRouter(prefix="/histories", tags=["前台历史记录"])


@router.get("", response_model=dict)
def list_histories(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取当前用户的历史记录列表。"""
    items, total = history_repo.list_by_user(
        db, current_user.id, page=page, page_size=page_size
    )
    return {
        "code": 2000,
        "message": "ok",
        "data": {
            "items": [
                {
                    "id": h.id,
                    "query_type": h.query_type,
                    "query_text": h.query_text,
                    "image_url": h.image_url,
                    "result_json": h.result_json,
                    "created_at": h.created_at.isoformat() if h.created_at else None,
                }
                for h in items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        },
    }


@router.get("/{history_id}", response_model=dict)
def get_history(
    history_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取历史记录详情。"""
    h = history_repo.get_by_id(db, history_id)
    if not h or h.user_id != current_user.id:
        return {"code": 4040, "message": "历史记录不存在"}
    return {
        "code": 2000,
        "message": "ok",
        "data": {
            "id": h.id,
            "query_type": h.query_type,
            "query_text": h.query_text,
            "image_url": h.image_url,
            "result_json": h.result_json,
            "created_at": h.created_at.isoformat() if h.created_at else None,
        },
    }


@router.delete("/{history_id}", response_model=dict)
def delete_history(
    history_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除单条历史记录。"""
    deleted = history_repo.delete_by_id(db, history_id, user_id=current_user.id)
    if not deleted:
        return {"code": 4040, "message": "历史记录不存在"}
    return {"code": 2000, "message": "删除成功"}
