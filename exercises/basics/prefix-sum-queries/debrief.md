## Key idea

Precompute `pre[i] = a[0] + … + a[i-1]` with `pre[0] = 0` (size $n+1$). The 1-indexed range
$[l, r]$ is then `pre[r] - pre[l-1]`, one subtraction per query: $O(n + q)$ in total.

## Pitfalls

- **Overflow.** A sum can reach $2 \cdot 10^5 \cdot 10^9 = 2 \cdot 10^{14}$. `pre` must be
  `vector<long long>`, and `pre[i] + a[i]` must be computed in `long long` (it is, because
  `pre[i]` is already `long long`).
- **Off by one.** The extra leading zero is what makes `pre[r] - pre[l-1]` work for $l = 1$
  without a special case. Mixing 0- and 1-based indices is the classic bug here.
- **Recomputing.** A loop from $l$ to $r$ per query is $O(nq) = 4 \cdot 10^{10}$ in the worst
  case.

## Related

- `std::partial_sum(a.begin(), a.end(), pre.begin() + 1, std::plus<long long>())` builds the same
  array. The explicit `plus<long long>` matters: otherwise the accumulation happens in `int`.
- 2D prefix sums: `S[i][j] = a[i][j] + S[i-1][j] + S[i][j-1] - S[i-1][j-1]`.
- Difference arrays are the inverse: $O(1)$ range *updates*, then one prefix pass.
