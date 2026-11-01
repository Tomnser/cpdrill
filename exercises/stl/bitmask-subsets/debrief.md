## Key idea

$n \le 20$: there are $2^{20} \approx 10^6$ teams, so try them all. A team is a bitmask over
candidates and a skill set is a 60-bit mask, so a team's skills are the OR of its members'
masks. Reusing the team without its lowest member makes each mask $O(1)$:

```cpp
cover[mask] = cover[mask & (mask - 1)] | skills[__builtin_ctz(mask)];
int size = __builtin_popcount(mask);
```

$O(2^n + nm)$; recomputing the OR from scratch for each mask ($O(2^n n)$) is also fast enough.

## Pitfalls

- **`1 << j` is an `int` shift.** For $j \ge 31$ it is undefined behaviour (on ARM it wraps the
  shift amount, on x86 too). Use `1ULL << j` whenever the mask is 64-bit.
- **`__builtin_popcount` truncates** to 32 bits; the 64-bit version is `__builtin_popcountll`.
  Comparing with the full mask (`cover == all`) avoids counting altogether.
- **All 60 bits:** `(1ULL << m) - 1`; `1ULL << 64` would be undefined again.
- **No covering team** has to be detected and printed as `-1`.

## Related

- `mask & -mask` isolates the lowest set bit, `mask & (mask - 1)` clears it,
  `__builtin_ctzll` gives its index.
- Iterating the submasks of `s`: `for (int t = s; t; t = (t - 1) & s)` — $O(3^n)$ over all `s`.
- `bitset<N>` gives `count()`, `test(j)`, shifts and `|`/`&` for any fixed size; C++20 adds
  `std::popcount`, `std::countr_zero` in `<bit>`.
