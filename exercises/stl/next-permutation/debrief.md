## Key idea

$n \le 9$ means $9! = 362\,880$ orders: try them all. Start from the sorted order and let
`next_permutation` walk through every permutation in lexicographic order:

```cpp
vector<int> p(n);
iota(p.begin(), p.end(), 0);
do {
    long long total = …;
    if (total > best) best = total, best_p = p;
} while (next_permutation(p.begin(), p.end()));
```

Because the order is lexicographic and the update uses a strict `>`, the first optimum found
is the lexicographically smallest. $O(n! \cdot n)$ per table.

## Pitfalls

- **`while` instead of `do … while`** skips the starting order, which can be the only optimum
  (and for $n = 1$ evaluates nothing).
- **Start sorted.** `next_permutation` returns `false` after the lexicographically largest
  order; started from an unsorted vector, it visits only the permutations after it.
- **`>=`** keeps the *last* optimum. Here every arrangement ties with its reversal.
- **Initial best.** All happiness values can be negative: start from `LLONG_MIN` (or from the
  first evaluated order), not 0.
- **Overflow.** 8 neighbours × $10^9$.

## Related

- `next_permutation` handles duplicates: on a sorted `{1, 1, 2}` it visits each distinct order
  once (3 instead of 6).
- `prev_permutation` walks backwards from the largest order.
- Beyond $n \approx 11$, bitmask DP over subsets ($O(2^n n^2)$, as in TSP) replaces brute force.
