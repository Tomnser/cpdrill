## Key idea

All moves cost 1, so a breadth-first search from `S` reaches every cell for the first time
along a shortest path. Keep `dist` per cell (`-1` = not reached), mark a cell when it is
**pushed**, and stop when `T` leaves the queue:

```cpp
dist[sr][sc] = 0; q.emplace(sr, sc);
while (!q.empty()) {
    auto [r, c] = q.front(); q.pop();
    for (int d = 0; d < 4; ++d) {
        int nr = r + dr[d], nc = c + dc[d];
        if (outside || wall || dist[nr][nc] != -1) continue;
        dist[nr][nc] = dist[r][c] + 1;
        q.emplace(nr, nc);
    }
}
```

$O(RC)$: every cell is pushed at most once and looks at four neighbours.

## Pitfalls

- **DFS is not shortest.** A stack instead of a queue visits cells along whatever path it
  happens to take first; the distance it records is a path length, not the minimum.
- **Moves vs cells.** `S` is at distance 0; starting it at 1 counts the cells on the path.
- **Unreachable target.** `T` behind shelves must give `-1`, so "not reached" needs its own
  value, distinct from every real distance.
- **Repeated relaxation** (sweep all cells until nothing changes) is correct but needs one sweep
  per step of the longest path: on a winding maze, $5 \cdot 10^5$ sweeps of $10^6$ cells.

## Related

- Multi-source BFS: push every source with distance 0 at the start.
- 0-1 BFS (a deque: cost-0 edges to the front, cost-1 to the back) handles two edge weights;
  for general non-negative weights use Dijkstra.
- Store the predecessor of each cell to reconstruct the path itself.
