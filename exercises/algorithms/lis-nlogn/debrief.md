## Key idea

This is the **longest strictly increasing subsequence**. Keep `ends[k]` = the smallest value
that can end an increasing subsequence of length $k+1$. That array is strictly increasing, and
each new value replaces exactly one entry (or extends the array), found by binary search:

```cpp
auto it = lower_bound(ends.begin(), ends.end(), h);
if (it == ends.end()) ends.push_back(h); else *it = h;
// answer: ends.size()
```

$O(n \log n)$. `ends` is not itself a subsequence of the input, only its length is meaningful
(store indices and parents to reconstruct one).

## Pitfalls

- **Strict vs non-strict.** `lower_bound` gives strictly increasing; `upper_bound` gives
  non-decreasing (equal altitudes would count twice).
- **Greedy fails.** Taking every photo higher than the last one taken gets stuck behind an
  early high photo.
- **Subsequence, not subarray.** Picked photos may skip others; the longest consecutive rising
  run is a different (easier) problem.
- **$O(n^2)$ DP** is correct but $2 \cdot 10^{10}$ steps here.

## Related

- Longest non-decreasing subsequence: `upper_bound`. Longest decreasing: negate the values.
- Minimum number of decreasing sequences to cover the input = LIS length (Dilworth), the idea
  behind patience sorting.
- 2D variants (nesting envelopes): sort by one coordinate, LIS on the other with the right
  tie-break.
