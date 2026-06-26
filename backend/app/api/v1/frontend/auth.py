"""前台认证 API。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, CurrentUser
from app.schemas.auth import RegisterReq, LoginReq, TokenResp
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["前台认证"])


@router.post("/register", response_model=dict)
def register(req: RegisterReq, db: Session = Depends(get_db)):
    """用户注册。"""
    result = user_service.register(db, username=req.username, password=req.password)
    return {"code": 2000, "message": "注册成功", "data": result}


@router.post("/login", response_model=dict)
def login(req: LoginReq, db: Session = Depends(get_db)):
    """用户登录。"""
    result = user_service.login(db, username=req.username, password=req.password)
    return {"code": 2000, "message": "登录成功", "data": result}


@router.post("/refresh", response_model=dict)
def refresh(current_user: CurrentUser = Depends(get_current_user)):
    """刷新 token。"""
    # 需要从 DB 获取完整的 User 对象
    from app.repositories import user_repo
    from app.db.session import get_db

    # 获取数据库会话
    db = next(get_db())
    try:
        user = user_repo.get_by_id(db, current_user.id)
        if not user:
            return {"code": 4040, "message": "用户不存在"}
        result = user_service.refresh_token(user)
        return {"code": 2000, "message": "刷新成功", "data": result}
    finally:
        db.close()


@router.get("/me", response_model=dict)
def get_me(current_user: CurrentUser = Depends(get_current_user)):
    """获取当前用户信息。"""
    from app.repositories import user_repo
    from app.db.session import get_db

    db = next(get_db())
    try:
        user = user_repo.get_by_id(db, current_user.id)
        if not user:
            return {"code": 4040, "message": "用户不存在"}
        result = user_service.get_user_info(user)
        return {"code": 2000, "message": "ok", "data": result}
    finally:
        db.close()
