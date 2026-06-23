"""阿里云 OSS 客户端封装。

M2 只做 lazy 初始化 + URL/key 生成。真实 upload_bytes 在 M7 接入。
"""
import datetime as _dt
import uuid

import oss2

from app.core.config import get_settings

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


def reset_oss_client() -> None:
    """测试用：清 singleton。"""
    global _client
    _client = None
