#!/usr/bin/env python3
"""Shortest Path Blitz: exact shortest-path answers for many queries.

Reads one case from <input-dir>/<id>.in and writes one answer per query
to <output-dir>/<id>.out. Input/output dirs default to /input and /output
(overridable with MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR for local tests).

Method: Dijkstra once per distinct query source, stopping as soon as
every target asked from that source is settled. Queries are grouped by
source so each source is searched once; s == t answers 0 without any
search. Fast byte parsing, adjacency as lists of (neighbour, weight),
and a version-stamped distance array so no fresh N-sized list is
allocated per source.

Two search engines, picked by the largest edge weight in the case:
- weights up to 64: Dial's algorithm with a circular bucket queue of
  max_w + 1 slots. Every distance ever queued lies within [smallest
  queued distance, smallest + max_w], because a queued node got its
  distance by relaxing an edge out of a node extracted no later than
  the current one, so a bucket's slot is (distance mod max_w + 1) and
  no heap is needed; relaxing an edge is a list append. This is the
  fast path for the many-ties cases (weights 0, 1, 2 with a few heavier
  shortcuts), where a binary heap spends most of its time on pushes
  and pops. A bucket slot is only drained when the scan reaches that
  distance, and an entry is never drained early: it is inserted while
  scanning distance d with value d + w, w <= max_w < max_w + 1 slots,
  so the first later scan of its slot is at exactly its distance.
- heavier weights: Dijkstra over a binary heap (heapq, exact ints).
"""

import os
from heapq import heappop, heappush


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

    in_name = None
    for name in os.listdir(input_dir):
        if name.endswith(".in"):
            in_name = name
            break
    if in_name is None:
        return
    case_id = in_name[:-3]

    with open(os.path.join(input_dir, in_name), "rb") as f:
        data = f.read()

    nums = list(map(int, data.split()))
    n = nums[0]
    m = nums[1]
    q = nums[2]

    adj = [[] for _ in range(n)]
    max_w = 0
    i = 3
    for _ in range(m):
        u = nums[i]
        v = nums[i + 1]
        w = nums[i + 2]
        i += 3
        if w > max_w:
            max_w = w
        adj[u].append((v, w))

    # Group queries by source; answers filled in input order.
    answers = [-1] * q
    # source -> {target: [query indices]} for targets != source
    by_source = {}
    for qi in range(q):
        s = nums[i]
        t = nums[i + 1]
        i += 2
        if s == t:
            answers[qi] = 0
        else:
            targets = by_source.get(s)
            if targets is None:
                by_source[s] = {t: [qi]}
            else:
                lst = targets.get(t)
                if lst is None:
                    targets[t] = [qi]
                else:
                    lst.append(qi)

    dist = [0] * n
    seen = [0] * n
    token = 0

    if max_w <= 64:
        # Dial's algorithm, circular buckets of max_w + 1 slots.
        mod = max_w + 1
        for s, targets in by_source.items():
            token += 1
            dist[s] = 0
            seen[s] = token
            buckets = [[] for _ in range(mod)]
            buckets[0].append(s)
            queued = 1
            remaining = len(targets)
            cur = 0
            while remaining and queued:
                b = buckets[cur % mod]
                while b:
                    u = b.pop()
                    queued -= 1
                    if seen[u] != token or dist[u] != cur:
                        continue
                    lst = targets.pop(u, None)
                    if lst is not None:
                        for qi in lst:
                            answers[qi] = cur
                        remaining -= 1
                        if not remaining:
                            break
                    for v, w in adj[u]:
                        nd = cur + w
                        if seen[v] != token or nd < dist[v]:
                            seen[v] = token
                            dist[v] = nd
                            buckets[nd % mod].append(v)
                            queued += 1
                cur += 1
    else:
        for s, targets in by_source.items():
            token += 1
            dist[s] = 0
            seen[s] = token
            heap = [(0, s)]
            remaining = len(targets)
            push = heappush
            pop = heappop
            while heap and remaining:
                d, u = pop(heap)
                if seen[u] != token or d != dist[u]:
                    continue
                lst = targets.pop(u, None)
                if lst is not None:
                    for qi in lst:
                        answers[qi] = d
                    remaining -= 1
                    if not remaining:
                        break
                for v, w in adj[u]:
                    nd = d + w
                    if seen[v] != token or nd < dist[v]:
                        seen[v] = token
                        dist[v] = nd
                        push(heap, (nd, v))

    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, case_id + ".out"), "w") as f:
        f.write("\n".join(str(a) for a in answers))
        f.write("\n")


if __name__ == "__main__":
    main()
