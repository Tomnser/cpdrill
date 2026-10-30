## Key idea

`std::multiset<int>` keeps the prices sorted with duplicates. Then each operation is
$O(\log n)$ and the extremes are `*ms.begin()` and `*ms.rbegin()`.

```cpp
auto it = ms.find(x);
if (it != ms.end()) ms.erase(it);   // removes exactly one copy
```

## Pitfalls

- `ms.erase(x)` removes **every** copy of `x`. It returns how many it removed.
- `ms.erase(ms.find(x))` when `x` is absent erases `end()`. That is undefined behaviour: it may
  crash, or it may silently corrupt the tree. Run with sanitizers to see it.
- `spread` on an empty board: `*ms.begin()` on an empty set is undefined behaviour too.
- `*ms.end()` is not the maximum. Use `*ms.rbegin()` or `*prev(ms.end())`.

## Related

- `ms.count(x)` is $O(\log n + k)$, where $k$ is the number of copies. To count often, keep a
  `map<int, int>` of multiplicities instead.
- A `map<int, int>` of price → count also solves this exercise: `begin()->first` and
  `rbegin()->first` are the extremes, and you erase a key when its count drops to 0.
- `__gnu_pbds::tree` adds "k-th smallest" and "rank of x" queries.
