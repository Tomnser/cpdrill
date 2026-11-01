"""`python gen.py <seed> small|line|max` prints one input.

small: R, C <= 5, random mine density, k random
line:  a single row or a single column of length 1000 (border checks on both sides)
max:   R = C = 1000, k random, mine density random in [0.05, 0.6]
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    rows, cols = rng.randint(1, 5), rng.randint(1, 5)
elif mode == "line":
    rows, cols = (1, 1000) if rng.random() < 0.5 else (1000, 1)
else:
    rows = cols = 1000
k = rng.choice([4, 8])
density = rng.uniform(0.05, 0.6)
print(rows, cols, k)
for _ in range(rows):
    print("".join("*" if rng.random() < density else "." for _ in range(cols)))
