"""`python gen.py <seed> small|max|chain|chainrev` prints one input.

small:    n <= 8, q <= 20, many redundant and self links
max:      n = q = 2*10^5, random operations
chain:    link 1-2, 2-3, ... in order, then `same 1 n` / `size 1` repeatedly
chainrev: the same chain, linked as (i+1, i), to defeat the opposite naive orientation
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

ops = []
if mode in ("chain", "chainrev"):
    n = 100_000
    for i in range(1, n):
        ops.append(f"link {i} {i + 1}" if mode == "chain" else f"link {i + 1} {i}")
    while len(ops) < 200_000:
        ops.append(rng.choice([f"same 1 {n}", "size 1", f"same {n} 1"]))
else:
    n = rng.randint(1, 8) if mode == "small" else 200_000
    q = rng.randint(1, 20) if mode == "small" else 200_000
    for _ in range(q):
        r = rng.random()
        u, v = rng.randint(1, n), rng.randint(1, n)
        if r < 0.45:
            ops.append(f"link {u} {v}")
        elif r < 0.8:
            ops.append(f"same {u} {v}")
        else:
            ops.append(f"size {u}")
print(n, len(ops))
print("\n".join(ops))
