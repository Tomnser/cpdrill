"""`python gen.py <seed> small|max|negative` prints one input.

small:    T <= 3 tables, n <= 5, affinities in [-3, 3] (many ties)
max:      T = 10 tables of n = 9, affinities in [-10^9, 10^9]; one table rewards the order
          1, 2, ..., n (the very first permutation) and one has all affinities 10^9
negative: T = 10 tables of n in [2, 9], every affinity negative
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]


def matrix(n: int, lo: int, hi: int) -> list[list[int]]:
    w = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            w[i][j] = w[j][i] = rng.randint(lo, hi)
    return w


tables = []
if mode == "small":
    for _ in range(rng.randint(1, 3)):
        tables.append(matrix(rng.randint(1, 5), -3, 3))
elif mode == "max":
    for t in range(10):
        w = matrix(9, -(10**9), 10**9)
        if t == 3:  # the sorted order is the unique best (up to its reversal)
            w = [[10**9 if abs(i - j) == 1 else -(10**9) if i != j else 0 for j in range(9)] for i in range(9)]
        if t == 7:
            w = [[10**9 if i != j else 0 for j in range(9)] for i in range(9)]
        tables.append(w)
else:
    for _ in range(10):
        tables.append(matrix(rng.randint(2, 9), -(10**9), -1))

print(len(tables))
for w in tables:
    print(len(w))
    for row in w:
        print(" ".join(map(str, row)))
