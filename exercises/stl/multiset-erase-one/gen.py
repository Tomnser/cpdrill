"""`python gen.py <seed> small|max|duplicates` prints one input.

small:      q <= 20, prices in [1, 4] (many duplicates and removals of absent prices)
max:        q = 2*10^5, prices in [1, 10^9], removals usually target an existing price
duplicates: q = 2*10^5, prices in [1, 3]
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

q = rng.randint(1, 20) if mode == "small" else 200_000
high = {"small": 4, "max": 10**9, "duplicates": 3}[mode]

ops = []
seen: list[int] = []
for _ in range(q):
    r = rng.random()
    if r < 0.40:
        x = rng.randint(1, high)
        seen.append(x)
        ops.append(f"add {x}")
    elif r < 0.70:
        if seen and rng.random() < 0.8:
            x = rng.choice(seen)
        else:
            x = rng.randint(1, high)
        ops.append(f"remove {x}")
    elif r < 0.85:
        ops.append("size")
    else:
        ops.append("spread")
print(q)
print("\n".join(ops))
