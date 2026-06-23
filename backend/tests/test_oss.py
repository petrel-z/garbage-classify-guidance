"""OSS 客户端测试：不连真 OSS，只验 URL 生成格式与 lazy 初始化。"""

import pytest


@pytest.fixture(autouse=True)
def _oss_env(monkeypatch):
    monkeypatch.setenv("OSS_ACCESS_KEY_ID", "test-akid")
    monkeypatch.setenv("OSS_ACCESS_KEY_SECRET", "test-aksecret")
    monkeypatch.setenv("OSS_BUCKET", "garbage-classify-img")
    monkeypatch.setenv("OSS_ENDPOINT", "oss-cn-shanghai.aliyuncs.com")
    from app.core.config import get_settings
    get_settings.cache_clear()
    yield


def test_oss_object_key_format():
    """key 形如 2026-06-22/<uuid>.jpg；按天分目录。"""
    from app.utils.oss import build_object_key

    key = build_object_key("jpg")
    assert key.startswith("2026-06-") or key.startswith("2026-07-") or key.startswith("2026-08-")
    assert key.endswith(".jpg")
    # uuid4().hex 长度 = 32
    assert len(key.split("/", 1)[1].split(".")[0]) == 32


def test_oss_public_url_format():
    """public_url(key) 返回 https://<bucket>.<endpoint>/<key>。"""
    from app.utils.oss import public_url

    url = public_url("2026-06-22/abc.jpg")
    assert url == "https://garbage-classify-img.oss-cn-shanghai.aliyuncs.com/2026-06-22/abc.jpg"


def test_oss_client_lazy_init():
    """get_oss_client() 首次调用才创建 bucket，重复调用返同一实例。"""
    from app.utils import oss

    # 重置 singleton
    oss._client = None

    c1 = oss.get_oss_client()
    c2 = oss.get_oss_client()
    assert c1 is c2
