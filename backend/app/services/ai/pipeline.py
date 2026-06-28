"""AI 识别 Pipeline：图片 6 步 / 文字 4 步。

图片流程：bytes → data URL → VL 识别 → LLM 规范化 → DB 查询 → LLM 补全（可选）→ 写历史
文字流程：原文 → LLM 规范化 → DB 查询 → LLM 补全（可选）→ 写历史
"""
import base64
import logging

from app.core.exceptions import ParamError, UpstreamError
from app.db.session import get_session_factory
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
_FALLBACK_MSG = "未能识别，请换个角度重新拍照或用文字描述"


def _bytes_to_data_url(image_bytes: bytes, mime: str) -> str:
    """图片二进制 → base64 data URL（供 VL 模型直接读取）。"""
    b64 = base64.b64encode(image_bytes).decode()
    return f"data:{mime};base64,{b64}"


def _build_result(item, cat, *, alias_matched: str | None = None) -> dict:
    """统一构建返回结果。"""
    return {
        "item_id": item.id,
        "name": item.canonical_name,
        "alias_matched": alias_matched,
        "category_code": cat.code if cat else None,
        "category_name": cat.name if cat else None,
        "category_color": cat.color if cat else None,
        "description": item.definition,
        "tips": item.processing_method,
        "verified": item.verified,
    }


async def run_recognition_pipeline(
    *,
    user_id: int,
    city_id: int,
    image_bytes: bytes | None = None,
    mime: str | None = None,
    image_url: str | None = None,
) -> dict:
    """图片识别：6 步 Pipeline。

    优先用 image_bytes + mime（前端上传的原始数据）。
    若只传 image_url，则跳过 VL 直接走文字流程（OSS 场景留作扩展）。
    """
    # Step 1: 校验图片
    if image_bytes is not None:
        if mime is None:
            raise ParamError("传 image_bytes 时必须指定 mime")
        if mime not in _ALLOWED_MIMES:
            raise ParamError(f"不支持的图片格式: {mime}，仅支持 JPEG/PNG/WebP")
        if len(image_bytes) > _MAX_BYTES:
            raise ParamError(f"图片大小超过限制（最大 {_MAX_BYTES // 1024 // 1024}MB）")
        image_url = _bytes_to_data_url(image_bytes, mime)
    elif image_url is None:
        raise ParamError("必须提供 image 或 image_url")

    # Step 2: VL 识别
    logger.info("pipeline step2: VL 识别")
    try:
        vl_result = await qwen_vl.recognize_image(image_url)
    except Exception as exc:
        logger.warning("VL 识别失败: %s", exc)
        raise UpstreamError(f"图像识别失败: {exc}") from exc

    if not vl_result.items:
        raise ParamError("无法识别图中垃圾，请上传更清晰的图片")

    raw_names = [item.name for item in vl_result.items]
    logger.info("pipeline step2 result: %s", raw_names)

    # Step 3: LLM 规范化
    logger.info("pipeline step3: LLM 规范化")
    try:
        normalized = await qwen_llm.normalize_names(raw_names, city_id)
    except Exception as exc:
        logger.warning("名称规范化失败: %s", exc)
        # 降级：直接用 VL 返回的第一个名字
        normalized = type("Fallback", (), {"canonical_names": raw_names[:1]})()

    if not normalized.canonical_names:
        raise ParamError("无法从识别结果中提取垃圾名称")

    # Step 4-6: DB 查询 → 补全 → 写历史
    return await _lookup_and_complete(
        user_id=user_id,
        city_id=city_id,
        canonical_names=normalized.canonical_names,
        original_names=raw_names,
        query_type="image",
        image_url="uploaded",
    )


async def run_text_query_pipeline(
    *,
    user_id: int,
    city_id: int,
    query_text: str,
) -> dict:
    """文字查询：4 步 Pipeline（跳过 VL）。"""
    # Step 1: LLM 规范化
    logger.info("text pipeline step1: LLM 规范化 input=%s", query_text)
    try:
        normalized = await qwen_llm.normalize_names([query_text], city_id)
    except Exception as exc:
        logger.warning("文字规范化失败: %s，降级用原文", exc)
        normalized = type("Fallback", (), {"canonical_names": [query_text]})()

    canonical_names = normalized.canonical_names or [query_text]

    # Step 2-4: DB 查询 → 补全 → 写历史
    return await _lookup_and_complete(
        user_id=user_id,
        city_id=city_id,
        canonical_names=canonical_names,
        original_names=[query_text],
        query_type="text",
    )


async def _lookup_and_complete(
    *,
    user_id: int,
    city_id: int,
    canonical_names: list[str],
    original_names: list[str],
    query_type: str,
    image_url: str | None = None,
) -> dict:
    """DB 查询 → 未命中则 LLM 补全 → 写历史 → 返回结果。"""
    db = get_session_factory()()
    try:
        hit_item = None
        hit_alias_name = None

        # Step 4: DB 查询（先精确匹配 canonical_name，再查别名）
        for name in canonical_names:
            item = item_repo.search_by_canonical(db, name, city_id=city_id)
            if item is not None:
                hit_item = item
                hit_alias_name = name
                break

        if hit_item is None:
            for name in canonical_names:
                item = item_repo.search_by_alias(db, name, city_id=city_id)
                if item is not None:
                    hit_item = item
                    hit_alias_name = name
                    break

        # Step 5: 未命中 → LLM 补全入库
        if hit_item is None:
            primary_name = canonical_names[0]
            logger.info("pipeline step5: LLM 补全 name=%s", primary_name)
            try:
                completed = await qwen_llm.complete_item(primary_name, city_id)
            except Exception as exc:
                logger.error("LLM 补全失败: %s", exc)
                raise UpstreamError(_FALLBACK_MSG) from exc

            valid_codes = {"recyclable", "hazardous", "wet", "dry"}
            if completed.category_code not in valid_codes:
                raise ParamError(
                    f"LLM 返回了非法 category_code: {completed.category_code!r}"
                )

            cat = category_repo.get_by_city_and_code(
                db, city_id=city_id, code=completed.category_code
            )
            if cat is None:
                raise ParamError(
                    f"城市 {city_id} 下不存在 category_code={completed.category_code!r}"
                )

            hit_item = item_repo.create(
                db,
                canonical_name=primary_name,
                city_id=city_id,
                category_id=cat.id,
                definition=completed.definition,
                processing_method=completed.processing_method,
                disposal_notes=completed.disposal_notes,
                source="llm",
                verified=False,
            )
            # 别名自动沉淀：所有规范化名 + 原始名都入库
            all_aliases = set(canonical_names) | set(original_names)
            for alias in all_aliases:
                item_alias_repo.add_alias(db, item_id=hit_item.id, alias_name=alias)

            hit_alias_name = primary_name
            logger.info("pipeline step5: 新 item 入库 id=%s", hit_item.id)

        # Step 6: 构建结果 + 写历史
        cat = category_repo.get_by_id(db, hit_item.category_id)
        result = _build_result(hit_item, cat, alias_matched=hit_alias_name)

        history_repo.create(
            db,
            user_id=user_id,
            query_type=query_type,
            query_text=canonical_names[0] if query_type == "text" else None,
            image_url=image_url,
            result_json={
                "item_id": hit_item.id,
                "category_code": cat.code if cat else None,
            },
        )

        return result
    finally:
        db.close()
