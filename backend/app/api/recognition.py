"""识别 API：POST /api/v1/recognition。"""
import logging

from fastapi import APIRouter, Depends, File, Request, UploadFile

from app.core.deps import CurrentUser, get_current_user
from app.core.exceptions import ParamError
from app.services.ai.pipeline import run_recognition_pipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/recognition", tags=["识别"])

_MAX_BYTES = 10 * 1024 * 1024
_ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}


@router.post("")
async def recognize(
    request: Request,
    current_user: CurrentUser = Depends(get_current_user),
    image: UploadFile = File(...),
) -> dict:
    """图片识别垃圾分类。

    - 接收 multipart/form-data，字段名 `image`
    - 需要登录（JWT Bearer token）
    """
    if image.content_type not in _ALLOWED_MIMES:
        raise ParamError(
            f"不支持的图片格式: {image.content_type}，仅支持 JPEG/PNG/WebP"
        )

    data = await image.read()
    if len(data) > _MAX_BYTES:
        raise ParamError(f"图片大小超过限制（最大 {_MAX_BYTES // 1024 // 1024}MB）")

    result = await run_recognition_pipeline(
        user_id=current_user.id,
        city_id=current_user.current_city_id,
        image_bytes=data,
        mime=image.content_type,
    )

    return {
        "code": 2000,
        "message": "ok",
        "request_id": getattr(request.state, "request_id", ""),
        "data": {"items": result},
    }
