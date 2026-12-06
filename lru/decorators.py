"""
LRUCache module for Decorators
"""

import functools
import time
from lru.lrucache import LRUCache
from typing import Any
from lru.utils import make_key


def lru_cache(capacity: int = 128, typed: bool = False, **kwargs) -> Any:
    """
    Decorators for LRUCache classes. Given the
    capacity of cache based on LRUCache classes

    :param capacity (int): maximum number of entries to store in the cache queue
    :param typed (bool): when ``True``, arguments of different types are cached
        separately, so ``foo(1)`` and ``foo(True)`` are distinct entries
    :param kwargs: additional keywords argument passed to the LRUCache

    Example: ::

        @lru_cache(capacity=3)
        def foo(x):
            pass

    """

    def wrapper(func):
        cache = LRUCache(capacity=capacity, **kwargs)

        @functools.wraps(func)
        def wrapped(*args, **kwargs):
            key = make_key(args, kwargs, typed)

            # fixed at v1.3.2: a single `get()` both checks and reads the
            # entry under one lock acquisition. A missing or expired entry
            # raises `KeyError`, which is treated as a cache miss instead of
            # being leaked to the caller
            try:
                return cache.get(key)
            except KeyError:
                pass

            result = func(*args, **kwargs)
            cache.set(key, result)
            return result

        return wrapped

    return wrapper


def lru_cache_time(
    capacity: int = 128, seconds: int = 60 * 15, typed: bool = False, **kwargs
) -> Any:
    """
    Decorator that wraps a function with an LRUCache instance and a time-based
    expiry. The entire cache is cleared automatically once the TTL has elapsed,
    and the expiration window time resets from that point

    :param capacity (int): maximum number of entries to store in the cache queue
    :param seconds (int): cache TTL in seconds before cache clear is being triggered
    :param typed (bool): when ``True``, arguments of different types are cached
        separately, so ``foo(1)`` and ``foo(True)`` are distinct entries
    :param kwargs: additional keywords argument passed to the LRUCache

    Returns:
        Callabe: a decorator that wraps the target with time-based caching

    Example ::

        @lru_cache_time(capacity=3, seconds=180)
        def foo(x):
            return x * 2
    """

    def wrapper(func):
        # fixed at v1.3.2: use a monotonic clock instead of the deprecated
        # `datetime.utcnow()`, which also jumps with system clock changes
        next_update_time = time.monotonic() + seconds
        cached = LRUCache(capacity=capacity, seconds=seconds, **kwargs)

        @functools.wraps(func)
        def wrapped(*args, **kwargs):
            # using nonlocal for defined
            # variable inside nested function
            nonlocal next_update_time

            # evaluated fresh on every call so the window actually advances
            now_time = time.monotonic()
            if now_time > next_update_time:
                cached.clear_all()
                next_update_time = now_time + seconds

            key = make_key(args, kwargs, typed)

            try:
                return cached.get(key)
            except KeyError:
                pass

            result = func(*args, **kwargs)
            cached.set(key, result)

            return result

        return wrapped

    return wrapper
