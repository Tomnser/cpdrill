"""`python gen.py <seed> small|max|extreme` prints one input.

small:   n, q <= 10, values in [-10, 10]
max:     n = q = 2*10^5, random values and ranges
extreme: n = q = 2*10^5, every value is +10^9 (or -10^9), most queries cover the whole array
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n, q = rng.randint(1, 10), rng.randint(1, 10)
    a = [rng.randint(-10, 10) for _ in range(n)]
elif mode == "max":
    n = q = 200_000
    a = [rng.randint(-(10**9), 10**9) for _ in range(n)]
else:
    n = q = 200_000
    a = [rng.choice([10**9, -(10**9)])] * n

queries = []
for _ in range(q):
    if mode == "extreme" and rng.random() < 0.8:
        queries.append((1, n))
        continue
    l, r = sorted((rng.randint(1, n), rng.randint(1, n)))
    queries.append((l, r))

out = [f"{n} {q}", " ".join(map(str, a))]
out += [f"{l} {r}" for l, r in queries]
print("\n".join(out))
