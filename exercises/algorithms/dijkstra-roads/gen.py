"""`python gen.py <seed> small|max|line|stale|detour` prints one input.

small:  n <= 7, m <= 10, weights in [1, 5] (repeated roads, unreachable junctions)
max:    n = m = 2*10^5, random roads, weights in [1, 10^9]
line:   n = 2*10^5, a path 1 - 2 - ... - n of 10^9-second roads (times reach ~2*10^14)
stale:  a hub h reached through 10^5 spokes; spoke i gives h the time W - i, so h is improved
        10^5 times, and h has 10^5 roads: without the stale check, ~10^10 relaxations
detour: n = 2*10^5, direct roads from 1 are long, chains of short roads are faster
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

roads: list[tuple[int, int, int]] = []
if mode == "small":
    n = rng.randint(1, 7)
    for _ in range(rng.randint(0, 10) if n > 1 else 0):
        u, v = rng.sample(range(1, n + 1), 2)
        roads.append((u, v, rng.randint(1, 5)))
elif mode == "max":
    n = 200_000
    while len(roads) < 200_000:
        u, v = rng.randint(1, n), rng.randint(1, n)
        if u != v:
            roads.append((u, v, rng.randint(1, 10**9)))
elif mode == "line":
    n = 200_000
    roads = [(i, i + 1, 10**9) for i in range(1, n)]
elif mode == "stale":
    k = 99_999
    n = k + 2
    hub = n
    big = 10**9
    for i in range(1, k + 1):
        roads.append((1, i + 1, i))  # spoke junction i + 1 is reached at time i
        roads.append((i + 1, hub, big - 2 * i))  # the hub improves to big - i
else:
    n = 200_000
    for v in range(2, n + 1):
        roads.append((v - 1, v, rng.randint(1, 10)))
        if len(roads) < 200_000 and rng.random() < 0.1:
            roads.append((1, v, rng.randint(10**8, 10**9)))
    roads = roads[:200_000]
rng.shuffle(roads)
print(n, len(roads))
print("\n".join(f"{u} {v} {w}" for u, v, w in roads))
