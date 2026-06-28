"""阿里云 OSS 客户端封装。"""
import datetime as _dt
import logging
import uuid

import oss2

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_client: oss2.Bucket | None = None


def get_oss_client() -> oss2.Bucket:
    """lazy 初始化 OSS Bucket 客户端；单例。"""
    global _client
    if _client is None:
        s = get_settings()
        auth = oss2.Auth(s.OSS_ACCESS_KEY_ID, s.OSS_ACCESS_KEY_SECRET)
        _client = oss2.Bucket(auth, s.OSS_ENDPOINT, s.OSS_BUCKET)
    return _client


def build_object_key(ext: str) -> str:
    """按天分目录生成对象 key：YYYY-MM-DD/<uuid4_hex>.<ext>。"""
    today = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d")
    return f"{today}/{uuid.uuid4().hex}.{ext.lstrip('.')}"


def public_url(key: str) -> str:
    """拼出 OSS 公开访问 URL。"""
    s = get_settings()
    return f"https://{s.OSS_BUCKET}.{s.OSS_ENDPOINT}/{key}"


def upload_bytes(data: bytes, ext: str = "jpg") -> str:
    """上传二进制数据到 OSS，返回公开 URL。

    Args:
        data: 图片二进制内容
        ext: 文件扩展名（jpg/png/webp）

    Returns:
        OSS 公开访问 URL
    """
    key = build_object_key(ext)
    client = get_oss_client()
    client.put_object(key, data)
    url = public_url(key)
    logger.info("OSS 上传成功: %s (%dKB)", key, len(data) // 1024)
    return url


def reset_oss_client() -> None:
    """测试用：清 singleton。"""
    global _client
    _client = None
