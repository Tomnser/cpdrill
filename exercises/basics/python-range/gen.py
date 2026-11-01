"""`python gen.py <seed> small|exact|huge|max` prints one input.

small: q <= 10, start/stop in [-10, 10], step in [-4, 4] without 0
exact: q = 10^4, stop = start + k*step exactly (stop must be excluded), both signs
huge:  q = 10^4, values near +-10^18 and steps up to 10^18 (needs 64-bit arithmetic)
max:   a few queries producing 2*10^5 values in total, alternating directions
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]
LIM = 10**18


def count(start: int, stop: int, step: int) -> int:
    dist, s = (stop - start, step) if step > 0 else (start - stop, -step)
    return max(0, -(-dist // s))


queries: list[tuple[int, int, int]] = []
budget = 200_000
if mode == "small":
    for _ in range(rng.randint(1, 10)):
        step = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4])
        queries.append((rng.randint(-10, 10), rng.randint(-10, 10), step))
elif mode == "max":
    sign = 1
    while budget > 0:
        k = min(budget, rng.randint(20_000, 60_000))
        step = sign * rng.randint(1, 10**13)
        start = rng.randint(-(10**17), 10**17)
        queries.append((start, start + k * step, step))
        budget -= k
        sign = -sign
else:
    for _ in range(10_000):
        sign = rng.choice([1, -1])
        k = rng.randint(0, 15)
        if mode == "exact":
            step = sign * rng.randint(1, 10**9)
            start = rng.randint(-(10**15), 10**15)
            stop = start + k * step
        else:
            step = sign * rng.randint(LIM // 20, LIM)
            start = rng.randint(-LIM, LIM)
            stop = max(-LIM, min(LIM, start + k * step + rng.randint(-5, 5)))
        if count(start, stop, step) > budget:
            continue
        budget -= count(start, stop, step)
        queries.append((start, stop, step))

print(len(queries))
print("\n".join(f"{a} {b} {c}" for a, b, c in queries))
