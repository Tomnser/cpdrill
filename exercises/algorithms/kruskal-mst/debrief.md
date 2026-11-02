## Key idea

This is a **minimum spanning tree**. Kruskal's algorithm sorts the cables by cost and keeps
each one that joins two different components; a DSU (union-find) answers "same component?"
and merges in almost $O(1)$:

```cpp
sort(cables.begin(), cables.end());           // (cost, u, v)
for (auto [c, u, v] : cables)
    if (dsu.unite(u, v)) total += c, ++used;  // unite returns false inside one component
answer = used == n - 1 ? total : -1;
```

Why greedy works: for any split of the villages into two sides, the cheapest cable crossing it
is in some minimum spanning tree (cut property). $O(m \log m)$ for the sort.

## Pitfalls

- **Cycle check.** The $n-1$ cheapest cables may close a loop; a cable inside one component
  is skipped, never paid for.
- **Disconnected input.** Fewer than $n-1$ successful unions means some village stays cut off:
  print `-1`.
- **Overflow.** $(n-1) \cdot 10^9 \approx 2 \cdot 10^{14}$.
- **DSU without optimisations.** Cables sorted along a path build a chain of parent pointers;
  each later lookup walks it. Path compression and union by size are both one line.

## Related

- Prim's algorithm (heap, $O(m \log n)$; or $O(n^2)$ for dense graphs) grows one tree from a
  vertex instead.
- Maximum spanning tree: sort descending. Minimum bottleneck path: its largest edge lies on the
  MST.
- The same DSU appears in "Server cluster links".
