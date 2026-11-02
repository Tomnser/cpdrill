## Key idea

With non-negative road times, the unsettled junction with the smallest tentative time is final:
no detour through slower junctions can beat it. Dijkstra settles junctions in that order with a
min-heap, and lazily skips outdated heap entries:

```cpp
dist[1] = 0; pq.emplace(0, 1);
while (!pq.empty()) {
    auto [d, u] = pq.top(); pq.pop();
    if (d > dist[u]) continue;          // stale entry
    for (auto [v, w] : adj[u])
        if (d + w < dist[v]) dist[v] = d + w, pq.emplace(dist[v], v);
}
```

$O((n + m) \log m)$.

## Pitfalls

- **Overflow.** $2 \cdot 10^5$ roads of $10^9$: distances and heap keys must be `long long`.
- **The stale check is not optional.** Without it, a junction improved $k$ times is expanded $k$
  times; a hub with $10^5$ roads improved $10^5$ times costs $10^{10}$.
- **Settled on pop, not on push.** The first time a junction is reached is not necessarily
  the fastest (that is BFS reasoning, valid only for equal weights).
- **Unreachable junctions** keep the sentinel; print `-1`, not `LLONG_MAX`.
- Do not initialise `INF` as `1e18` in an `int`, and never add to `INF` (`INF + w` overflows):
  the check `d + w < dist[v]` only ever adds to a real distance.

## Related

- Negative edges break Dijkstra: use Bellman-Ford ($O(nm)$) or SPFA.
- Path reconstruction: store `parent[v] = u` when relaxing.
- Dense graphs ($m \approx n^2$): the $O(n^2)$ array version without a heap is faster.
- 0-1 BFS for weights in $\{0, 1\}$.
