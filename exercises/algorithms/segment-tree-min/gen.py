"""`python gen.py <seed> small|max|positive|borders` prints one input.

small:    n, q <= 8, readings in [-5, 5]; corrections both raise and lower readings
max:      n = q = 2*10^5, readings in [-10^9, 10^9], long ranges, 30% corrections
positive: n = q = 2*10^5, all readings in [1, 10^9] (the minimum is never 0)
borders:  n = q = 2*10^5, ranges ending at r = n or with l = r, corrections that raise values
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n, q, lo, hi = rng.randint(1, 8), rng.randint(1, 8), -5, 5
elif mode == "positive":
    n, q, lo, hi = 200_000, 200_000, 1, 10**9
else:
    n, q, lo, hi = 200_000, 200_000, -(10**9), 10**9
print(n, q)
print(" ".join(str(rng.randint(lo, hi)) for _ in range(n)))
ops = []
for _ in range(q):
    if rng.random() < 0.3:
        x = rng.randint(hi - (hi - lo) // 10, hi) if mode == "borders" else rng.randint(lo, hi)
        ops.append(f"set {rng.randint(1, n)} {x}")
    elif mode == "borders":
        l = rng.randint(1, n)
        ops.append(f"min {l} {l if rng.random() < 0.5 else n}")
    elif mode == "small":
        l, r = sorted((rng.randint(1, n), rng.randint(1, n)))
        ops.append(f"min {l} {r}")
    else:
        l = rng.randint(1, n // 10)
        ops.append(f"min {l} {rng.randint(n - n // 10, n)}")
print("\n".join(ops))
