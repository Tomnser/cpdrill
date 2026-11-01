"""`python gen.py <seed> small|max|one-teller|equal-times` prints one input.

small:       n, k <= 6, times in [1, 4] (many ties between tellers)
max:         n = k = 2*10^5, times in [1, 10^9]
one-teller:  n = 2*10^5, k = 1, every time 10^9 (finish times reach 2*10^14)
equal-times: n = 2*10^5, k in [2, 1000], all times equal (every pick is a tie)
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    n, k = rng.randint(1, 6), rng.randint(1, 6)
    t = [rng.randint(1, 4) for _ in range(n)]
elif mode == "max":
    n = k = 200_000
    t = [rng.randint(1, 10**9) for _ in range(n)]
elif mode == "one-teller":
    n, k = 200_000, 1
    t = [10**9] * n
else:
    n, k = 200_000, rng.randint(2, 1000)
    t = [rng.randint(1, 10**9)] * n
print(n, k)
print(" ".join(map(str, t)))
