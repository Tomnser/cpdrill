"""`python gen.py <seed> small|max|snake|open|blocked` prints one input.

small:   R, C <= 6, about 30% shelves (often unreachable)
max:     R = C = 1000, 25-35% shelves, S and T in opposite corners
snake:   R = C = 1000, walls in every other row with a gap at alternating ends: the path winds
         through the whole floor (about 500 000 moves)
open:    R = C = 1000 without shelves, S and T random
blocked: R = C = 1000, T enclosed by a ring of shelves
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    rows, cols = rng.randint(1, 6), rng.randint(2, 6)
    grid = [["#" if rng.random() < 0.3 else "." for _ in range(cols)] for _ in range(rows)]
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    (sr, sc), (tr, tc) = rng.sample(cells, 2)
else:
    rows = cols = 1000
    density = {"max": rng.uniform(0.25, 0.35), "open": 0.0}.get(mode, 0.0)
    grid = [["#" if rng.random() < density else "." for _ in range(cols)] for _ in range(rows)]
    if mode == "max":
        (sr, sc), (tr, tc) = (0, 0), (rows - 1, cols - 1)
    elif mode == "snake":
        for r in range(1, rows, 2):
            gap = cols - 1 if (r // 2) % 2 == 0 else 0
            grid[r] = ["." if c == gap else "#" for c in range(cols)]
        (sr, sc), (tr, tc) = (0, 0), (rows - 1, 0 if ((rows - 1) // 2) % 2 else cols - 1)
    else:
        sr, sc = rng.randrange(rows), rng.randrange(cols)
        tr, tc = rng.randrange(2, rows - 2), rng.randrange(2, cols - 2)
        while (sr, sc) == (tr, tc) or (mode == "blocked" and abs(sr - tr) <= 1 and abs(sc - tc) <= 1):
            sr, sc = rng.randrange(rows), rng.randrange(cols)
        if mode == "blocked":
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    grid[tr + dr][tc + dc] = "#"
grid[sr][sc], grid[tr][tc] = "S", "T"
print(rows, cols)
print("\n".join("".join(row) for row in grid))
