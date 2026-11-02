## Key idea

A Fenwick tree stores, at index $i$, the sum of the `i & -i` elements ending at $i$ (the lowest
set bit of $i$ is the length). A point update touches $O(\log n)$ cells going up, a prefix
sum reads $O(\log n)$ cells going down:

```cpp
void add(int i, long long d) { for (; i <= n; i += i & -i) tree[i] += d; }
long long prefix(int i) { long long s = 0; for (; i > 0; i -= i & -i) s += tree[i]; return s; }
// sum l r = prefix(r) - prefix(l - 1)
```

$O((n + q) \log n)$; building by $n$ adds is fine here (an $O(n)$ build also exists).

## Pitfalls

- **1-based indices.** At $i = 0$, `i & -i` is 0: `add(0, …)` never terminates and
  `prefix(0)` contributes nothing.
- **`prefix(l - 1)`**, not `prefix(l)`: the range includes $l$.
- **Overflow.** Shelves start at up to $10^9$ and every add can add $10^9$ more.
- **A plain array** makes each `sum` $O(n)$; a prefix-sum array makes each `add` $O(n)$.

## Related

- Range update + point query: a Fenwick tree over the difference array.
- Range update + range query: two Fenwick trees.
- Counting inversions / "how many earlier values are smaller": Fenwick over compressed values.
- `lower_bound` on prefix sums in $O(\log n)$ by descending powers of two.
