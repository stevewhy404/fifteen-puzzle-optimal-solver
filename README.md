# Fifteen Puzzle Optimal Solver

[![make.fun · u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)
[![rank](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/stevewhy404/fifteen-puzzle-optimal-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)
[![reward](https://make.fun/badge/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af/stevewhy404/fifteen-puzzle-optimal-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)

Fast optimal solver for the 4x4 15-puzzle, written for the
[15-Puzzle Speedrun: Fastest Optimal Solver Wins](https://make.fun/bounty/u-hamsyh-15-puzzle-speedrun-fastest-optimal-solver-77b754af)
bounty on make.fun.

`main.py` (Python 3.13, standard library only, offline) reads a batch of
solvable boards from `/input/<id>.in` — one board per line, 16
space-separated integers 0–15 in row-major order, 0 the blank, goal
`1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 0` — and writes one line per board to
`/output/<id>.out` holding the canonical shortest move sequence: the
letters `U`/`D`/`L`/`R` for the direction the blank moves, first in letter
order `D < L < R < U` among all shortest sequences. A solved board gets an
empty line.

Method: IDA\* over a bit-packed board (4 bits per tile) with Manhattan
distance plus linear conflicts, both updated incrementally on every move,
and moves tried in the order D, L, R, U, so the first solution found at
the shortest depth is the canonical one. Linear-conflict counts are
memoised in flat 64 Ki tables keyed by line pattern. Duplicate boards in
one batch are solved once and cached.

Gate-verified locally (Python 3.12; the grader runs 3.13): all 5 public
examples byte-match the kit reference outputs, and every output line on
generated hidden-like tests (up to 64 boards, up to 30 moves) was
independently checked to be a valid path, of optimal length, and
canonical. Timings including interpreter start: 0.03–0.06 s per public
example, 0.05–0.10 s per hidden-like test — well under the 0.8 s cap.

## Usage

```sh
python3 main.py            # reads /input/<id>.in, writes /output/<id>.out
python3 main.py in.txt out.txt   # explicit paths (local testing only)
```

## License

MIT — see [LICENSE](LICENSE).
