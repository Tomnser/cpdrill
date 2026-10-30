"""Random test generator: `python gen.py <seed> [small|max]` prints one input to stdout."""

import random
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2] if len(sys.argv) > 2 else "small"
bound = 10 if mode == "small" else 10**18
print(rng.randint(-bound, bound), rng.randint(-bound, bound))
