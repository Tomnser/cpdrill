"""`python gen.py <seed> small|distinct|max` prints one input.

small:    n <= 10 over the hashtags a, b, c, ab (frequent ties for the top count)
distinct: n = 2*10^5 random hashtags, almost all distinct
max:      n ~ 2*10^5 over about 2000 hashtags; two of them tie for the top count, and the
          alphabetically larger one reaches it first
"""

import random
import string
import sys
from collections import Counter

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]


def word() -> str:
    return "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(1, 10)))


if mode == "small":
    tags = [rng.choice(["a", "b", "c", "ab"]) for _ in range(rng.randint(1, 10))]
elif mode == "distinct":
    tags = [word() for _ in range(200_000)]
else:
    pool = sorted({word() for _ in range(2000)})
    tags = [rng.choice(pool) for _ in range(196_000)]
    smaller, larger = sorted(rng.sample(pool, 2))
    counts = Counter(tags)
    top = max(counts.values()) + 100
    for _ in range(top - counts[larger]):
        tags.insert(rng.randrange(len(tags) // 2), larger)
    tags += [smaller] * (top - counts[smaller])
print(len(tags))
print(" ".join(tags))
