"""`python gen.py <seed> small|max|heavy|borders` prints one input.

small:   n, q <= 8, values in [-5, 5]
max:     n = q = 2*10^5, values in [-10^9, 10^9], ranges of random length, half adds
heavy:   n = q = 2*10^5, every value and every add is +10^9, sums over (almost) everything
borders: n = q = 2*10^5, ranges start or end at shelf 1 or n, and l = r often
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n, q, lo, hi = rng.randint(1, 8), rng.randint(1, 8), -5, 5
elif mode == "heavy":
    n, q, lo, hi = 200_000, 200_000, 10**9, 10**9
else:
    n, q, lo, hi = 200_000, 200_000, -(10**9), 10**9
print(n, q)
print(" ".join(str(rng.randint(lo, hi)) for _ in range(n)))
ops = []
for _ in range(q):
    if rng.random() < 0.5:
        ops.append(f"add {rng.randint(1, n)} {rng.randint(lo, hi)}")
        continue
    if mode == "heavy":
        l, r = rng.randint(1, 3), rng.randint(n - 2, n)
    elif mode == "borders":
        choice = rng.random()
        if choice < 0.3:
            l = r = rng.choice([1, n, rng.randint(1, n)])
        elif choice < 0.65:
            l, r = 1, rng.randint(1, n)
        else:
            l, r = rng.randint(1, n), n
    else:
        l, r = sorted((rng.randint(1, n), rng.randint(1, n)))
    ops.append(f"sum {l} {r}")
print("\n".join(ops))
