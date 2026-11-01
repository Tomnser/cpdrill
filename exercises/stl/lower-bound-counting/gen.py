"""`python gen.py <seed> small|max|duplicates` prints one input.

small:      n, q <= 8, prices and bounds in [1, 6] (bounds often equal to a price, some l > r)
max:        n = q = 2*10^5, prices in [1, 10^9]; most bounds are existing prices
duplicates: n = q = 2*10^5, prices in [1, 20]
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

n, q = (rng.randint(1, 8), rng.randint(1, 8)) if mode == "small" else (200_000, 200_000)
high = {"small": 6, "max": 10**9, "duplicates": 20}[mode]
prices = [rng.randint(1, high) for _ in range(n)]


def bound() -> int:
    return rng.choice(prices) if rng.random() < 0.7 else rng.randint(1, high)


print(n, q)
print(" ".join(map(str, prices)))
for _ in range(q):
    l, r = sorted((bound(), bound()))
    if rng.random() < 0.1:
        l, r = r, l
    print(l, r)
