"""AI 识别 Pipeline：6 步串联。

URL → 下载校验 → VL 识别 → LLM 规范化 → DB 查询 → LLM 补全（可选）→ 写历史
"""
import logging

import httpx

from app.core.exceptions import ParamError, UpstreamError
from app.db.session import get_session_factory
from app.models.item import Item
from app.repositories import (
    category_repo,
    history_repo,
    item_alias_repo,
    item_repo,
)
from app.services.ai import qwen_llm, qwen_vl

logger = logging.getLogger(__name__)

_ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp"}
_MAX_BYTES = 10 * 1024 * 1024


def _download_image(url: str) -> tuple[bytes, str]:
    """下载图片，返回 (bytes, mime)。"""
    try:
        resp = httpx.get(url, timeout=30, follow_redirects=True)
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise UpstreamError(f"图片下载失败: {exc}") from exc

    content = resp.content
    if len(content) > _MAX_BYTES:
        raise ParamError(f"图片大小超过限制（最大 {_MAX_BYTES // 1024 // 1024}MB）")

    mime = resp.headers.get("content-type", "").split(";")[0].strip()
    if mime not in _ALLOWED_MIMES:
        ext_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
        lower = url.lower().rsplit(".", 1)[-1] if "." in url else ""
        mime = ext_map.get(lower, "")
    if mime not in _ALLOWED_MIMES:
        raise ParamError(f"不支持的图片格式: {mime or '未知'}，仅支持 JPEG/PNG/WebP")

    return content, mime


def run_recognition_pipeline(
    *,
    user_id: int,
    city_id: int,
    image_url: str | None = None,
    image_bytes: bytes | None = None,
    mime: str | None = None,
) -> dict:
    """执行完整的 6 步识别流程。

    两种调用方式（二选一）：
    - image_url: 传 HTTP URL，pipeline 自行下载（生产环境 OSS）
    - image_bytes + mime: 直接传二进制（开发环境 / 已有文件）

    Args:
        user_id: 当前用户 ID。
        city_id: 城市 ID（用于查 category）。
        image_url: 图片的 HTTP(S) URL。
        image_bytes: 图片二进制内容。
        mime: 图片 MIME 类型（传 image_bytes 时必填）。

    Returns:
        识别结果字典。
    """
    # Step 1: 获取图片
    if image_bytes is not None:
        if mime is None:
            raise ParamError("传 image_bytes 时必须指定 mime")
        if mime not in _ALLOWED_MIMES:
            raise ParamError(f"不支持的图片格式: {mime}，仅支持 JPEG/PNG/WebP")
        if len(image_bytes) > _MAX_BYTES:
            raise ParamError(f"图片大小超过限制（最大 {_MAX_BYTES // 1024 // 1024}MB）")
    elif image_url is not None:
        logger.info("pipeline step1: 下载图片")
        image_bytes, mime = _download_image(image_url)
    else:
        raise ParamError("必须提供 image_url 或 image_bytes")

    # Step 2: VL 识别
    logger.info("pipeline step2: VL 识别")
    vl_result = qwen_vl.recognize_image(image_bytes, mime=mime)
    if not vl_result:
        raise ParamError("无法识别图中垃圾，请上传更清晰的图片")

    # Step 3: LLM 规范化
    logger.info("pipeline step3: LLM 规范化")
    normalized = qwen_llm.normalize_names(vl_result)
    if not normalized.ordered_mapping:
        raise ParamError("无法从识别结果中提取垃圾名称")

    primary_name = normalized.ordered_mapping[0].standard_name

    # Step 4: DB 查询
    logger.info("pipeline step4: DB 查询 primary_name=%s", primary_name)
    db = get_session_factory()()
    try:
        hit_item: Item | None = None
        hit_alias_name: str | None = None

        for mapping in normalized.ordered_mapping:
            alias_row = item_alias_repo.get_by_alias(db, mapping.standard_name)
            if alias_row is not None:
                hit_item = item_repo.get_by_id(db, alias_row.item_id)
                if hit_item is not None:
                    hit_alias_name = mapping.standard_name
                    break

        if hit_item is None:
            hit_item = item_repo.get_by_name(db, primary_name)
            if hit_item is not None:
                hit_alias_name = primary_name

        # Step 5: 未命中 → LLM 补全入库
        if hit_item is None:
            logger.info("pipeline step5: LLM 补全 primary_name=%s", primary_name)
            completed = qwen_llm.complete_item(primary_name)

            valid_codes = {"recyclable", "hazardous", "wet", "dry"}
            if completed.category_code not in valid_codes:
                raise ParamError(
                    f"LLM 返回了非法 category_code: {completed.category_code!r}"
                )

            cat = category_repo.get_by_city_and_code(db, city_id=city_id, code=completed.category_code)
            if cat is None:
                raise ParamError(
                    f"城市 {city_id} 下不存在 category_code={completed.category_code!r}"
                )

            hit_item = item_repo.create(
                db,
                name=completed.name,
                category_id=cat.id,
                verified=False,
            )
            for mapping in normalized.ordered_mapping:
                item_alias_repo.add_alias(db, item_id=hit_item.id, alias_name=mapping.standard_name)

            hit_alias_name = primary_name
            logger.info("pipeline step5: 新 item 入库 id=%s", hit_item.id)

        # Step 6: 写历史 + 返回
        cat = category_repo.get_by_id(db, hit_item.category_id)
        history_repo.create(
            db,
            user_id=user_id,
            query_type="image",
            image_url=image_url or f"internal://upload/{user_id}",
            result_json={
                "item_id": hit_item.id,
                "category_code": cat.code if cat else None,
            },
        )

        return {
            "item_id": hit_item.id,
            "name": hit_item.canonical_name,
            "alias_matched": hit_alias_name,
            "category_code": cat.code if cat else None,
            "category_name": cat.name if cat else None,
            "description": hit_item.definition,
            "tips": hit_item.processing_method,
            "verified": hit_item.verified,
        }
    finally:
        db.close()
