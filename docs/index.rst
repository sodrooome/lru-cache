:layout: landing
:description: In-memory LRU caching for Python, backed by a min-heap.

.. lrucache documentation master file, created by
   sphinx-quickstart on Fri Dec 25 18:43:19 2020.

.. rst-class:: lh-hero-section

LRU caching for Python, built on a heap
=======================================

.. raw:: html

   <p class="lh-eyebrow">Python 3.10+ &middot; Zero dependencies &middot; MIT</p>

   <p class="lh-lead">
     <strong>lruheap</strong> is an in-memory cache that evicts the least
     recently used entry, tracked by a min-heap priority queue. It comes with
     TTL expiry, an optional thread-safe mode and decorators for caching
     function results.
   </p>

   <div class="lh-actions">
     <a class="lh-btn lh-btn-primary" href="guides.html">Get started <span aria-hidden="true">&rarr;</span></a>
     <a class="lh-btn" href="usage.html">Usage reference</a>
     <span class="lh-install"><span>$</span><code>pip install lruheap</code></span>
   </div>

   <div class="lh-grid">
     <div class="lh-card">
       <span class="lh-card-index">01</span>
       <h3>Heap-ordered eviction</h3>
       <p>Access times live in a min-heap, so the least recently used entry is always at the root.</p>
     </div>
     <div class="lh-card">
       <span class="lh-card-index">02</span>
       <h3>TTL on every read</h3>
       <p>Entries older than the cache's time-to-live are evicted the moment they're read.</p>
     </div>
     <div class="lh-card">
       <span class="lh-card-index">03</span>
       <h3>Thread-safe mode</h3>
       <p>Pass <code>thread_safe=True</code> and every operation runs under a re-entrant lock.</p>
     </div>
     <div class="lh-card">
       <span class="lh-card-index">04</span>
       <h3>Decorators</h3>
       <p><code>@lru_cache</code> and <code>@lru_cache_time</code> cache function results with one line.</p>
     </div>
   </div>

Quick start
-----------

.. code-block:: python

    from lru.lrucache import LRUCache
    from lru.decorators import lru_cache

    cache = LRUCache(capacity=3, seconds=60)
    cache.set("user:1", {"name": "Ada"})
    cache.get("user:1")        # {'name': 'Ada'}
    "user:1" in cache          # True

    @lru_cache(capacity=32)
    def fib(n):
        return n if n < 2 else fib(n - 1) + fib(n - 2)

Explore the docs
----------------

.. raw:: html

   <div class="lh-list">
     <a class="lh-row" href="guides.html"><span class="lh-row-title">Guide</span><span class="lh-row-desc">Install the package and learn the core ideas.</span><span class="lh-row-arrow" aria-hidden="true">&rarr;</span></a>
     <a class="lh-row" href="usage.html"><span class="lh-row-title">Usage</span><span class="lh-row-desc">Every method on <code>LRUCache</code> and both decorators.</span><span class="lh-row-arrow" aria-hidden="true">&rarr;</span></a>
     <a class="lh-row" href="example.html"><span class="lh-row-title">Examples</span><span class="lh-row-desc">Integrations such as Django, step by step.</span><span class="lh-row-arrow" aria-hidden="true">&rarr;</span></a>
     <a class="lh-row" href="references.html"><span class="lh-row-title">API reference</span><span class="lh-row-desc">Generated from the docstrings in each module.</span><span class="lh-row-arrow" aria-hidden="true">&rarr;</span></a>
     <a class="lh-row" href="caveats.html"><span class="lh-row-title">Caveats</span><span class="lh-row-desc">Known limitations and when not to use it.</span><span class="lh-row-arrow" aria-hidden="true">&rarr;</span></a>
     <a class="lh-row" href="releases.html"><span class="lh-row-title">Releases</span><span class="lh-row-desc">What changed in each version.</span><span class="lh-row-arrow" aria-hidden="true">&rarr;</span></a>
   </div>

.. toctree::
    :caption: Contents
    :hidden:

    guides
    usage
    example
    references
    caveats
    miscellaneous
    roadmap
    releases
