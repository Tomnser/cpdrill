## Key idea

Sort once ($O(n \log n)$), then each query is two binary searches ($O(\log n)$):

```cpp
auto first = lower_bound(v.begin(), v.end(), l);  // first price >= l
auto last  = upper_bound(v.begin(), v.end(), r);  // first price >  r
answer = l > r ? 0 : last - first;
```

## Pitfalls

- **Which bound for which end.** `lower_bound(x)` points at the first element `>= x`,
  `upper_bound(x)` at the first `> x`. For a closed range $[l, r]$ the start is `lower_bound(l)`
  and the end `upper_bound(r)`; swapping either one drops the products priced exactly at a
  bound.
- **Reversed bounds.** With $l > r$, `last - first` can be negative.
- **Scanning.** $O(nq)$ is $4 \cdot 10^{10}$ here.
- Binary search on an unsorted vector compiles and runs, and gives nonsense.

## Related

- Count `< x`: `lower_bound(x) - begin`; count `<= x`: `upper_bound(x) - begin`;
  `equal_range(x)` returns both bounds at once.
- On a `set`/`multiset` use the member `s.lower_bound(x)`: `std::lower_bound` on set iterators
  is linear. Distances in a `multiset` are linear too; use a sorted vector or an order-statistics
  tree to count.
- Binary search on the answer generalises this to any monotone predicate.
