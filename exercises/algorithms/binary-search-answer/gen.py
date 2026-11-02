"""`python gen.py <seed> small|max|one-scribe|giant-book|uneven` prints one input.

small:      n <= 8, k <= n, pages in [1, 10]
max:        n = 2*10^5, k random, pages in [1, 10^9]
one-scribe: n = 2*10^5, k = 1, every book 10^9 (the answer is 2*10^14)
giant-book: n = 2*10^5, k = n / 2, one book of 10^9 pages among books of 1..100 pages
uneven:     n = 2*10^5, k = 1000, pages in [1, 10^9] with long runs of huge and tiny books
            (the even share total / k is far from achievable)
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n = rng.randint(1, 8)
    k = rng.randint(1, n)
    a = [rng.randint(1, 10) for _ in range(n)]
elif mode == "max":
    n = 200_000
    k = rng.randint(1, n)
    a = [rng.randint(1, 10**9) for _ in range(n)]
elif mode == "one-scribe":
    n, k = 200_000, 1
    a = [10**9] * n
elif mode == "giant-book":
    n = 200_000
    k = n // 2
    a = [rng.randint(1, 100) for _ in range(n)]
    a[rng.randrange(n)] = 10**9
else:
    n, k = 200_000, 1000
    a = []
    while len(a) < n:
        run = rng.randint(1, 5000)
        size = rng.choice([(10**8, 10**9), (1, 1000)])
        a += [rng.randint(*size) for _ in range(run)]
    a = a[:n]
print(n, k)
print(" ".join(map(str, a)))
