"""Regression tests for the bugs fixed in v1.3.2"""

import sys
import threading
import unittest
import warnings
from unittest.mock import patch

import lru.decorators as decorators
from lru.decorators import lru_cache, lru_cache_time
from lru.lrucache import LRUCache
from lru.utils import make_key


class TestDecoratorExpiredEntryRecomputes(unittest.TestCase):
    """Bug 1: an expired entry used to make the decorated function raise
    `KeyError` instead of calling the wrapped function again."""

    def test_lru_cache_recomputes_after_entry_ttl_expires(self):
        call_count = {"value": 0}

        with patch("lru.lrucache.time") as mock_time:
            mock_time.perf_counter.return_value = 1000.0

            @lru_cache(capacity=4, seconds=1)
            def square(x):
                call_count["value"] += 1
                return x * x

            self.assertEqual(square(3), 9)
            self.assertEqual(call_count["value"], 1)

            # past the per-entry TTL: must recompute, not raise
            mock_time.perf_counter.return_value = 1002.0
            self.assertEqual(square(3), 9)
            self.assertEqual(call_count["value"], 2)

            # and the fresh value is cached again
            self.assertEqual(square(3), 9)
            self.assertEqual(call_count["value"], 2)

    def test_lru_cache_time_recomputes_after_entry_ttl_expires(self):
        call_count = {"value": 0}

        # entry TTL expires (per-entry clock) while the decorator's
        # whole-cache window (monotonic clock) has not elapsed yet
        with patch("lru.lrucache.time") as mock_cache_time, patch(
            "lru.decorators.time"
        ) as mock_decorator_time:
            mock_cache_time.perf_counter.return_value = 1000.0
            mock_decorator_time.monotonic.return_value = 0.0

            @lru_cache_time(capacity=4, seconds=5)
            def double(x):
                call_count["value"] += 1
                return x * 2

            self.assertEqual(double(4), 8)
            mock_cache_time.perf_counter.return_value = 1006.0
            self.assertEqual(double(4), 8)
            self.assertEqual(call_count["value"], 2)

    def test_exceptions_from_wrapped_function_still_propagate(self):
        @lru_cache(capacity=4)
        def lookup(key):
            return {}[key]

        with self.assertRaises(KeyError):
            lookup("missing")


class TestDecoratorKeyCollisions(unittest.TestCase):
    """Bug 2: the decorators used the bare `hash()` of the arguments as
    the cache key, so arguments with colliding hashes shared an entry."""

    @unittest.skipUnless(
        sys.implementation.name == "cpython", "hash(-1) == hash(-2) is CPython-specific"
    )
    def test_colliding_hashes_do_not_share_an_entry(self):
        self.assertEqual(hash((-1,)), hash((-2,)))  # precondition of the bug

        @lru_cache(capacity=4)
        def ident(x):
            return x

        self.assertEqual(ident(-1), -1)
        self.assertEqual(ident(-2), -2)

    def test_lru_cache_time_colliding_hashes_do_not_share_an_entry(self):
        @lru_cache_time(capacity=4, seconds=60)
        def ident(x):
            return x

        self.assertEqual(ident(-1), -1)
        self.assertEqual(ident(-2), -2)

    def test_positional_tuple_does_not_collide_with_kwargs(self):
        @lru_cache(capacity=4)
        def describe(*args, **kwargs):
            return (args, kwargs)

        self.assertEqual(describe(("a", 1)), ((("a", 1),), {}))
        self.assertEqual(describe(a=1), ((), {"a": 1}))

    def test_typed_false_matches_functools_semantics(self):
        @lru_cache(capacity=4)
        def ident(x):
            return x

        # equal values share an entry, as with functools.lru_cache
        self.assertEqual(ident(1), 1)
        self.assertIs(type(ident(True)), int)

    def test_typed_true_caches_types_separately(self):
        @lru_cache(capacity=4, typed=True)
        def ident(x):
            return x

        self.assertIs(type(ident(1)), int)
        self.assertIs(type(ident(True)), bool)
        self.assertIs(type(ident(1.0)), float)

    def test_lru_cache_time_accepts_typed(self):
        @lru_cache_time(capacity=4, seconds=60, typed=True)
        def ident(x):
            return x

        self.assertIs(type(ident(1)), int)
        self.assertIs(type(ident(True)), bool)

    def test_make_key_equality_and_hash(self):
        k1 = make_key((1, 2), {"b": 2, "a": 1})
        k2 = make_key((1, 2), {"a": 1, "b": 2})
        self.assertEqual(k1, k2)
        self.assertEqual(hash(k1), hash(k2))
        self.assertNotEqual(make_key((-1,), {}), make_key((-2,), {}))
        self.assertNotEqual(make_key((1,), {}, typed=True), make_key((True,), {}, typed=True))
        self.assertNotEqual(
            make_key((), {"a": 1}, typed=True), make_key((), {"a": 1.0}, typed=True)
        )


