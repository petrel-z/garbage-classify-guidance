"""配置加载测试：验证 Settings 能从 .env 读到所有字段、字段缺失会报错。"""

import pytest


def test_settings_loads_from_env(monkeypatch):
    """所有字段都通过环境变量注入时，Settings 实例化成功。"""
    monkeypatch.setenv("MYSQL_ROOT_PASSWORD", "root")
    monkeypatch.setenv("MYSQL_DATABASE", "garbage_classify")
    monkeypatch.setenv("MYSQL_USER", "app")
    monkeypatch.setenv("MYSQL_PASSWORD", "app")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_USER", "user-secret-32-chars-minimum-aaaa")
    monkeypatch.setenv("JWT_SECRET_ADMIN", "admin-secret-32-chars-minimum-bbb")
    monkeypatch.setenv("OSS_ACCESS_KEY_ID", "akid")
    monkeypatch.setenv("OSS_ACCESS_KEY_SECRET", "aksecret")
    monkeypatch.setenv("OSS_BUCKET", "garbage-classify-img")
    monkeypatch.setenv("OSS_ENDPOINT", "oss-cn-shanghai.aliyuncs.com")
    monkeypatch.setenv("QWEN_API_KEY", "qwen-key")

    from app.core.config import get_settings

    get_settings.cache_clear()
    s = get_settings()

    assert s.MYSQL_ROOT_PASSWORD == "root"
    assert s.MYSQL_DATABASE == "garbage_classify"
    assert s.REDIS_URL == "redis://localhost:6379/0"
    assert s.JWT_SECRET_USER.startswith("user-secret")
    assert s.JWT_SECRET_ADMIN.startswith("admin-secret")
    assert s.JWT_ACCESS_TTL == 3600           # 默认值
    assert s.JWT_REFRESH_TTL == 2592000        # 默认值
    assert s.OSS_BUCKET == "garbage-classify-img"
    assert s.QWEN_VL_MODEL == "qwen-vl-plus"   # 默认值
    assert s.QWEN_LLM_MODEL == "qwen-plus"     # 默认值
    assert s.LOG_LEVEL == "INFO"               # 默认值


def test_settings_cached(monkeypatch):
    """get_settings() 返回单例（lru_cache）。"""
    monkeypatch.setenv("MYSQL_ROOT_PASSWORD", "root")
    monkeypatch.setenv("MYSQL_DATABASE", "garbage_classify")
    monkeypatch.setenv("MYSQL_USER", "app")
    monkeypatch.setenv("MYSQL_PASSWORD", "app")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_USER", "u" * 32)
    monkeypatch.setenv("JWT_SECRET_ADMIN", "a" * 32)
    monkeypatch.setenv("OSS_ACCESS_KEY_ID", "akid")
    monkeypatch.setenv("OSS_ACCESS_KEY_SECRET", "aksecret")
    monkeypatch.setenv("OSS_BUCKET", "garbage-classify-img")
    monkeypatch.setenv("OSS_ENDPOINT", "oss-cn-shanghai.aliyuncs.com")
    monkeypatch.setenv("QWEN_API_KEY", "qwen-key")

    from app.core.config import get_settings

    get_settings.cache_clear()
    assert get_settings() is get_settings()


def test_settings_missing_required_field(monkeypatch):
    """JWT_SECRET_USER 缺失时应该抛 ValidationError。"""
    monkeypatch.delenv("JWT_SECRET_USER", raising=False)
    monkeypatch.setenv("JWT_SECRET_ADMIN", "a" * 32)

    from pydantic import ValidationError
    from app.core.config import Settings

    # 重新构造 Settings；用 _env_file=None 禁用 .env 加载（避免 backend/.env 偷偷补齐字段）
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]  # noqa: B017
