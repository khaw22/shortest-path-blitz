# Shortest Path Blitz: Fastest Solver Wins

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/khaw22/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/khaw22/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

An entry to [Shortest Path Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) on make.fun.

A Python 3.13 program (`main.py`, standard library only) that answers
single-source shortest-path queries on large sparse directed graphs
with non-negative integer weights. It reads one case from
`/input/<id>.in` (`N M Q`, then `M` edges `u v w`, then `Q` queries
`s t`) and writes one exact answer per query to `/output/<id>.out`:
the minimum total weight from `s` to `t`, or `-1` when unreachable.
`s == t` answers `0`. Entries that pass every hidden case are ranked
by CPU time, so the solver is built to do as little work as the
answers allow.

## How it is fast

- **One search per distinct source, never per query.** Queries are
  grouped by source and by target, so repeated pairs and shared
  sources cost nothing extra (the hidden repeated-pairs case asks
  50,000 queries over 25 pairs).
- **Stop at the last target.** Each Dijkstra run ends the moment
  every target asked from its source is settled; it never searches
  the rest of the reach.
- **No fresh O(N) list per source.** The distance array is allocated
  once and only the nodes a run touched are reset, so hundreds of
  sources on small disconnected graphs stay cheap.
- **Dial's buckets for small weights.** When the largest edge weight
  is at most 64, queued distances span at most that weight, so a
  circular bucket ring replaces the heap (this covers the
  weights-{0,1,2} ties case). Larger weights use `heapq` Dijkstra
  with lazy deletion.
- **Exact integers end to end.** Answers pass 2^53 on the hidden
  tests (up to about 10^16); all arithmetic is Python `int`, never
  float. Self-loops are dropped at build time (a non-negative
  self-loop cannot shorten a path); parallel and zero-weight edges
  are kept and handled exactly.
- **Lean I/O.** One `bytes.split` + `map(int, ...)` parse walked by
  index, one joined write. A small guard checks the answer count and
  range before writing.

## Correctness and speed checks

- All 4 public kit examples reproduce the reference output
  byte-for-byte, including the 13,003-node practice case.
- 400 generated cases (disconnected graphs, zero-weight cycles,
  parallel edges, self-loops, weights up to 10^12, repeated pairs,
  many-source small graphs, small-weight grids) match a brute-force
  Bellman-Ford reference exactly.
- On locally generated cases shaped like the hidden tests (ties
  grid, 20k chain, fan-out, repeated pairs, many sources, sparse,
  road grid, practice), the solver runs about 1.2–1.7x faster than
  a straightforward per-source `heapq` Dijkstra baseline with fresh
  distance lists; the practice case takes about 0.12 s locally
  (Python start included).
- Grader-style rehearsal passes: read-only tree copy, fresh output
  directory, unprivileged uid — exit 0, byte-identical answers on
  repeated runs, through the default `/input` → `/output` paths.

## Run it

```sh
python3 main.py
```

It reads the single case in `/input` and writes `/output/<id>.out`.
For local testing, `MAKEFUN_INPUT_PATH` and `MAKEFUN_OUTPUT_PATH`
override the two paths. No dependencies, no network.

## License

MIT — see `LICENSE`.
