"""`python gen.py <seed> small|max|cycle|chain|wide` prints one input.

small: n <= 7, m <= 8 random rules (cycles happen), repeated rules allowed
max:   n = m = 2*10^5, rules a -> b with a < b in a hidden random relabelling (acyclic),
       about 10% of them repeated
cycle: like max, plus one rule closing a long cycle
chain: n = 2*10^5, one chain n -> n-1 -> ... -> 1 (the answer is n, n-1, ..., 1), rules
       shuffled; a scan for the smallest ready course walks the whole array every step
wide:  n = 2*10^5 with 2000 rules from a larger to a smaller course: almost every course is
       ready at once, and FIFO and min-heap orders differ
"""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]

rules: list[tuple[int, int]] = []
if mode == "small":
    n = rng.randint(1, 7)
    for _ in range(rng.randint(0, 8) if n > 1 else 0):
        a, b = rng.sample(range(1, n + 1), 2)
        rules.append((a, b))
        if rng.random() < 0.2:
            rules.append((a, b))
elif mode in ("max", "cycle"):
    n = 200_000
    label = list(range(1, n + 1))
    rng.shuffle(label)
    while len(rules) < 199_999:
        i, j = sorted(rng.sample(range(n), 2))
        rules.append((label[i], label[j]))
        if rng.random() < 0.1:
            rules.append((label[i], label[j]))
    rules = rules[:199_999]
    if mode == "cycle":
        path = sorted(rng.sample(range(n), 1000))
        rules = rules[: 199_999 - 1000]
        rules += [(label[path[k]], label[path[k + 1]]) for k in range(999)]
        rules.append((label[path[-1]], label[path[0]]))
elif mode == "chain":
    n = 200_000
    rules = [(c + 1, c) for c in range(1, n)]
else:
    n = 200_000
    for _ in range(2000):
        a, b = rng.sample(range(1, n + 1), 2)
        rules.append((max(a, b), min(a, b)))  # larger before smaller: acyclic
rng.shuffle(rules)
print(n, len(rules))
print("\n".join(f"{a} {b}" for a, b in rules))
