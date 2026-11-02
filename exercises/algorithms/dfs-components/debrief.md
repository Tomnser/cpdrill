## Key idea

Loop over all islands; each one not yet visited starts a new search that labels its whole
group. With an explicit stack the depth of the graph does not matter:

```cpp
for (int s = 1; s <= n; ++s) {
    if (group[s]) continue;
    int id = ++groups; group[s] = id; stack.push_back(s);
    while (!stack.empty()) {
        int u = stack.back(); stack.pop_back(); ++size[id];
        for (int v : adj[u]) if (!group[v]) group[v] = id, stack.push_back(v);
    }
}
```

$O(n + m)$: every island is pushed once and every route is looked at twice.

## Pitfalls

- **Undirected means both directions.** Push `v` into `adj[u]` *and* `u` into `adj[v]`.
- **Isolated islands** are groups of size 1. Start searches from every island $1..n$, not only
  from route endpoints.
- **Count vertices, not edges.** With cycles, repeated routes and self-loops the number of
  routes in a group says nothing about its size.
- **No adjacency lists.** Scanning the whole route list for neighbours costs $O(m)$ per island.
- Mark when pushing, or an island can be pushed (and counted) several times.

## Related

- A recursive DFS works too when the stack is large enough (judges usually allow it; Windows
  judges with 1 MB stacks do not).
- DSU answers the same question online, while routes are being added.
- The same loop over unvisited starts counts islands in a grid (flood fill).
