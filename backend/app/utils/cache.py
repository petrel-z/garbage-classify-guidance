"""Redis 缓存装饰器 + 失效工具。"""
import inspect
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

# 用属性访问而不是 from-import；这样 monkeypatch 替换 deps.get_redis 才能生效。
from app.core import deps

P = ParamSpec("P")
R = TypeVar("R")


def cached(key: str, ttl: int = 3600) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Redis 缓存装饰器。

    用法：
        @cached(key="city:{city_id}:categories", ttl=7*24*3600)
        async def get_categories(city_id: int) -> list[Category]:
            ...

    key 模板中的 {param} 会被函数参数（位置或关键字）替换。
    """
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        sig = inspect.signature(func)

        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            # 把位置参数和关键字参数合并成一个具名字典，模板里 {name} 才能匹配上
            bound = sig.bind_partial(*args, **kwargs)
            bound.apply_defaults()
            redis_key = _render_key(key, dict(bound.arguments))
            r = deps.get_redis()
            cached_value = r.get(redis_key)
            if cached_value is not None:
                return cached_value  # type: ignore[return-value]
            result = func(*args, **kwargs)
            r.set(redis_key, result, ex=ttl)
            return result
        return wrapper
    return decorator


def invalidate(*keys: str) -> int:
    """删除一个或多个 cache key，返回实际删除条数。"""
    r = deps.get_redis()
    return r.delete(*keys)


def _render_key(template: str, params: dict) -> str:
    """把 key 模板里的 {name} 用 params 替换；缺字段原样保留。"""
    try:
        return template.format(**params)
    except KeyError:
        return template
