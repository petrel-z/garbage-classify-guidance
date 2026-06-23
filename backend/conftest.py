"""测试公共 fixtures：保证 Settings() 不缺必填字段。"""

import os


def _ensure_minimal_env() -> None:
    """为所有测试注入最小可用的 Settings（如果还没设过）。"""
    env_defaults = {
        "MYSQL_ROOT_PASSWORD": "test-root-pw",
        "MYSQL_DATABASE": "garbage_classify_test",
        "MYSQL_USER": "test-app",
        "MYSQL_PASSWORD": "test-app-pw",
        "MYSQL_HOST": "127.0.0.1",
        "MYSQL_PORT": "3306",
        "REDIS_URL": "redis://localhost:6379/15",
        "JWT_SECRET_USER": "u" * 32,
        "JWT_SECRET_ADMIN": "a" * 32,
        "OSS_ACCESS_KEY_ID": "test-akid",
        "OSS_ACCESS_KEY_SECRET": "test-aksecret",
        "OSS_BUCKET": "garbage-classify-img-test",
        "OSS_ENDPOINT": "oss-cn-shanghai.aliyuncs.com",
        "QWEN_API_KEY": "test-qwen-key",
    }
    for k, v in env_defaults.items():
        os.environ.setdefault(k, v)


_ensure_minimal_env()


# Re-export DB fixtures so they're visible to all test files (conftest_db.py
# 在 tests/ 子目录下时 pytest 只在该子目录下可见；放这里全局可见）。
from tests.conftest_db import engine, db_session  # noqa: E402, F401
