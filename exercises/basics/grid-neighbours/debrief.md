## Key idea

List the directions once and loop over them:

```cpp
const int dr[] = {-1, 1, 0, 0, -1, -1, 1, 1};
const int dc[] = {0, 0, -1, 1, -1, 1, -1, 1};
for (int d = 0; d < k; ++d) {
    int nr = r + dr[d], nc = c + dc[d];
    if (nr < 0 || nr >= R || nc < 0 || nc >= C) continue;
    …
}
```

Ordering the four side neighbours first means "4 or 8 neighbours" is just the loop bound.

## Pitfalls

- **Bounds before access.** Check `0 <= nr < R` and `0 <= nc < C` *before* reading
  `grid[nr][nc]`. Off-by-one checks (`nr > 0`) silently skip the first row or column.
- **Typos in the offset arrays.** A duplicated pair is easy to miss when reading; drawing the
  3×3 window once and checking that all eight offsets appear exactly once is worth the time.
- `'0' + mines` is an `int`; cast it back to `char` when storing it.

## Related

- Knight moves, hexagonal grids and 3D grids use the same pattern with other offset tables.
- BFS/DFS on grids (flood fill, shortest path with walls) iterates neighbours exactly like this.
- A border of sentinel cells (pad the grid to $(R+2) \times (C+2)$) removes the bounds check.
