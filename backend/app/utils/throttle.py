"""Redis 限流（token bucket 简化版）。

用法：
    ok, remaining = check_rate_limit(
        key=f"user:{user_id}:recognize",
        limit=10,
        window_seconds=60,
    )
    if not ok:
        raise RateLimitError()

策略：固定窗口。key 形如 `ratelimit:{action_key}`。
"""
# 用属性访问而不是 from-import；这样 monkeypatch 替换 deps.get_redis 才能生效。
from app.core import deps


def check_rate_limit(
    action_key: str,
    *,
    limit: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """原子地"递增+读+置 TTL"。

    返回 (是否允许, 剩余配额)。
    - ok=True：还在配额内
    - ok=False：已达上限
    """
    r = deps.get_redis()
    redis_key = f"ratelimit:{action_key}"
    pipe = r.pipeline()
    pipe.incr(redis_key)
    pipe.expire(redis_key, window_seconds, nx=True)  # 仅首次设 TTL
    pipe.get(redis_key)
    results = pipe.execute()
    current = int(results[2] or 0)

    if current > limit:
        return False, 0
    return True, limit - current
