"""测试公共 fixtures：保证 Settings() 不缺必填字段。"""

import os


def _ensure_minimal_env() -> None:
    """为所有测试注入最小可用的 Settings（如果还没设过）。"""
    env_defaults = {
        "MYSQL_ROOT_PASSWORD": "test-root-pw",
        "MYSQL_DATABASE": "garbage_classify_test",
        "MYSQL_USER": "test-app",
        "MYSQL_PASSWORD": "test-app-pw",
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
