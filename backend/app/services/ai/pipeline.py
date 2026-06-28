"""AI 识别 Pipeline：图片 6 步 / 文字 4 步。

图片流程：bytes → 压缩 → data URL → VL 识别（多物体）→ LLM 规范化 → 逐个 DB 查询 → LLM 补全（可选）→ 写历史
文字流程：原文 → LLM 规范化 → DB 查询 → LLM 补全（可选）→ 写历史
"""
import base64
import io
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
_VL_MAX_DIM = 1024
_FALLBACK_MSG = "未能识别，请换个角度重新拍照或用文字描述"


def _compress_image(image_bytes: bytes, mime: str) -> bytes:
    """压缩图片：超过 _VL_MAX_DIM 时等比缩放，JPEG 质量降到 80。"""
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes))

        w, h = img.size
        if max(w, h) > _VL_MAX_DIM:
            ratio = _VL_MAX_DIM / max(w, h)
            img = img.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)

        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
            out_mime = "image/jpeg"
        else:
            out_mime = mime

        buf = io.BytesIO()
        if out_mime == "image/jpeg":
            img.save(buf, format="JPEG", quality=80)
        else:
            img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception as e:
        logger.warning("图片压缩失败，使用原图: %s", e)
        return image_bytes


def _bytes_to_data_url(image_bytes: bytes, mime: str) -> str:
    """图片二进制 → base64 data URL（供 VL 模型直接读取）。"""
    b64 = base64.b64encode(image_bytes).decode()
    return f"data:{mime};base64,{b64}"


def _build_result(item, cat, *, alias_matched: str | None = None) -> dict:
    """统一构建单条返回结果。"""
    return {
        "item_id": item.id,
        "name": item.canonical_name,
        "alias_matched": alias_matched,
        "category_code": cat.code if cat else None,
        "category_name": cat.name if cat else None,
        "category_color": cat.color if cat else None,
        "definition": item.definition,
        "processing_method": item.processing_method,
        "verified": item.verified,
    }


