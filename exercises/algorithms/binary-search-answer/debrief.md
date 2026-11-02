## Key idea

**Binary search on the answer.** Checking a proposed limit $L$ is easy: walk the shelf and
start a new scribe whenever the next book would push the current one over $L$ (greedy: giving
a scribe as many books as fit never hurts). And feasibility is **monotone**: if $L$ works,
$L + 1$ works. So search the smallest feasible $L$ in $[\max a_i, \sum a_i]$:

```cpp
long long lo = *max_element(a.begin(), a.end()), hi = accumulate(a.begin(), a.end(), 0LL);
while (lo < hi) {
    long long mid = lo + (hi - lo) / 2;
    if (feasible(mid)) hi = mid; else lo = mid + 1;
}
```

$O(n \log \sum a_i)$, about $2 \cdot 10^5 \cdot 48$ steps.

## Pitfalls

- **Bounds.** Below the largest book nothing is feasible; if `lo` starts lower, the greedy check
  must reject a book larger than the limit, or it reports success.
- **Off by one.** Keep one invariant (here: `hi` feasible, everything below `lo` infeasible)
  and update exactly by it. `hi = mid - 1` on success can jump over the answer.
- **Overflow.** One scribe may copy $2 \cdot 10^{14}$ pages; `accumulate` needs `0LL`.
- **The even share is a lower bound, not the answer**: books cannot be rearranged or split.
- **Linear search** over limits is $O(\sum a_i)$ checks.

## Related

- The same pattern: "minimise the maximum" / "maximise the minimum" with a monotone check —
  aggressive cows, capacity to ship packages in $D$ days, minimum time for $k$ machines.
- On real-valued answers, run a fixed number of iterations (e.g. 100) instead of `lo < hi`.
- `std::partition_point` performs the search on a range given a predicate.