class TestNoSpuriousDeprecationWarnings(unittest.TestCase):
    """Bug 3: `set()` and the decorators called the deprecated `get_cache()`,
    emitting a warning on every call; the warning was a plain `UserWarning`."""

    def test_set_and_get_emit_no_warnings(self):
        cache = LRUCache(capacity=2)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            cache.set(1, "a")
            cache.set(1, "b")  # update path
            cache.set(2, "c")
            cache.set(3, "d")  # eviction path
            cache.get(3)
        self.assertEqual(caught, [])

    def test_decorators_emit_no_warnings(self):
        @lru_cache(capacity=2)
        def foo(x):
            return x

        @lru_cache_time(capacity=2, seconds=60)
        def bar(x):
            return x

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            for x in (1, 1, 2, 3, 1):
                foo(x)
                bar(x)
        self.assertEqual(caught, [])

    def test_get_cache_warning_is_deprecation_pointing_at_caller(self):
        cache = LRUCache(capacity=2)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            cache.get_cache(1)
        self.assertEqual(len(caught), 1)
        self.assertIs(caught[0].category, DeprecationWarning)
        self.assertEqual(caught[0].filename, __file__)


class TestZeroCapacity(unittest.TestCase):
    """Bug 4: `set()` on a zero-capacity cache raised `IndexError`."""

    def test_set_on_zero_capacity_is_a_no_op(self):
        cache = LRUCache(capacity=0)
        cache.set(1, "a")
        self.assertEqual(len(cache), 0)
        self.assertNotIn(1, cache)
        self.assertTrue(cache.is_empty())
        with self.assertRaises(KeyError):
            cache.get(1)

    def test_zero_capacity_decorator_never_caches(self):
        call_count = {"value": 0}

        @lru_cache(capacity=0)
        def foo(x):
            call_count["value"] += 1
            return x

        self.assertEqual(foo(1), 1)
        self.assertEqual(foo(1), 1)
        self.assertEqual(call_count["value"], 2)


class TestLruCacheTimeClock(unittest.TestCase):
    """Bug 5: `lru_cache_time` used the deprecated `datetime.utcnow()`."""

    def test_decorators_module_no_longer_uses_datetime(self):
        self.assertFalse(hasattr(decorators, "datetime"))

    def test_lru_cache_time_emits_no_deprecation_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)

            @lru_cache_time(capacity=2, seconds=60)
            def foo(x):
                return x

            self.assertEqual(foo(1), 1)

    def test_window_clears_cache_using_monotonic_clock(self):
        call_count = {"value": 0}

        with patch("lru.decorators.time") as mock_time:
            mock_time.monotonic.return_value = 50.0

            @lru_cache_time(capacity=2, seconds=10)
            def foo(x):
                call_count["value"] += 1
                return x

            foo(1)
            mock_time.monotonic.return_value = 59.0
            foo(1)
            self.assertEqual(call_count["value"], 1)

            mock_time.monotonic.return_value = 61.0
            foo(1)
            self.assertEqual(call_count["value"], 2)


class _EvictingOnCheckCache(LRUCache):
    """Simulates another thread evicting the entry right after an existence
    check, i.e. between the old decorator's `get_cache()` and `get()` calls."""

    def get_cache(self, key):
        found = super().get_cache(key)
        self.clear_cache_key(key)
        return found

    def __contains__(self, key):
        found = super().__contains__(key)
        self.clear_cache_key(key)
        return found


class TestDecoratorCheckThenGetRace(unittest.TestCase):
    """Bug 6: the decorators checked for a key and then read it in two
    separate locked steps, so the entry could vanish in between."""

    def test_entry_vanishing_after_check_does_not_raise(self):
        with patch("lru.decorators.LRUCache", _EvictingOnCheckCache):

            @lru_cache(capacity=4)
            def foo(x):
                return x * 3

            @lru_cache_time(capacity=4, seconds=60)
            def bar(x):
                return x * 3

            for fn in (foo, bar):
                self.assertEqual(fn(2), 6)
                self.assertEqual(fn(2), 6)  # cache hit path

    def test_concurrent_calls_with_eviction_are_consistent(self):
        @lru_cache(capacity=2, thread_safe=True)
        def triple(x):
            return x * 3

        errors = []

        def worker(offset):
            try:
                for i in range(500):
                    x = (i + offset) % 5
                    if triple(x) != x * 3:
                        errors.append(f"wrong value for {x}")
            except Exception as exc:  # pragma: no cover - failure path
                errors.append(repr(exc))

        threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
