"""`python gen.py <seed> small|max|high-skills|impossible` prints one input.

small:       n <= 6, m <= 6, each skill bit set with probability 1/3
max:         n = 20, m = 60, sparse skills, so the smallest team is large
high-skills: n = 20, m = 60; skills 40..59 are each held by exactly one candidate, so the low
             32 bits alone are covered far earlier than all 60
impossible:  n = 20, m = 60, skill 59 is held by nobody
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n, m = rng.randint(1, 6), rng.randint(1, 6)
    rows = [[rng.random() < 1 / 3 for _ in range(m)] for _ in range(n)]
else:
    n, m = 20, 60
    rows = [[rng.random() < 0.12 for _ in range(m)] for _ in range(n)]
    for j in range(m):  # make sure every skill exists somewhere
        rows[rng.randrange(n)][j] = True
    if mode == "high-skills":
        for j in range(40, 60):
            owner = rng.randrange(n)
            for i in range(n):
                rows[i][j] = i == owner
    if mode == "impossible":
        for row in rows:
            row[59] = False

print(n, m)
for row in rows:
    print("".join("1" if bit else "0" for bit in row))
