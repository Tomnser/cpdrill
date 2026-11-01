"""`python gen.py <seed> small|max|big-lcm` prints one input.

small:   n <= 6, periods in [1, 12]
max:     n = 2*10^5, periods in [1, 10^9] (the sum passes 2^31; the lcm is huge, so -1)
big-lcm: n = 2*10^5 periods that are multiples of two large primes, reshuffled, so the lcm is
         their product, close to 10^18; the gcd is a random small factor
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]
PRIMES = [999_999_937, 999_999_929, 999_999_893, 999_999_883, 999_999_797]

if mode == "small":
    p = [rng.randint(1, 12) for _ in range(rng.randint(1, 6))]
elif mode == "max":
    p = [rng.randint(1, 10**9) for _ in range(200_000)]
else:
    a, b = rng.sample(PRIMES, 2)
    p = [rng.choice((a, b)) for _ in range(200_000)]
    p[0], p[1] = a, b
    rng.shuffle(p)
print(len(p))
print(" ".join(map(str, p)))
