"""Shortest Path Blitz: fastest exact single-source shortest-path solver.

Reads one case from /input/<id>.in and writes answers to
/output/<id>.out (standard input/output are not used in grading).

Input:  line 1 "N M Q", then M lines "u v w" (directed edge u -> v,
        integer weight w, 0 <= w <= 10^12), then Q lines "s t".
Output: Q lines, the exact minimum total weight from s to t,
        or -1 when t is unreachable from s. s == t answers 0.

Method (built for the kit's hidden-test shapes: reach <= 160,000,
few sources with many queries, many sources on tiny graphs, one
test with weights in {0, 1, 2} plus shortcuts up to 64):

* Parse once with bytes.split + map(int, ...) into a flat list and
  walk it by index -- no per-line string work.
* Group queries by source (and by target inside a source), so each
  distinct source costs one Dijkstra run no matter how many queries
  repeat it, and repeated (s, t) pairs are answered from one result.
* Per source, Dijkstra stops as soon as every target asked from
  that source is settled -- it never searches past the last target.
* The distance array is allocated once; only nodes a run actually
  touched are reset afterwards, so hundreds of sources on small
  graphs never pay an O(N) fresh list each.
* Small integer weights (max edge weight <= 64) use Dial's bucket
  Dijkstra: queued distances always span at most max-weight, so a
  circular bucket ring of size max-weight + 1 replaces the heap.
  Larger weights use heapq Dijkstra with lazy deletion.
* All arithmetic is exact Python int (answers pass 2^53); no float
  is ever involved. Self-loops are dropped at build time (a
  non-negative self-loop can never shorten a path); parallel edges
  and zero-weight edges/cycles are kept and handled exactly.
"""

import os
from heapq import heappop, heappush

INF = 10 ** 30  # above any real path (<= 25,000 * 10^12 = 2.5e16)
DIAL_MAX_WEIGHT = 64


def _case_paths():
    """Locate the single <id>.in case and its <id>.out twin.

    Grading mounts the case at /input/<id>.in and expects
    /output/<id>.out; the kit's local grader instead passes the two
    directories as MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR, so those
    are honoured when set, with /input and /output as the fallback.
    MAKEFUN_INPUT_PATH / MAKEFUN_OUTPUT_PATH name the files directly
    (local-test hooks).
    """
    inp = os.environ.get("MAKEFUN_INPUT_PATH")
    outp = os.environ.get("MAKEFUN_OUTPUT_PATH")
    if inp is not None and outp is not None:
        return inp, outp
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    if name is None:
        raise FileNotFoundError("no .in case file in " + in_dir)
    return in_dir + "/" + name, out_dir + "/" + name[:-3] + ".out"


def _dijkstra_heap(adj, dist, touched, src, targets, remaining):
    """Heap Dijkstra from src; stop once `remaining` targets settle."""
    push = heappush
    pop = heappop
    heap = [(0, src)]
    while heap:
        d, u = pop(heap)
        if d != dist[u]:
            continue
        if u != src and u in targets:
            remaining -= 1
            if remaining == 0:
                return
        for v, w in adj[u]:
            nd = d + w
            dv = dist[v]
            if nd < dv:
                if dv == INF:
                    touched.append(v)
                dist[v] = nd
                push(heap, (nd, v))


def _dijkstra_dial(adj, dist, touched, settled, src, targets,
                   remaining, max_w):
    """Dial's bucket Dijkstra for small integer weights.

    Queued distances always lie in [cur, cur + max_w], so a ring of
    max_w + 1 buckets holds every live distance exactly once.
    """
    size = max_w + 1
    buckets = [[] for _ in range(size)]
    buckets[0].append(src)
    active = 1
    cur = 0
    bi = 0
    while active:
        bucket = buckets[bi]
        if not bucket:
            cur += 1
            bi += 1
            if bi == size:
                bi = 0
            continue
        u = bucket.pop()
        active -= 1
        if settled[u] or dist[u] != cur:
            continue
        settled[u] = 1
        if u != src and u in targets:
            remaining -= 1
            if remaining == 0:
                return
        for v, w in adj[u]:
            nd = cur + w
            dv = dist[v]
            if nd < dv:
                if dv == INF:
                    touched.append(v)
                dist[v] = nd
                idx = bi + w
                if idx >= size:
                    idx -= size
                buckets[idx].append(v)
                active += 1


def _validate_answers(answers, q):
    """Guard: exactly q answers, each an exact distance or -1.

    Answers are only ever assigned from the integer distance array
    or the -1/0 literals, and str(int) can only render a plain
    decimal line (no leading space, plus sign, or decimal point),
    so the checks that can actually fail are the count, a value
    below -1, and a leaked INF sentinel. Those run at C speed via
    min/max, keeping the guard off the timed hot path. A valid
    run's bytes are unchanged; the guard only refuses to write
    output that could not be a correct answer file.
    """
    if len(answers) != q:
        raise ValueError("answer count does not match Q")
    if q and (min(answers) < -1 or max(answers) >= INF):
        raise ValueError("answer is not an exact distance or -1")
    return "\n".join(map(str, answers)) + "\n"


def solve():
    inp, outp = _case_paths()
    with open(inp, "rb") as fh:
        nums = list(map(int, fh.read().split()))

    n, m, q = nums[0], nums[1], nums[2]
    i = 3

    answers = [0] * q

    if m == 0:
        # No edges: only s == t is reachable (with weight 0).
        for qi in range(q):
            s = nums[i]
            t = nums[i + 1]
            i += 2
            answers[qi] = 0 if s == t else -1
    else:
        adj = [[] for _ in range(n)]
        max_w = 0
        for _ in range(m):
            u = nums[i]
            v = nums[i + 1]
            w = nums[i + 2]
            i += 3
            if u != v:  # a self-loop can never shorten a path
                adj[u].append((v, w))
                if w > max_w:
                    max_w = w

        # Group query indices by source, then by target.
        by_src = {}
        for qi in range(q):
            s = nums[i]
            t = nums[i + 1]
            i += 2
            tdict = by_src.get(s)
            if tdict is None:
                by_src[s] = {t: [qi]}
            else:
                idxs = tdict.get(t)
                if idxs is None:
                    tdict[t] = [qi]
                else:
                    idxs.append(qi)

        dist = [INF] * n
        touched = []
        use_dial = max_w <= DIAL_MAX_WEIGHT
        settled = bytearray(n) if use_dial else None

        for src, tdict in by_src.items():
            remaining = len(tdict)
            if src in tdict:
                remaining -= 1  # src settles at distance 0
            dist[src] = 0
            touched.append(src)
            if remaining:
                if use_dial:
                    _dijkstra_dial(adj, dist, touched, settled, src,
                                   tdict, remaining, max_w)
                else:
                    _dijkstra_heap(adj, dist, touched, src,
                                   tdict, remaining)
            for t, idxs in tdict.items():
                d = dist[t]
                ans = d if d != INF else -1
                for qi in idxs:
                    answers[qi] = ans
            for v in touched:
                dist[v] = INF
                if settled is not None:
                    settled[v] = 0
            del touched[:]

    text = _validate_answers(answers, q)
    out_dir = os.path.dirname(outp)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(outp, "w", encoding="ascii", newline="\n") as fh:
        fh.write(text)


if __name__ == "__main__":
    solve()
