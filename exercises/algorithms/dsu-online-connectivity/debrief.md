## Key idea

A disjoint set union keeps one rooted tree per cluster. `find(x)` walks to the root, and two
servers are connected iff their roots are equal. `unite` hangs one root under the other.
Each root also stores its cluster size.

Two optimizations bring the amortized cost to $O(\alpha(n))$ per operation:

- **path compression**: while walking up, point nodes closer to the root
  (`parent[x] = parent[parent[x]]` in the iterative version);
- **union by size**: attach the smaller tree under the larger one.

## Pitfalls

- **Redundant links.** `link u v` within one cluster must not touch the sizes. Compare roots
  first, otherwise `size` doubles.
- **No optimization at all.** Linking $1\!-\!2, 2\!-\!3, \dots$ in order builds a path. Each
  `find` is then $O(n)$, and $10^5$ queries on it take $10^{10}$ steps. Either optimization alone
  already avoids this. Use both.
- **Recursive `find`** without union by size can recurse $2 \cdot 10^5$ deep before compression
  kicks in. cpdrill links with a large stack, but many judges keep 8 MB. The iterative version
  avoids the question.
- **1-based input**: allocate $n+1$ entries or subtract 1.

## Related

- Kruskal's MST is "sort edges, then `unite` when the roots differ".
- Offline "delete edge" queries: reverse time so that deletions become insertions.
- DSU with rollback (union by size, no compression) for divide and conquer over time.
- Weighted DSU: store an offset to the parent, for example for parity or potential differences.
