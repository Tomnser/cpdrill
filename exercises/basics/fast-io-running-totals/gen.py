"""`python gen.py <seed> small|max|extreme` prints one input.

small:   n <= 10, values in [-10, 10]
max:     n = 10^6, random values in [-10^9, 10^9]
extreme: n = 10^6, every value is 10^9 except a few -10^9 (the total passes 2^31 early)
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n = rng.randint(1, 10)
    a = [rng.randint(-10, 10) for _ in range(n)]
elif mode == "max":
    n = 10**6
    a = [rng.randint(-(10**9), 10**9) for _ in range(n)]
else:
    n = 10**6
    a = [10**9 if rng.random() < 0.99 else -(10**9) for _ in range(n)]
print(n)
print(" ".join(map(str, a)))
