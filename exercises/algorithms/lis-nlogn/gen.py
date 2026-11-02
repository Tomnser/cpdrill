"""`python gen.py <seed> small|max|plateaus|decoy|rising` prints one input.

small:    n <= 8, altitudes in [-3, 3] (many equal altitudes)
max:      n = 2*10^5, altitudes in [-10^9, 10^9]
plateaus: n = 2*10^5, altitudes in [0, 50]: long runs of equal values
decoy:    n = 2*10^5, a very high photo first, then a long noisy rise below it
rising:   n = 2*10^5, a noisy upward trend (answer in the tens of thousands)
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

if mode == "small":
    h = [rng.randint(-3, 3) for _ in range(rng.randint(1, 8))]
elif mode == "max":
    h = [rng.randint(-(10**9), 10**9) for _ in range(200_000)]
elif mode == "plateaus":
    h = []
    while len(h) < 200_000:
        h += [rng.randint(0, 50)] * rng.randint(1, 2000)
    h = h[:200_000]
elif mode == "decoy":
    h = [10**9] + [i * 1000 + rng.randint(-5000, 5000) for i in range(199_999)]
else:
    h = [i * 10 + rng.randint(-400, 400) for i in range(200_000)]
print(len(h))
print(" ".join(map(str, h)))
