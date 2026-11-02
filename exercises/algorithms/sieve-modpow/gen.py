"""`python gen.py <seed> small|max|primes` prints one input.

small:  q <= 8, n in [1, 30], k in [0, 6]
max:    q = 2*10^5, n in [1, 10^7] (some exactly 10^7), k in [0, 10^18]
primes: q = 2*10^5, n is a prime (often large), k large
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]
LARGE_PRIMES = [9_999_991, 9_999_973, 9_999_971, 9_999_943, 9_999_937, 2, 3, 5, 7, 11, 13]

if mode == "small":
    queries = [(rng.randint(1, 30), rng.randint(0, 6)) for _ in range(rng.randint(1, 8))]
elif mode == "max":
    queries = []
    for _ in range(200_000):
        n = 10**7 if rng.random() < 0.05 else rng.randint(1, 10**7)
        queries.append((n, rng.randint(0, 10**18)))
else:
    queries = [(rng.choice(LARGE_PRIMES), rng.randint(10**17, 10**18)) for _ in range(200_000)]
print(len(queries))
print("\n".join(f"{n} {k}" for n, k in queries))
