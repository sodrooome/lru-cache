=============
Miscellaneous
=============

Why object-level caching instead of database filtering?
-------------------------------------------------------

Cache is fast. Reading data from an in-memory cache takes significantly
less time than querying a database or calling an external API. Every time
you filter or query your database, you pay the cost of:

1. Network round-trip (if the database is remote)
2. Query parsing and planning
3. Disk I/O (if data is not in the database's own buffer pool)
4. Serialisation / deserialisation

Object-level caching avoids these costs by keeping recently or frequently
accessed data in the application process's memory.

Purpose of this package
-----------------------

The primary goal of ``lruheap`` is to provide a simple, zero-dependency
way to track, insert, and evict cache entries using the LRU policy.

When the cache reaches its capacity, the **least recently used** entry is
evicted automatically. This is determined by the entry's access time,
the oldest access time is evicted first. The underlying data structure is a **min-heap** (not a "min-max heap").
Heap operations have the following complexities:

- **Insert** (``push``): O(log n)
- **Remove minimum** (``pop``): O(log n)
- **Search by key**: O(n) in the worst case
- **Update access time**: O(n) to find the element, then O(log n) to
  re-heapify
- **Remove by key**: O(n) to find the element, then O(log n) to
  re-heapify in both directions

This is different from Python's ``OrderedDict`` approach, which offers
O(1) move-to-end operations but doesn't natively support TTL expiration.
The min-heap approach gives us efficient access to the LRU element (the
minimum) and a natural structure for adding time-based eviction.

How it works
------------

Every ``set()`` and ``get()`` touches two structures: a dictionary that
holds each entry's value and last access time, and a min-heap ordered by
that access time. The root of the heap is always the least recently used
entry, so eviction never has to search for it.

Step through the example below. It runs the same heap operations as
``lru/heap.py`` on a cache with a capacity of 4 and a TTL of 10 ticks.
Use the buttons or the arrow keys.

.. raw:: html

   <div data-lru-viz tabindex="0" aria-label="Interactive walkthrough of the LRU cache">
     <noscript>Enable JavaScript to step through the walkthrough. In short:
     each write appends to the heap and sifts up, each read refreshes the
     access time and sifts down, and when the cache is full the root (the
     least recently used entry) is evicted.</noscript>
   </div>

In short:

- **Insert** appends the entry to the end of the heap and sifts it up.
- **Read** refreshes the entry's access time, which moves it away from the root.
- **Full cache**: before inserting, the root is removed and the last leaf takes
  its place, then sifts down.
- **Expired entry**: a read older than the TTL removes the entry from both
  structures and raises ``KeyError``.
