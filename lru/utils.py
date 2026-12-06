"""
LRUCache module for bypass thread safe in LRU.
"""


class BypassThreadSafe:
    """
    Classes for bypassing thread safe
    in LRU Cache class.
    """

    def __enter__(self):
        pass

    def __exit__(self, exc_type, exc_value, exc_tb):
        pass


def generate_hash_key(*args, **kwargs) -> int:
    """
    Helper function to generate a stable integer hash key
    from the given function arguments. Otherwise, when performed
    the cache lookup, passing arguments causing inconsistency
    hashing
    """
    return hash((args, tuple(sorted(kwargs.items()))))


class _HashedKey(tuple):
    """
    Tuple subclass used as a cache key by the decorators. It compares
    by the full argument tuple (so two different argument sets never
    share an entry, even when their hashes collide) and caches its
    hash so it is computed only once per call.
    """

    def __new__(cls, items: tuple) -> "_HashedKey":
        obj = super().__new__(cls, items)
        obj._hash = hash(items)
        return obj

    def __hash__(self) -> int:  # type: ignore[override]
        return self._hash


# separates positional arguments from keyword arguments in a key,
# so that f(1, ("a", 2)) and f(1, a=2) can never produce the same key
_KWARGS_SEPARATOR = object()


def make_key(args: tuple, kwargs: dict, typed: bool = False) -> _HashedKey:
    """
    Build a cache key from the given function arguments.

    Unlike :func:`generate_hash_key`, which returns only the hash value,
    the key returned here keeps the arguments themselves, so lookups
    compare by equality and hash collisions (for example, ``hash(-1) == hash(-2)``)
    can't make two calls share a cached result. Keyword argument order does
    not affect the key.

    :param args: positional arguments of the call
    :param kwargs: keyword arguments of the call
    :param typed: when ``True``, arguments of different types are cached
        separately, so ``f(1)``, ``f(1.0)`` and ``f(True)`` are distinct entries
    """
    key: tuple = args
    if kwargs:
        sorted_items = tuple(sorted(kwargs.items()))
        key += (_KWARGS_SEPARATOR,) + sorted_items
    if typed:
        key += tuple(type(arg) for arg in args)
        if kwargs:
            key += tuple(type(value) for _, value in sorted_items)
    return _HashedKey(key)
