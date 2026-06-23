"""Redis 缓存 + 装饰器测试（用 fakeredis 桩，不连真实 Redis）。"""

import pytest


@pytest.fixture
def fake_redis(monkeypatch):
    """把 deps.get_redis() 替换成 fakeredis。"""
    import fakeredis
    fake = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr("app.core.deps.get_redis", lambda: fake)
    return fake


def test_cached_decorator_stores_and_returns(fake_redis):
    """@cached 首次调用走函数，二次走缓存。"""
    from app.utils.cache import cached

    calls = {"n": 0}

    @cached(key="greet:{name}", ttl=60)
    def greet(name: str) -> str:
        calls["n"] += 1
        return f"hello {name}"

    assert greet("alice") == "hello alice"
    assert greet("alice") == "hello alice"
    assert greet("bob") == "hello bob"
    assert calls["n"] == 2  # alice 走 1 次 + bob 走 1 次


def test_cached_key_format_with_kwargs(fake_redis):
    """key 模板里的 {name} 会被 kwargs 替换。"""
    from app.utils.cache import cached

    @cached(key="city:{city_id}:hot", ttl=60)
    def hot_items(city_id: int) -> str:
        return f"hot for {city_id}"

    assert hot_items(city_id=2) == "hot for 2"
    assert fake_redis.get("city:2:hot") == "hot for 2"


def test_invalidate(fake_redis):
    """invalidate(key) 删除指定 key。"""
    from app.utils.cache import cached, invalidate

    @cached(key="x:{n}", ttl=60)
    def f(n: int) -> int:
        return n * 10

    assert f(3) == 30
    assert fake_redis.get("x:3") == "30"
    invalidate("x:3")
    assert fake_redis.get("x:3") is None
