#!/usr/bin/env python3
"""Optimal 15-puzzle solver (fastest canonical shortest sequences).

Reads one batch of solvable 4x4 boards from /input/<id>.in (one board per
line: 16 space-separated integers 0-15, row-major, 0 = blank, goal is
1 2 ... 15 0) and writes one line per board to /output/<id>.out holding the
canonical shortest move sequence: the letters U/D/L/R for the direction the
blank moves, first in letter order D < L < R < U among all shortest
sequences. A solved board gets an empty line.

Method: IDA* over a bit-packed board (4 bits per tile) with Manhattan
distance plus linear conflicts, both updated incrementally on every move,
and moves tried in the order D, L, R, U so the first solution found at the
shortest depth is the canonical one. Standard library only, offline.
"""

import os
import sys

INF = 1 << 30

# ---- Manhattan distance table: MD[(tile << 4) | pos] -----------------------
_MD = []
for _t in range(16):
    _gp = (_t - 1) if _t else 15
    _gr, _gc = divmod(_gp, 4)
    for _p in range(16):
        _r, _c = divmod(_p, 4)
        _MD.append(abs(_r - _gr) + abs(_c - _gc))
MD = tuple(_MD)

# ---- Blank moves in canonical order D, L, R, U -----------------------------
MOVES = []
for _p in range(16):
    _m = []
    if _p < 12:
        _m.append((_p + 4, "D"))
    if _p % 4:
        _m.append((_p - 1, "L"))
    if _p % 4 < 3:
        _m.append((_p + 1, "R"))
    if _p >= 4:
        _m.append((_p - 4, "U"))
    MOVES.append(tuple(_m))
MOVES = tuple(MOVES)

# ---- Linear conflicts -------------------------------------------------------
# Goal row / column of each tile (tile 0: -1, never conflicts).
_GROW = [-1] * 16
_GCOL = [-1] * 16
for _t in range(1, 16):
    _GROW[_t] = (_t - 1) // 4
    _GCOL[_t] = (_t - 1) % 4
_GROW = tuple(_GROW)
_GCOL = tuple(_GCOL)

# Conflict counts per line, memoised in flat 64 Ki tables (one per row and
# per column, keyed by the 16-bit line pattern). A bytearray holds 0..6 for
# known patterns and 255 for "not computed yet": indexing a bytearray is
# far cheaper than a dict lookup in the search's hot loop, and only the
# patterns the search actually meets are ever computed.
_ROW_TAB = [bytearray(b"\xff" * 65536) for _ in range(4)]
_COL_TAB = [bytearray(b"\xff" * 65536) for _ in range(4)]


