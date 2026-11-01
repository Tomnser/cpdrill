A typesetter wants to know how many copies of each letter a text needs. Letters are counted
**case-insensitively** (`A` and `a` are the same letter); digits, spaces and punctuation are
ignored.

Implement `letter_census` (its signature is shown above the statement). It returns, for every
letter that occurs in the text, in alphabetical order, the lowercase letter immediately followed
by its count, all concatenated without separators. For example `"Hello, World!"` gives
`d1e1h1l3o2r1w1`.

The harness reads the text (one line, which may contain spaces) and prints the returned string.

## Input

One line: the text.

## Output

One line: the returned string.

## Constraints

- The text has between $1$ and $10^6$ characters, all printable ASCII (codes 32 to 126).
- The text contains at least one letter.
