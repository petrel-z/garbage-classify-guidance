"""配置加载（pydantic-settings）。

所有环境变量集中在这里；其他地方只允许通过 get_settings() 取，
不允许直接 os.getenv()。这样测试可以 monkeypatch 覆盖，生产可以走 .env 文件。
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """强类型配置对象。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ===== MySQL =====
    MYSQL_ROOT_PASSWORD: str
    MYSQL_DATABASE: str
    MYSQL_USER: str
    MYSQL_PASSWORD: str
    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    DATABASE_URL: str = ""  # 优先；为空时由 app.db.session 用上面 6 个字段拼出来

    # ===== Redis =====
    REDIS_URL: str

    # ===== JWT（前后台两套密钥隔离）=====
    JWT_SECRET_USER: str
    JWT_SECRET_ADMIN: str
    JWT_ACCESS_TTL: int = 3600            # 60 min
    JWT_REFRESH_TTL: int = 2592000        # 30 days

    # ===== 阿里云 OSS =====
    OSS_ACCESS_KEY_ID: str
    OSS_ACCESS_KEY_SECRET: str
    OSS_BUCKET: str
    OSS_ENDPOINT: str

    # ===== 通义千问 =====
    QWEN_API_KEY: str
    QWEN_VL_MODEL: str = "qwen-vl-plus"
    QWEN_LLM_MODEL: str = "qwen-plus"

    # ===== 日志 =====
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """单例 Settings；测试可以用 monkeypatch 改 env 后调用 get_settings.cache_clear()。"""
    return Settings()
