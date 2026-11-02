"""`python gen.py <seed> small|max|chain|chainrev|disconnected|expensive` prints one input.

small:        n <= 7, m <= 10, costs in [1, 5] (sometimes disconnected)
max:          n = m = 2*10^5, a random spanning tree plus random extra cables
chain:        n = 10^5: cables (i+1, i) are the cheapest, so an unoptimised forest that hangs
              the second root under the first becomes one long path; then 10^5 expensive cables
              from village 1 make every lookup walk it
chainrev:     the same with cables (i, i+1), for the opposite orientation
disconnected: n = 2*10^5, two halves with no cable between them
expensive:    n = 2*10^5, a spanning tree of 10^9-cost cables only (total ~2*10^14)
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]


def tree(nodes: list[int], lo: int, hi: int) -> list[tuple[int, int, int]]:
    return [(nodes[i], nodes[rng.randrange(i)], rng.randint(lo, hi)) for i in range(1, len(nodes))]


cables: list[tuple[int, int, int]] = []
if mode == "small":
    n = rng.randint(1, 7)
    for _ in range(rng.randint(0, 10) if n > 1 else 0):
        u, v = rng.sample(range(1, n + 1), 2)
        cables.append((u, v, rng.randint(1, 5)))
elif mode == "max":
    n = 200_000
    cables = tree(list(range(1, n + 1)), 1, 10**9)
    while len(cables) < 200_000:
        u, v = rng.sample(range(1, n + 1), 2)
        cables.append((u, v, rng.randint(1, 10**9)))
    cables = cables[:200_000]
elif mode in ("chain", "chainrev"):
    n = 100_000
    cables = [(i + 1, i, i) if mode == "chain" else (i, i + 1, i) for i in range(1, n)]
    cables += [(1, rng.randint(2, n), 10**9) for _ in range(100_000)]
elif mode == "disconnected":
    n = 200_000
    half = n // 2
    cables = tree(list(range(1, half + 1)), 1, 10**9) + tree(list(range(half + 1, n + 1)), 1, 10**9)
else:
    n = 200_000
    cables = tree(list(range(1, n + 1)), 10**9, 10**9)
rng.shuffle(cables)
print(n, len(cables))
print("\n".join(f"{u} {v} {c}" for u, v, c in cables))
