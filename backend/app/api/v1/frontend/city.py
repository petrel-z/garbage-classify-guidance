"""前台城市 API。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, CurrentUser
from app.repositories import city_repo, user_repo

router = APIRouter(prefix="/cities", tags=["前台城市"])


@router.get("", response_model=dict)
def list_cities(db: Session = Depends(get_db)):
    """获取启用的城市列表。"""
    cities = city_repo.list_enabled(db)
    return {
        "code": 2000,
        "message": "ok",
        "data": [
            {"id": c.id, "name": c.name, "code": c.code}
            for c in cities
        ],
    }


@router.put("/me", response_model=dict)
def switch_city(
    city_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """切换当前用户的城市。"""
    # 验证城市存在且启用
    city = city_repo.get_by_id(db, city_id)
    if not city or not city.enabled:
        return {"code": 4040, "message": "城市不存在或未启用"}

    # 更新用户的城市偏好
    user = user_repo.get_by_id(db, current_user.id)
    if not user:
        return {"code": 4040, "message": "用户不存在"}

    user.current_city_id = city_id
    db.commit()

    return {"code": 2000, "message": "切换成功", "data": {"city_id": city_id, "city_name": city.name}}
