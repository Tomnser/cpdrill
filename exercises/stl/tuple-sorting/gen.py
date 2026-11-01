"""`python gen.py <seed> small|max|one-student|ties` prints one input.

small:       n <= 8, 3 students, 3 subjects, scores in [0, 3] (ties for the best score)
max:         n = 2*10^5, about 5000 students, scores in [0, 10^9]
one-student: n = 2*10^5 records of one student, scores near 10^9 (the total passes 2^31)
ties:        n = 2*10^5, about 1000 students, scores in [0, 2] over 26 subjects
"""

import random
import string
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]


def word() -> str:
    return "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(1, 10)))


if mode == "small":
    students, subjects, n, high = ["ann", "bob", "al"], ["math", "art", "bio"], rng.randint(1, 8), 3
elif mode == "max":
    students, subjects, n, high = [word() for _ in range(5000)], [word() for _ in range(40)], 200_000, 10**9
elif mode == "one-student":
    students, subjects, n, high = [word()], [word() for _ in range(40)], 200_000, 10**9
else:
    students, subjects, n, high = [word() for _ in range(1000)], list(string.ascii_lowercase), 200_000, 2

print(n)
for _ in range(n):
    low = 9 * 10**8 if mode == "one-student" else 0
    print(rng.choice(students), rng.choice(subjects), rng.randint(low, high))