async def run_recognition_pipeline(
    *,
    user_id: int,
    city_id: int,
    image_bytes: bytes | None = None,
    mime: str | None = None,
    image_url: str | None = None,
) -> list[dict]:
    """图片识别：6 步 Pipeline，返回所有识别到的物体列表。"""
    oss_url = None  # OSS 公开 URL（用于历史记录展示）

    # Step 1: 校验 + 压缩图片
    if image_bytes is not None:
        if mime is None:
            raise ParamError("传 image_bytes 时必须指定 mime")
        if mime not in _ALLOWED_MIMES:
            raise ParamError(f"不支持的图片格式: {mime}，仅支持 JPEG/PNG/WebP")
        if len(image_bytes) > _MAX_BYTES:
            raise ParamError(f"图片大小超过限制（最大 {_MAX_BYTES // 1024 // 1024}MB）")
        logger.info("pipeline step1: 压缩图片 原始大小=%dKB", len(image_bytes) // 1024)
        image_bytes = _compress_image(image_bytes, mime)
        mime = "image/jpeg"
        logger.info("pipeline step1: 压缩后=%dKB", len(image_bytes) // 1024)
        # 上传到 OSS 获取公开 URL（用于历史记录展示）
        from app.utils.oss import upload_bytes
        try:
            oss_url = upload_bytes(image_bytes, ext="jpg")
        except Exception as exc:
            logger.warning("OSS 上传失败: %s", exc)
            oss_url = None
        image_url = _bytes_to_data_url(image_bytes, mime)
    elif image_url is None:
        raise ParamError("必须提供 image 或 image_url")

    # Step 2: VL 识别（可能返回多个物体）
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
        normalized = type("Fallback", (), {"canonical_names": raw_names})()

    if not normalized.canonical_names:
        raise ParamError("无法从识别结果中提取垃圾名称")

    # 去重（保留顺序）
    seen = set()
    unique_names = []
    for name in normalized.canonical_names:
        if name not in seen:
            seen.add(name)
            unique_names.append(name)
    normalized.canonical_names = unique_names
    logger.info("pipeline step3 去重后: %s", unique_names)

    # Step 4-6: 逐个物体走 DB 查询 → 补全 → 写历史
    results = await _lookup_and_complete_batch(
        user_id=user_id,
        city_id=city_id,
        canonical_names=normalized.canonical_names,
        original_names=raw_names,
        query_type="image",
        image_url=oss_url,
    )

    if not results:
        raise ParamError("未能识别出任何物品的分类信息")

    return results


async def run_text_query_pipeline(
    *,
    user_id: int,
    city_id: int,
    query_text: str,
) -> list[dict]:
    """文字查询：4 步 Pipeline（跳过 VL），返回结果列表。"""
    # Step 1: LLM 规范化
    logger.info("text pipeline step1: LLM 规范化 input=%s", query_text)
    try:
        normalized = await qwen_llm.normalize_names([query_text], city_id)
    except Exception as exc:
        logger.warning("文字规范化失败: %s，降级用原文", exc)
        normalized = type("Fallback", (), {"canonical_names": [query_text]})()

    canonical_names = normalized.canonical_names or [query_text]

    # Step 2-4: DB 查询 → 补全 → 写历史
    return await _lookup_and_complete_batch(
        user_id=user_id,
        city_id=city_id,
        canonical_names=canonical_names,
        original_names=[query_text],
        query_type="text",
    )


async def _lookup_and_complete_batch(
    *,
    user_id: int,
    city_id: int,
    canonical_names: list[str],
    original_names: list[str],
    query_type: str,
    image_url: str | None = None,
) -> list[dict]:
    """对每个物体独立走 DB 查询 → 未命中则 LLM 补全 → 写历史 → 返回结果列表。"""
    db = get_session_factory()()
    results = []
    seen_ids = set()
    try:
        for name in canonical_names:
            try:
                result = await _lookup_single(
                    db=db,
                    user_id=user_id,
                    city_id=city_id,
                    name=name,
                    original_names=original_names,
                    query_type=query_type,
                    image_url=image_url,
                )
                if result and result["item_id"] not in seen_ids:
                    seen_ids.add(result["item_id"])
                    results.append(result)
            except Exception as exc:
                logger.warning("处理物体 %s 失败: %s", name, exc)
                continue

        # 写一条历史（包含完整结果）
        if results:
            history_repo.create(
                db,
                user_id=user_id,
                query_type=query_type,
                query_text=canonical_names[0] if query_type == "text" else None,
                image_url=image_url,
                result_json={
                    "items": [{
                        "item_id": r["item_id"],
                        "name": r["name"],
                        "category_code": r["category_code"],
                        "category_name": r["category_name"],
                        "category_color": r["category_color"],
                        "definition": r["definition"],
                        "processing_method": r["processing_method"],
                    } for r in results],
                },
            )
    finally:
        db.close()

    return results


async def _lookup_single(
    *,
    db,
    user_id: int,
    city_id: int,
    name: str,
    original_names: list[str],
    query_type: str,
    image_url: str | None = None,
) -> dict | None:
    """处理单个物体：DB 查询 → 未命中则 LLM 补全。"""
    hit_item = None
    hit_alias_name = None

    # DB 查询（先精确匹配 canonical_name，再查别名）
    item = item_repo.search_by_canonical(db, name, city_id=city_id)
    if item is not None:
        hit_item = item
        hit_alias_name = name
    else:
        item = item_repo.search_by_alias(db, name, city_id=city_id)
        if item is not None:
            hit_item = item
            hit_alias_name = name

    # 未命中 → LLM 补全入库
    if hit_item is None:
        logger.info("LLM 补全 name=%s", name)
        try:
            completed = await qwen_llm.complete_item(name, city_id)
        except Exception as exc:
            logger.error("LLM 补全失败: %s", exc)
            return None

        valid_codes = {"recyclable", "hazardous", "wet", "dry"}
        if completed.category_code not in valid_codes:
            logger.warning("非法 category_code: %s", completed.category_code)
            return None

        cat = category_repo.get_by_city_and_code(
            db, city_id=city_id, code=completed.category_code
        )
        if cat is None:
            logger.warning("城市 %d 下不存在 category_code=%s", city_id, completed.category_code)
            return None

        hit_item = item_repo.create(
            db,
            canonical_name=name,
            city_id=city_id,
            category_id=cat.id,
            definition=completed.definition,
            processing_method=completed.processing_method,
            disposal_notes=completed.disposal_notes,
            source="llm",
            verified=False,
        )
        # 别名自动沉淀
        all_aliases = set(original_names)
        for alias in all_aliases:
            item_alias_repo.add_alias(db, item_id=hit_item.id, alias_name=alias)

        hit_alias_name = name
        logger.info("新 item 入库 id=%s name=%s", hit_item.id, name)

    # 构建结果
    cat = category_repo.get_by_id(db, hit_item.category_id)
    return _build_result(hit_item, cat, alias_matched=hit_alias_name)
