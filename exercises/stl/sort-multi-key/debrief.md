## Key idea

Sort once with a lambda that compares key by key and returns on the first difference:

```cpp
sort(teams.begin(), teams.end(), [](const Team& a, const Team& b) {
    if (a.solved != b.solved) return a.solved > b.solved;     // descending
    if (a.penalty != b.penalty) return a.penalty < b.penalty; // ascending
    return a.name < b.name;
});
```

$O(n \log n)$ comparisons, each $O(1)$ apart from the name compare.

## Pitfalls

- **Missing tie-break.** `std::sort` is not stable: equal elements end up in any order. Every key
  in the statement has to appear in the comparator (or use `stable_sort` and rely on input
  order, which is not what the statement asks for here).
- **`||` between keys** lets a later key override an earlier one. A later key may only decide
  when all earlier keys are equal.
- **`<=` in a comparator** breaks the strict weak ordering (`cmp(a, a)` must be false); with
  many equal elements `std::sort` can run off the end of the array.
- **Overflow.** $p_i \le 10^{12}$ needs `long long`; reading it into an `int` fails the stream.

## Related

- The same order as a tuple: `return tuple(-a.solved, a.penalty, a.name) < tuple(-b.solved, b.penalty, b.name);`
  (`tie` cannot be used with `-a.solved`, a temporary).
- `sort(…, greater<>())` for a single descending key; `ranges::sort(teams, {}, &Team::penalty)`
  sorts by a projection.
