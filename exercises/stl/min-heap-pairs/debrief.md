## Key idea

A min-heap of `(minute free, teller)` pairs gives the next teller in $O(\log k)$:

```cpp
priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<>> pq;
for (int j = 1; j <= k; ++j) pq.emplace(0, j);
auto [start, teller] = pq.top(); pq.pop();
pq.emplace(start + t, teller);
```

Pairs compare by the first member, then the second, so "earliest, then smallest number" is
exactly the pair order. $O((n + k) \log k)$ in total.

## Pitfalls

- **Max-heap by default.** `priority_queue<T>` returns the largest element. `greater<>` (or
  pushing negated keys) turns it into a min-heap.
- **Pair order is the key order.** `(teller, time)` sorts by teller.
- **Overflow.** With one teller, finish times reach $2 \cdot 10^5 \cdot 10^9$.
- **Scanning all tellers** is $O(nk)$.

## Related

- Negating keys (`pq.emplace(-time, -teller)` in a max-heap) works but is easy to get wrong and
  overflows for the minimum `int`.
- The same heap of `(distance, vertex)` with `greater<>` is the core of Dijkstra's algorithm.
- A custom comparator: `auto cmp = [](const T& a, const T& b) { return a.x > b.x; };
  priority_queue<T, vector<T>, decltype(cmp)> pq(cmp);` — note the reversed comparison.
