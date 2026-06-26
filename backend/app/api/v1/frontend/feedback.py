"""前台反馈 API。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, CurrentUser
from app.repositories import feedback_repo
from app.schemas.feedback import FeedbackCreateReq

router = APIRouter(prefix="/feedbacks", tags=["前台反馈"])


@router.post("", response_model=dict)
def create_feedback(
    req: FeedbackCreateReq,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """提交反馈。"""
    fb = feedback_repo.create(
        db,
        user_id=current_user.id,
        content=req.content,
        contact=req.contact or "",
    )
    return {
        "code": 2000,
        "message": "反馈已收到",
        "data": {"id": fb.id},
    }
