"""`python gen.py <seed> small|max|duplicates` prints one input.

small:      n <= 8, altitudes in [-3, 3]
max:        n = 2*10^5, altitudes in [-10^9, 10^9] (almost all distinct)
duplicates: n = 2*10^5, about 1000 distinct altitudes spread over the full range
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n = rng.randint(1, 8)
    h = [rng.randint(-3, 3) for _ in range(n)]
elif mode == "max":
    n = 200_000
    h = [rng.randint(-(10**9), 10**9) for _ in range(n)]
else:
    n = 200_000
    pool = [rng.randint(-(10**9), 10**9) for _ in range(1000)]
    h = [rng.choice(pool) for _ in range(n)]
print(n)
print(" ".join(map(str, h)))
