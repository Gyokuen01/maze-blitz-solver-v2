# 64-Maze Blitz — Fastest Python Solver (v2)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-blue.svg)](main.py)
[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Gyokuen01/maze-blitz-solver-v2/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Gyokuen01/maze-blitz-solver-v2/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty
**"64-Maze Blitz: Fastest Python Solver Wins"**
(`u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142`).

`main.py` reads a batch of 2D grid mazes and writes the minimum number of
4-directional steps from `S` to `E` per maze, or `-1` if unreachable.
Revision of the v1 entry: same exact answers, a hybrid search that is
about 26% faster in total over the local benchmark suite.

## Usage

```sh
# Sample check (stdin -> stdout)
python3 main.py < sample.txt | python3 check_sample.py

# Grading mode (stdin closed): reads /input/<id>.in, writes /output/<id>.out
python3 main.py
```

Input format: line 1 is integer `T` (1..64); each maze starts with `R C`,
then `R` lines of `C` characters (`.`, `#`, `S`, `E`).

## How it is fast

The solver picks its search per maze from the wall density (counted during
parsing, so the choice itself is nearly free):

* **No walls:** answered in O(1) with Manhattan distance.
* **Wall density below 0.30:** a short bounded probe from `E` (at most 256
  cells) answers at once when `E` sits in a small pocket or `S` is close;
  otherwise **A\*** with the Manhattan heuristic and a deepest-first
  tie-break (the heuristic is updated incrementally, one `divmod` per pop).
  A\* expands far fewer cells than BFS on open, random-wall, room, and
  cave mazes.
* **Denser mazes:** **bidirectional BFS**, expanding one layer per side per
  round (lockstep) with exact distance arrays on both sides. Lockstep is
  what keeps the first meeting the shortest path — expanding the smaller
  frontier instead can overestimate, so it is not used. The grid is padded
  with a wall border, so the inner loop needs no bounds checks.

Ideas measured and rejected: bitset BFS (parsing cost, slow on serpentine),
smallest-frontier bidirectional BFS (26–40% slower than lockstep on long
corridors), and an A\* pop budget with BFS fallback (the budget fires on
legitimate long-path mazes and costs more than it saves).

## Local results (Python 3.12, best of 9, in-process CPU)

| Case | v2 (this) | v1 (bidirectional BFS only) |
| --- | --- | --- |
| `ex1-brief` (sample) | ~0.01 ms | ~0.01 ms |
| `ex2-edges` (15 edge cases) | ~0.15 ms | ~0.15 ms |
| `p1-practice` (40 mazes) | ~17 ms | ~21 ms |
| Synthetic 64× random 20% walls 120×120 | ~33 ms | ~89 ms |
| Synthetic 64× random 30% walls 120×120 | ~58 ms | ~67 ms |
| Synthetic 64× serpentine 120×120 | ~206 ms | ~226 ms |
| Synthetic 16× perfect mazes 119×119 | ~28 ms | ~27 ms |
| Synthetic 16× pocket mazes 120×120 | ~0.07 ms | ~0.45 ms |
| Synthetic 16× rooms 120×120 | ~32 ms | ~59 ms |
| Synthetic 16× caves 120×120 | ~18 ms | ~69 ms |
| Synthetic 64× mixed sizes 2–70 | ~3.8 ms | ~3.7 ms |
| **Total over the synthetic suite** | **~617 ms** | **~837 ms (−26%)** |

All three public examples produce byte-identical output to the
references, the sample check passes, two runs are byte-identical, and
750 random mazes agree with a reference BFS (0 mismatches).
