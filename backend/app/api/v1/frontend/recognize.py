"""前台识别 API：接入真实 AI Pipeline。"""
import logging

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from app.core.deps import CurrentUser, get_current_user
from app.core.exceptions import ParamError
from app.services.ai.pipeline import run_recognition_pipeline, run_text_query_pipeline
from app.utils.throttle import check_rate_limit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/recognize", tags=["前台识别"])

_MAX_BYTES = 10 * 1024 * 1024
_ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}


def _ok(data, request_id: str = "") -> dict:
    return {"code": 2000, "message": "ok", "request_id": request_id, "data": data}


def _wrap_results(pipeline_results: list[dict]) -> dict:
    """将 pipeline 结果列表包装为前端期望的 items 数组格式。"""
    items = []
    for r in pipeline_results:
        items.append({
            "name": r.get("name"),
            "category_code": r.get("category_code"),
            "category_name": r.get("category_name"),
            "category_color": r.get("category_color"),
            "definition": r.get("definition"),
            "processing_method": r.get("processing_method"),
            "disposal_notes": "",
            "source": "llm_generated" if not r.get("verified") else "db_hit",
        })
    return {"items": items}


def _enforce_rate_limit(user_id: int) -> None:
    """识别接口限流：10 次/分钟/用户。"""
    ok, remaining = check_rate_limit(
        f"user:{user_id}:recognize", limit=10, window_seconds=60,
    )
    if not ok:
        raise ParamError("操作太频繁，请稍后再试（限流 10 次/分钟）")


@router.post("/image")
async def recognize_image(
    request: Request,
    file: UploadFile = File(...),
    city_id: int = Form(...),
    current_user: CurrentUser = Depends(get_current_user),
):
    """图片识别垃圾分类（真实 AI Pipeline）。"""
    _enforce_rate_limit(current_user.id)

    if file.content_type not in _ALLOWED_MIMES:
        raise ParamError(
            f"不支持的图片格式: {file.content_type}，仅支持 JPEG/PNG/WebP"
        )

    data = await file.read()
    if len(data) > _MAX_BYTES:
        raise ParamError(f"图片大小超过限制（最大 {_MAX_BYTES // 1024 // 1024}MB）")

    result = await run_recognition_pipeline(
        user_id=current_user.id,
        city_id=city_id,
        image_bytes=data,
        mime=file.content_type,
    )

    return _ok(_wrap_results(result), getattr(request.state, "request_id", ""))


@router.post("/text")
async def recognize_text(
    request: Request,
    query_text: str = Form(..., min_length=1, max_length=100),
    city_id: int = Form(...),
    current_user: CurrentUser = Depends(get_current_user),
):
    """文字查询垃圾分类（真实 AI Pipeline）。"""
    _enforce_rate_limit(current_user.id)

    result = await run_text_query_pipeline(
        user_id=current_user.id,
        city_id=city_id,
        query_text=query_text,
    )

    return _ok(_wrap_results(result), getattr(request.state, "request_id", ""))
