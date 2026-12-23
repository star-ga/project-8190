"""Column orders and paths of the 4 x 7 letter grid: every count printed in the paper.

Usage: python3 grid_counts.py [out.json]      (standard library; about 10 s)
"""
import itertools
import json
import sys

RAW = ["IAHMITS", "VARMUHL", "RSAMEZV", "MSRYYGG"]
SWAP = (0, 1, 3, 2, 4, 5, 6)
EDGE = ((1, 0), (-1, 0), (0, 1), (0, -1))
ALL8 = EDGE + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def rows():
    e = lambda w: [ord(c) - 65 for c in w]  # noqa: E731
    s, n, b = e("SATOSHI"), e("NAKAMOT"), e("BITCOIN")
    raw = [[-x for x in s], [y - x for x, y in zip(s, n)], [x - z for x, z in zip(s, b)], [y - z for y, z in zip(n, b)]]
    return ["".join(chr(65 + v % 26) for v in r) for r in raw]


def neighbours(moves):
    return [[(r + a) * 7 + c + b for a, b in moves if 0 <= r + a < 4 and 0 <= c + b < 7]
            for r in range(4) for c in range(7)]


def paths(near, length=8):
    def go(cell, seen, left):
        return 1 if left == 0 else sum(go(k, seen | 1 << k, left - 1) for k in near[cell] if not seen >> k & 1)
    return sum(go(c, 1 << c, length - 1) for c in range(28))


def spell(grid, target, near):
    flat = "".join(grid)

    def go(cell, seen, i):
        if flat[cell] != target[i]:
            return 0
        if i == len(target) - 1:
            return 1
        return sum(go(k, seen | 1 << k, i + 1) for k in near[cell] if not seen >> k & 1)
    return sum(go(c, 1 << c, 0) for c in range(28))


def staircase(r=0, c=0, left=7):
    """Paths from the top-left cell that only go right or down."""
    if r > 3 or c > 6:
        return 0
    return 1 if left == 0 else staircase(r + 1, c, left - 1) + staircase(r, c + 1, left - 1)


def main():
    assert rows() == RAW
    grid = ["".join(r[i] for i in SWAP) for r in RAW]
    edge, diag = neighbours(EDGE), neighbours(ALL8)
    orders = {"IAMHIST": [], "VARMULH": [], "IAMMRUHL_path": []}
    for p in itertools.permutations(range(7)):
        g, name = ["".join(r[i] for i in p) for r in RAW], "".join(str(i + 1) for i in p)
        if g[0] == "IAMHIST":
            orders["IAMHIST"].append([name, g[1]])
        if g[1] == "VARMULH":
            orders["VARMULH"].append([name, g[0]])
        if spell(g, "IAMMRUHL", edge):
            orders["IAMMRUHL_path"].append(name)
    return {"grid_after_1243": grid, "column_orders": 5040, "orders": orders,
            "paths_8_cells_edges": paths(edge), "paths_8_cells_with_diagonals": paths(diag),
            "IAMMRUHL_paths_edges": spell(grid, "IAMMRUHL", edge), "IAMMRUHL_paths_with_diagonals": spell(grid, "IAMMRUHL", diag),
            "staircase_paths_from_top_left": staircase()}


if __name__ == "__main__":
    text = json.dumps(main(), indent=1)
    print(text)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="ascii") as fh:
            fh.write(text + "\n")
