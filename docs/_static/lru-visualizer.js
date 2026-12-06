/*
 * Step-through visualizer for the "How it works" section.
 *
 * It replays a short script of cache operations with the same algorithm
 * as lru/heap.py and lru/lrucache.py: a min-heap of (key, access_time)
 * whose root is always the least recently used entry, plus a dict of
 * key -> (value, access_time). Access times are shown as logical ticks.
 */
(function () {
  "use strict";

  var CAPACITY = 4;
  var TTL = 10;

  var SCRIPT = [
    { t: 1, op: "set", key: "A" },
    { t: 2, op: "set", key: "B" },
    { t: 3, op: "set", key: "C" },
    { t: 4, op: "set", key: "D" },
    { t: 5, op: "get", key: "A" },
    { t: 6, op: "set", key: "E" },
    { t: 7, op: "get", key: "C" },
    { t: 8, op: "set", key: "F" },
    { t: 16, op: "get", key: "A" },
    { t: 17, op: "get", key: "F" },
  ];

  /* ---------- heap, mirroring lru/heap.py ---------- */

  function siftUp(heap, i) {
    while (i > 0) {
      var p = Math.floor((i - 1) / 2);
      if (heap[p].time <= heap[i].time) return;
      swap(heap, p, i);
      i = p;
    }
  }

  function siftDown(heap, i) {
    for (;;) {
      var l = 2 * i + 1, r = 2 * i + 2, n = heap.length;
      if (l >= n) return;
      var child = l;
      if (r < n && heap[r].time < heap[l].time) child = r;
      if (heap[child].time >= heap[i].time) return;
      swap(heap, child, i);
      i = child;
    }
  }

  function swap(heap, a, b) {
    var tmp = heap[a];
    heap[a] = heap[b];
    heap[b] = tmp;
  }

  function indexOf(heap, key) {
    for (var i = 0; i < heap.length; i++) if (heap[i].key === key) return i;
    return -1;
  }

  function removeRoot(heap) {
    swap(heap, 0, heap.length - 1);
    var min = heap.pop();
    if (heap.length) siftDown(heap, 0);
    return min;
  }

  function removeKey(heap, key) {
    var i = indexOf(heap, key);
    var last = heap.pop();
    if (i === heap.length) return;
    heap[i] = last;
    siftDown(heap, i);
    siftUp(heap, i);
  }

  /* ---------- replay the script into frames ---------- */

  function buildFrames() {
    var heap = [];
    var dict = []; // [{key, value, time}] in Python dict insertion order
    var frames = [{
      t: 0, heap: [], dict: [], focus: null, evicted: null, tone: null,
      code: "cache = LRUCache(capacity=4, seconds=10)",
      text: "An empty cache. The heap keeps entries ordered by last access time, so the root is always the least recently used entry.",
    }];

    function entry(key) {
      for (var i = 0; i < dict.length; i++) if (dict[i].key === key) return dict[i];
      return null;
    }

    function dropEntry(key) {
      dict = dict.filter(function (e) { return e.key !== key; });
    }

    SCRIPT.forEach(function (step) {
      var key = step.key, t = step.t;
      var frame = { t: t, focus: key, evicted: null, tone: "touch" };

      if (step.op === "set") {
        frame.code = 'cache.set("' + key + '", "' + key.toLowerCase() + '")';
        if (dict.length >= CAPACITY) {
          var lru = removeRoot(heap).key;
          dropEntry(lru);
          frame.evicted = lru;
          frame.text = "The cache is full, so the root, " + lru +
            ", is evicted first: it has the oldest access time. " + key +
            " is then appended and sifted up into place.";
        } else {
          frame.text = key + " is appended to the end of the heap and sifted up while its access time is smaller than its parent's.";
        }
        heap.push({ key: key, time: t });
        siftUp(heap, heap.length - 1);
        dict.push({ key: key, value: key.toLowerCase(), time: t });
      } else {
        frame.code = 'cache.get("' + key + '")';
        var e = entry(key);
        if (t - e.time > TTL) {
          removeKey(heap, key);
          dropEntry(key);
          frame.evicted = key;
          frame.focus = null;
          frame.tone = "expire";
          frame.text = "Time has passed. " + key + " was last read at t=" + e.time +
            ", " + (t - e.time) + " ticks ago, which is longer than the TTL of " + TTL +
            ". The read evicts it and raises KeyError.";
        } else {
          e.time = t;
          heap[indexOf(heap, key)].time = t;
          siftDown(heap, indexOf(heap, key));
          frame.text = "Reading " + key + " refreshes its access time to t=" + t +
            ", so it sifts down away from the root. " +
            (heap.length ? heap[0].key + " is now the least recently used entry." : "");
        }
      }

      frame.heap = heap.map(function (n) { return { key: n.key, time: n.time }; });
      frame.dict = dict.map(function (d) { return { key: d.key, value: d.value, time: d.time }; });
      frames.push(frame);
    });

    return frames;
  }

  /* ---------- rendering ---------- */

  var SVG_NS = "http://www.w3.org/2000/svg";
  var W = 420, LEVEL_H = 70, TOP = 50, R = 22;

  function position(i) {
    var level = Math.floor(Math.log2(i + 1));
    var first = Math.pow(2, level) - 1;
    var slots = Math.pow(2, level);
    return { x: ((i - first + 0.5) / slots) * W, y: TOP + level * LEVEL_H };
  }

  function el(name, attrs, ns) {
    var node = ns ? document.createElementNS(SVG_NS, name) : document.createElement(name);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") node.textContent = attrs[k];
      else node.setAttribute(k, attrs[k]);
    });
    return node;
  }

  function mount(root) {
    var frames = buildFrames();
    var index = 0;
    var timer = null;
    var nodes = {}; // key -> <g>

    root.innerHTML = "";
    root.classList.add("lh-viz");

    var head = el("div", { class: "lh-viz-head" });
    var meta = el("span", { class: "lh-viz-meta", text: "capacity " + CAPACITY + " · ttl " + TTL + " ticks" });
    var clock = el("span", { class: "lh-viz-clock" });
    head.append(meta, clock);

    var stage = el("div", { class: "lh-viz-stage" });

    var treeWrap = el("figure", { class: "lh-viz-panel" });
    var treeLabel = el("figcaption", { class: "lh-viz-label", text: "Min-heap · cache.cache.heap" });
    var svg = el("svg", { viewBox: "0 0 " + W + " 220", role: "img", "aria-label": "Min-heap of cache entries" }, true);
    var edges = el("g", { class: "lh-viz-edges" }, true);
    var layer = el("g", {}, true);
    var rootPos = position(0);
    var marker = el("text", { class: "lh-viz-marker", x: rootPos.x, y: rootPos.y - R - 8, text: "LRU \u00b7 NEXT TO EVICT" }, true);
    var placeholder = el("text", { class: "lh-viz-placeholder", x: W / 2, y: 110, text: "empty" }, true);
    svg.append(edges, marker, placeholder, layer);
    treeWrap.append(treeLabel, svg);

    var dictWrap = el("figure", { class: "lh-viz-panel" });
    var dictLabel = el("figcaption", { class: "lh-viz-label", text: "Entries · cache._cache_dict" });
    var table = el("table", { class: "lh-viz-table" });
    table.innerHTML = "<thead><tr><th>key</th><th>value</th><th>last access</th></tr></thead>";
    var tbody = el("tbody");
    table.append(tbody);
    dictWrap.append(dictLabel, table);

    stage.append(treeWrap, dictWrap);

    var caption = el("div", { class: "lh-viz-caption", "aria-live": "polite" });
    var code = el("code", { class: "lh-viz-code" });
    var text = el("p", { class: "lh-viz-text" });
    caption.append(code, text);

    var controls = el("div", { class: "lh-viz-controls" });
    var prev = el("button", { type: "button", class: "lh-viz-btn", "aria-label": "Previous step", text: "← Prev" });
    var play = el("button", { type: "button", class: "lh-viz-btn lh-viz-btn-primary", text: "Play" });
    var next = el("button", { type: "button", class: "lh-viz-btn", "aria-label": "Next step", text: "Next →" });
    var counter = el("span", { class: "lh-viz-counter" });
    var progress = el("div", { class: "lh-viz-progress" });
    var bar = el("span");
    progress.append(bar);
    controls.append(prev, play, next, counter);

    root.append(head, stage, caption, controls, progress);

    function drawTree(frame) {
      edges.innerHTML = "";
      marker.style.opacity = frame.heap.length ? 1 : 0;
      placeholder.style.display = frame.heap.length ? "none" : "";
      frame.heap.forEach(function (_, i) {
        if (i === 0) return;
        var a = position(Math.floor((i - 1) / 2)), b = position(i);
        edges.append(el("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y }, true));
      });

      var seen = {};
      frame.heap.forEach(function (n, i) {
        seen[n.key] = true;
        var p = position(i);
        var g = nodes[n.key];
        if (!g) {
          g = el("g", { class: "lh-viz-node is-entering" }, true);
          g.append(
            el("circle", { r: R }, true),
            el("text", { class: "lh-viz-key", y: 1 }, true),
            el("text", { class: "lh-viz-time", y: R + 15 }, true)
          );
          layer.append(g);
          nodes[n.key] = g;
          g.style.transform = "translate(" + p.x + "px," + p.y + "px)";
          requestAnimationFrame(function () { g.classList.remove("is-entering"); });
        }
        g.classList.remove("is-leaving", "is-expired");
        g.style.transform = "translate(" + p.x + "px," + p.y + "px)";
        g.querySelector(".lh-viz-key").textContent = n.key;
        g.querySelector(".lh-viz-time").textContent = "t=" + n.time;
        g.classList.toggle("is-root", i === 0);
        g.classList.toggle("is-focus", n.key === frame.focus);
      });

      Object.keys(nodes).forEach(function (key) {
        if (seen[key]) return;
        var g = nodes[key];
        delete nodes[key];
        g.classList.add("is-leaving");
        if (frame.tone === "expire") g.classList.add("is-expired");
        setTimeout(function () { g.remove(); }, 600);
      });
    }

    function drawTable(frame) {
      tbody.innerHTML = "";
      if (!frame.dict.length) {
        tbody.innerHTML = '<tr class="lh-viz-empty"><td colspan="3">empty</td></tr>';
        return;
      }
      frame.dict.forEach(function (d) {
        var tr = el("tr");
        if (d.key === frame.focus) tr.className = "is-focus";
        tr.append(
          el("td", { text: d.key }),
          el("td", { text: '"' + d.value + '"' }),
          el("td", { text: "t=" + d.time })
        );
        tbody.append(tr);
      });
    }

    function render() {
      var frame = frames[index];
      drawTree(frame);
      drawTable(frame);
      clock.textContent = "t = " + frame.t;
      code.textContent = frame.code;
      text.textContent = frame.text;
      caption.classList.toggle("is-expire", frame.tone === "expire");
      counter.textContent = (index + 1) + " / " + frames.length;
      bar.style.width = ((index / (frames.length - 1)) * 100) + "%";
      prev.disabled = index === 0;
      next.disabled = index === frames.length - 1;
      if (index === frames.length - 1) stop();
    }

    function go(i) {
      index = Math.max(0, Math.min(frames.length - 1, i));
      render();
    }

    function stop() {
      clearInterval(timer);
      timer = null;
      play.textContent = index === frames.length - 1 ? "Replay" : "Play";
    }

    function start() {
      if (index === frames.length - 1) go(0);
      play.textContent = "Pause";
      timer = setInterval(function () { go(index + 1); }, 2600);
    }

    prev.addEventListener("click", function () { stop(); go(index - 1); });
    next.addEventListener("click", function () { stop(); go(index + 1); });
    play.addEventListener("click", function () { timer ? stop() : start(); });
    root.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") { stop(); go(index + 1); }
      if (e.key === "ArrowLeft") { stop(); go(index - 1); }
    });

    render();
  }

  function init() {
    document.querySelectorAll("[data-lru-viz]").forEach(mount);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
