## Key idea

Minimum has no inverse, so prefix tricks fail: the query has to be assembled from blocks that
exactly cover $[l, r]$. A segment tree stores the minimum of every block in a binary tree;
the iterative version keeps the leaves at `n + i` and walks the two borders upwards:

```cpp
void set(int i, int v) { for (t[i += n] = v; i > 1; i /= 2) t[i / 2] = min(t[i], t[i ^ 1]); }
int query(int l, int r) {          // [l, r)
    int best = INT_MAX;            // neutral element of min
    for (l += n, r += n; l < r; l /= 2, r /= 2) {
        if (l & 1) best = min(best, t[l++]);
        if (r & 1) best = min(best, t[--r]);
    }
    return best;
}
```

$O(\log n)$ per operation, $2n$ memory, any $n$ (no power of two needed).

## Pitfalls

- **Neutral element.** Start from $+\infty$, not 0.
- **Half-open vs closed.** Decide once: this query is $[l, r)$, so the closed range $[l, r]$ of
  the statement is `query(l - 1, r)`.
- **A correction replaces the value.** Writing `min(old, new)` at the leaf only ever lowers it.
- **Scanning** each range is $O(n)$ per query.

## Related

- Any associative operation works: sum, max, gcd, (value, index) pairs for argmin.
- Range updates need lazy propagation (recursive tree, size $4n$).
- Static array: a sparse table answers min in $O(1)$ after $O(n \log n)$ preprocessing.