def solve_board(board):
    """Canonical shortest move string for one packed board, or "" if solved."""
    blank = 0
    md = 0
    b = board
    for p in range(16):
        t = b & 15
        if t == 0:
            blank = p
        else:
            md += MD[(t << 4) | p]
        b >>= 4
    grow = _GROW
    gcol = _GCOL
    row_tab = _ROW_TAB
    col_tab = _COL_TAB

    def row_conf(r, bd):
        """Linear conflicts in row r (tiles in goal row, wrong order)."""
        key = (bd >> (r << 4)) & 0xFFFF
        tab = row_tab[r]
        v = tab[key]
        if v != 255:
            return v
        a = key & 15
        b = (key >> 4) & 15
        c = (key >> 8) & 15
        d = key >> 12
        ga, gb, gc, gd = grow[a], grow[b], grow[c], grow[d]
        ca, cb, cc, cd = gcol[a], gcol[b], gcol[c], gcol[d]
        v = 0
        if ga == r and gb == r and ca > cb:
            v += 1
        if ga == r and gc == r and ca > cc:
            v += 1
        if ga == r and gd == r and ca > cd:
            v += 1
        if gb == r and gc == r and cb > cc:
            v += 1
        if gb == r and gd == r and cb > cd:
            v += 1
        if gc == r and gd == r and cc > cd:
            v += 1
        tab[key] = v
        return v

    def col_conf(c, bd):
        """Linear conflicts in column c (tiles in goal col, wrong order)."""
        n0 = (bd >> (c << 2)) & 15
        n1 = (bd >> ((c + 4) << 2)) & 15
        n2 = (bd >> ((c + 8) << 2)) & 15
        n3 = (bd >> ((c + 12) << 2)) & 15
        key = n0 | (n1 << 4) | (n2 << 8) | (n3 << 12)
        tab = col_tab[c]
        v = tab[key]
        if v != 255:
            return v
        ga, gb, gc, gd = gcol[n0], gcol[n1], gcol[n2], gcol[n3]
        ra, rb, rc, rd = grow[n0], grow[n1], grow[n2], grow[n3]
        v = 0
        if ga == c and gb == c and ra > rb:
            v += 1
        if ga == c and gc == c and ra > rc:
            v += 1
        if ga == c and gd == c and ra > rd:
            v += 1
        if gb == c and gc == c and rb > rc:
            v += 1
        if gb == c and gd == c and rb > rd:
            v += 1
        if gc == c and gd == c and rc > rd:
            v += 1
        tab[key] = v
        return v

    row_lc = [row_conf(r, board) for r in range(4)]
    col_lc = [col_conf(c, board) for c in range(4)]
    h = md + 2 * (sum(row_lc) + sum(col_lc))
    if h == 0:
        return ""
    path = []

    def dfs(bd, bl, g, bound, hh, prev):
        f = g + hh
        if f > bound:
            return f
        if hh == 0:
            return -1
        best = INF
        for q, ch in MOVES[bl]:
            if q == prev:
                continue
            t = (bd >> (q << 2)) & 15
            nb = (bd & ~(15 << (q << 2))) | (t << (bl << 2))
            nh = hh + MD[(t << 4) | bl] - MD[(t << 4) | q]
            if q == bl + 1 or q == bl - 1:
                # Horizontal move: row bl//4 and columns bl%4, q%4 change.
                r = bl >> 2
                cp = bl & 3
                cq = q & 3
                orow = row_lc[r]
                ocp = col_lc[cp]
                ocq = col_lc[cq]
                nr = row_conf(r, nb)
                ncp = col_conf(cp, nb)
                ncq = col_conf(cq, nb)
                row_lc[r] = nr
                col_lc[cp] = ncp
                col_lc[cq] = ncq
                nh += 2 * (nr + ncp + ncq - orow - ocp - ocq)
                path.append(ch)
                res = dfs(nb, q, g + 1, bound, nh, bl)
                row_lc[r] = orow
                col_lc[cp] = ocp
                col_lc[cq] = ocq
                if res == -1:
                    return -1
                path.pop()
            else:
                # Vertical move: column bl%4 and rows bl//4, q//4 change.
                cc = bl & 3
                rp = bl >> 2
                rq = q >> 2
                ocol = col_lc[cc]
                orp = row_lc[rp]
                orq = row_lc[rq]
                nc = col_conf(cc, nb)
                nrp = row_conf(rp, nb)
                nrq = row_conf(rq, nb)
                col_lc[cc] = nc
                row_lc[rp] = nrp
                row_lc[rq] = nrq
                nh += 2 * (nc + nrp + nrq - ocol - orp - orq)
                path.append(ch)
                res = dfs(nb, q, g + 1, bound, nh, bl)
                col_lc[cc] = ocol
                row_lc[rp] = orp
                row_lc[rq] = orq
                if res == -1:
                    return -1
                path.pop()
            if res < best:
                best = res
        return best

    bound = h
    while True:
        res = dfs(board, blank, 0, bound, h, -1)
        if res == -1:
            return "".join(path)
        if res >= INF:
            return ""  # unreachable for solvable boards
        bound = res


def _pack(line):
    board = 0
    for p, s in enumerate(line.split()):
        board |= int(s) << (p << 2)
    return board


def main(argv):
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
    else:
        names = sorted(n for n in os.listdir("/input") if n.endswith(".in"))
        in_path = os.path.join("/input", names[0])
        os.makedirs("/output", exist_ok=True)
        out_path = os.path.join("/output", names[0][:-3] + ".out")
    with open(in_path, "rb") as fh:
        text = fh.read().decode()
    boards = [_pack(line) for line in text.splitlines() if line.strip()]
    cache = {}
    out_lines = []
    for board in boards:
        s = cache.get(board)
        if s is None:
            s = solve_board(board)
            cache[board] = s
        out_lines.append(s)
    with open(out_path, "w") as fh:
        fh.write("\n".join(out_lines))
        if out_lines:
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
