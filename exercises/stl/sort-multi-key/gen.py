"""`python gen.py <seed> small|max|ties` prints one input.

small: n <= 8, solved in [0, 2], penalty in [0, 3] (many ties at every level)
max:   n = 2*10^5, solved in [0, 15], penalty up to 10^12
ties:  n = 2*10^5, solved in [0, 2], penalty in [0, 3] (the name decides most comparisons)
"""

import random
import string
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

n = rng.randint(1, 8) if mode == "small" else 200_000
names: set[str] = set()
while len(names) < n:
    length = rng.randint(1, 3) if mode == "small" else rng.randint(1, 10)
    names.add("".join(rng.choice(string.ascii_lowercase[:4] if mode == "small" else string.ascii_lowercase) for _ in range(length)))
order = sorted(names)
rng.shuffle(order)
print(n)
for name in order:
    if mode == "max":
        s, p = rng.randint(0, 15), rng.randint(0, 10**12)
    else:
        s, p = rng.randint(0, 2), rng.randint(0, 3)
    print(name, s, p)
