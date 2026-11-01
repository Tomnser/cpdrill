"""`python gen.py <seed> small|max|wide` prints one input (always ending with a newline).

small: up to 6 lines of up to 4 prices in [-9, 9]; about a third of the lines are empty
max:   2*10^5 lines, 10^6 prices in [-10^9, 10^9] in total, some empty lines
wide:  a few long lines of prices near 10^9 (each total passes 2^31), plus empty lines
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

lines: list[list[int]] = []
if mode == "small":
    for _ in range(rng.randint(1, 6)):
        k = 0 if rng.random() < 0.33 else rng.randint(1, 4)
        lines.append([rng.randint(-9, 9) for _ in range(k)])
elif mode == "max":
    lines = [[] for _ in range(200_000)]
    for _ in range(10**6):
        lines[rng.randrange(200_000)].append(rng.randint(-(10**9), 10**9))
else:
    for _ in range(20):
        k = 0 if rng.random() < 0.2 else rng.randint(1000, 50_000)
        lines.append([rng.randint(9 * 10**8, 10**9) for _ in range(k)])
print("\n".join(" ".join(map(str, line)) for line in lines))
