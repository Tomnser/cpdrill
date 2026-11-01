## Key idea

All three answers are folds over the periods, each with its neutral start value:

```cpp
long long total = accumulate(p.begin(), p.end(), 0LL);          // 0LL, not 0
long long tick  = accumulate(p.begin(), p.end(), 0LL,
                             [](long long g, long long x) { return gcd(g, x); });  // gcd(0, x) = x
```

The lcm is folded by hand so that overflow is detected **before** it happens:

```cpp
long long part = sync / gcd(sync, x);
if (part > LIMIT / x) → answer -1;      // part * x would exceed LIMIT
sync = part * x;
```

## Pitfalls

- **`accumulate(…, 0)`** sums in `int`, the type of the initial value, whatever the element type.
- **`a * b / gcd(a, b)`** overflows before the division; `a / gcd(a, b) * b` does not (when the
  result fits).
- **Checking after multiplying** is too late: signed overflow is undefined, and in practice the
  wrapped value can look small and positive.
- **gcd fold from 1** always gives 1; the neutral element of gcd is 0.

## Related

- `std::gcd`/`std::lcm` live in `<numeric>` (C++17). `std::lcm` does not detect overflow.
- `iota(v.begin(), v.end(), 0)` fills 0, 1, 2, …; `partial_sum(a.begin(), a.end(), pre.begin() + 1,
  plus<long long>())` builds prefix sums (again: the accumulation type).
- `__int128` makes the overflow check trivial on GCC; it has no `cin`/`cout` support.
- `__builtin_mul_overflow(a, b, &r)` returns whether `a * b` overflowed.
