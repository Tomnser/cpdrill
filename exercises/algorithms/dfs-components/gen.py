"""`python gen.py <seed> small|max|path|sparse|cycles` prints one input.

small:  n <= 8, m <= 8, self-loops and repeated routes allowed
max:    n = m = 2*10^5, random routes
path:   n = 2*10^5, one long path in random label order (depth 2*10^5 for a recursive DFS)
sparse: n = 2*10^5, m = 1000: almost every island is alone, island 1 usually too
cycles: n = 2*10^5, m = 2*10^5, groups of size 10..50 each with extra routes (cycles,
        repeated routes, self-loops)
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

routes: list[tuple[int, int]] = []
if mode == "small":
    n = rng.randint(1, 8)
    routes = [(rng.randint(1, n), rng.randint(1, n)) for _ in range(rng.randint(0, 8))]
elif mode == "max":
    n = 200_000
    routes = [(rng.randint(1, n), rng.randint(1, n)) for _ in range(200_000)]
elif mode == "path":
    n = 200_000
    order = list(range(1, n + 1))
    rng.shuffle(order)
    routes = [(order[i], order[i + 1]) for i in range(n - 1)]
elif mode == "sparse":
    n = 200_000
    routes = [(rng.randint(1, n), rng.randint(1, n)) for _ in range(1000)]
else:
    n = 200_000
    labels = list(range(1, n + 1))
    rng.shuffle(labels)
    pos = 0
    while pos < n and len(routes) < 200_000:
        size = min(rng.randint(10, 50), n - pos)
        members = labels[pos : pos + size]
        pos += size
        for i in range(1, size):
            routes.append((members[i], members[rng.randrange(i)]))
        for _ in range(size // 3):
            routes.append((rng.choice(members), rng.choice(members)))
    routes = routes[:200_000]
rng.shuffle(routes)
print(n, len(routes))
print("\n".join(f"{u} {v}" for u, v in routes))
