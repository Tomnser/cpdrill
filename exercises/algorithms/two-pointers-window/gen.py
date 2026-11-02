"""`python gen.py <seed> small|max|long-window|ties` prints one input.

small:       n <= 8, costs in [1, 6], budget in [1, 15] (sometimes nothing is affordable)
max:         n = 2*10^5, costs in [1, 10^9], budget about the cost of 1000 segments
long-window: n = 2*10^5, costs near 10^9, budget about 10^14: affordable stretches of
             ~10^5 segments with totals far beyond 2^31
ties:        n = 2*10^5, costs in [1, 3], budget 20: many stretches share the best length
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n = rng.randint(1, 8)
    c = [rng.randint(1, 6) for _ in range(n)]
    budget = rng.randint(1, 15)
elif mode == "max":
    n = 200_000
    c = [rng.randint(1, 10**9) for _ in range(n)]
    budget = 1000 * 5 * 10**8
elif mode == "long-window":
    n = 200_000
    c = [rng.randint(9 * 10**8, 10**9) for _ in range(n)]
    budget = 10**14
else:
    n = 200_000
    c = [rng.randint(1, 3) for _ in range(n)]
    budget = 20
print(n, budget)
print(" ".join(map(str, c)))
