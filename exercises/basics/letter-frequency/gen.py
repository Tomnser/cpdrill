"""`python gen.py <seed> small|max|skewed` prints one line of text.

small:  length <= 12 over a few letters in both cases, digits and punctuation
max:    10^6 random printable characters
skewed: 10^6 characters, almost all of them one letter in mixed case (counts with 6+ digits)
"""

import random
import string
import sys

rng = random.Random(int(sys.argv[1]))
mode = sys.argv[2]
printable = [chr(c) for c in range(32, 127)]

if mode == "small":
    alphabet = "aAbBzZ09 ,.!"
    text = [rng.choice(alphabet) for _ in range(rng.randint(1, 12))]
elif mode == "max":
    text = [rng.choice(printable) for _ in range(10**6)]
else:
    letter = rng.choice(string.ascii_lowercase)
    text = [rng.choice((letter, letter.upper())) if rng.random() < 0.99 else rng.choice(printable)
            for _ in range(10**6)]
pos = rng.randrange(len(text))
text[pos] = rng.choice(string.ascii_letters)  # at least one letter
print("".join(text).rstrip() or "a")
