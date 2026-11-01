## Key idea

One loop whose condition depends on the direction:

```cpp
for (long long x = start; step > 0 ? x < stop : x > stop; x += step) values.push_back(x);
```

The bound is **exclusive** in both directions, and the condition is checked before the first
value, so `start` at or past `stop` gives an empty result without a special case.

## Pitfalls

- **Inclusive bound.** `x <= stop` adds `stop` whenever a value lands exactly on it, e.g.
  `range(0, 9, 3)` would end with 9.
- **Only one direction.** `x < stop` with a negative step is false immediately (empty result)
  or, if `start < stop`, never becomes false.
- **`int` loop variable.** Values reach $\pm 10^{18}$. `x` must be `long long`; so must anything
  computed from it.
- **Overflow in `x += step`.** Here $|x| < 10^{18}$ and $|\text{step}| \le 10^{18}$, so the
  sum stays below $2 \cdot 10^{18} < 9.2 \cdot 10^{18}$. With larger bounds you would test
  `x > stop - step` instead of computing `x + step`.

## Related

- The count is $\lceil (\text{stop} - \text{start}) / \text{step} \rceil$ when positive. In C++
  integer division truncates toward zero, so compute ceilings of positive numbers as
  `(a + b - 1) / b`.
- Half-open ranges `[begin, end)` are the convention of every STL algorithm: `end` is one past
  the last element, `end - begin` is the length, and `[a, a)` is empty.
