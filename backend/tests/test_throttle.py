"""限流测试（用 fakeredis 桩）：N 次内通过，第 N+1 次拒绝。"""

import pytest


@pytest.fixture
def fake_redis(monkeypatch):
    import fakeredis
    fake = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("app.core.deps.get_redis", lambda: fake)
    return fake


def test_under_limit_passes(fake_redis):
    """3 次请求在 limit=5 窗口内，全部通过。"""
    from app.utils.throttle import check_rate_limit

    for _ in range(3):
        ok, remaining = check_rate_limit("user:1:recognize", limit=5, window_seconds=60)
        assert ok is True
    assert fake_redis.get("ratelimit:user:1:recognize") == "3"


def test_over_limit_rejects(fake_redis):
    """达到 limit 后，下一次直接拒绝。"""
    from app.utils.throttle import check_rate_limit

    for _ in range(5):
        check_rate_limit("ip:1.2.3.4:login", limit=5, window_seconds=60)
    ok, remaining = check_rate_limit("ip:1.2.3.4:login", limit=5, window_seconds=60)

    assert ok is False
    assert remaining == 0


def test_separate_keys_are_independent(fake_redis):
    """不同 key 限流互不影响。"""
    from app.utils.throttle import check_rate_limit

    for _ in range(5):
        check_rate_limit("user:1:recognize", limit=5, window_seconds=60)

    # 另一个用户不受影响
    ok, _ = check_rate_limit("user:2:recognize", limit=5, window_seconds=60)
    assert ok is True
