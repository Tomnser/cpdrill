import random
import sys

rng = random.Random(int(sys.argv[1]))
n = rng.randint(1, 5)
print(n)
print(*(rng.randint(-9, 9) for _ in range(n)))
