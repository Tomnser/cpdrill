## Key idea

Sort a copy, drop duplicates, then binary-search each value for its index:

```cpp
vector<int> vals = h;
sort(vals.begin(), vals.end());
vals.erase(unique(vals.begin(), vals.end()), vals.end());
int level = lower_bound(vals.begin(), vals.end(), x) - vals.begin() + 1;
```

$O(n \log n)$ in total. The levels keep the order of the original values but live in
$[1, d]$, small enough to index an array, a Fenwick tree or a segment tree.

## Pitfalls

- **`unique` does not erase.** It moves the distinct elements to the front and returns the new
  end; the size is unchanged and the tail holds leftovers. Always pair it with `erase`, and only
  on a sorted range (it removes *adjacent* duplicates).
- **Without deduplication** `lower_bound` still returns an index, but equal values before `x`
  are counted several times.
- **`find` instead of `lower_bound`** makes every lookup linear.
- 0-based vs 1-based: read the statement.

## Related

- A `map<int, int>` assigned in sorted order compresses too, at a higher constant.
- Compressing the coordinates of all queries together with the data (offline) is the usual
  first step before a Fenwick tree over values ("count elements smaller than x").
- `ranges::sort(vals); auto [b, e] = ranges::unique(vals); vals.erase(b, e);` in C++20.
