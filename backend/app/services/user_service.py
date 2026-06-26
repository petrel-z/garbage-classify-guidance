"""前台用户 Service。"""
from sqlalchemy.orm import Session

from app.core.exceptions import BizError
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import User
from app.repositories import user_repo


def register(db: Session, *, username: str, password: str) -> dict:
    """注册新用户。

    Returns:
        dict: {"access_token": str, "token_type": "Bearer"}
    """
    # 检查用户名是否已存在
    existing = user_repo.get_by_username(db, username)
    if existing:
        raise BizError(code=4090, message="用户名已注册")

    # 创建用户
    password_hash = hash_password(password)
    user = user_repo.create(db, username=username, password_hash=password_hash)

    # 签发 token
    token = create_access_token({"sub": str(user.id), "username": user.username})
    return {"access_token": token, "token_type": "Bearer"}


def login(db: Session, *, username: str, password: str) -> dict:
    """用户登录。

    Returns:
        dict: {"access_token": str, "token_type": "Bearer"}
    """
    # 查找用户
    user = user_repo.get_by_username(db, username)
    if not user:
        raise BizError(code=4000, message="用户名或密码错误")

    # 检查用户是否启用
    if not user.enabled:
        raise BizError(code=4030, message="账号已停用，请联系管理员")

    # 验证密码
    if not verify_password(password, user.password_hash):
        raise BizError(code=4000, message="用户名或密码错误")

    # 签发 token
    token = create_access_token({"sub": str(user.id), "username": user.username})
    return {"access_token": token, "token_type": "Bearer"}


def refresh_token(current_user: User) -> dict:
    """刷新 token。

    Returns:
        dict: {"access_token": str, "token_type": "Bearer"}
    """
    token = create_access_token({"sub": str(current_user.id), "username": current_user.username})
    return {"access_token": token, "token_type": "Bearer"}


def get_user_info(current_user: User) -> dict:
    """获取当前用户信息。"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "phone": current_user.phone,
        "email": current_user.email,
        "current_city_id": current_user.current_city_id,
        "current_city_name": current_user.current_city.name if current_user.current_city else None,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
    }
