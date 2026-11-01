## Key idea

Turn the priorities into a tuple key — student ascending, score **descending**, subject
ascending — and sort once. Negating the score reverses only that key:

```cpp
vector<tuple<string, long long, string>> rows;   // (student, -score, subject)
sort(rows.begin(), rows.end());
const auto& [student, neg_best, best_subject] = rows[i];   // first row of a group = best
```

Then one pass over each group of equal students gives the best record (the first row) and the
total. $O(n \log n)$.

## Pitfalls

- **The order of the tuple members is the priority.** `(student, subject, score)` makes the
  subject decide before the score.
- **Descending keys:** negate a numeric key, or write a lambda comparator; `greater<>` would
  reverse *every* key.
- **Overflow.** One student can have $2 \cdot 10^5$ records of $10^9$.
- `auto [a, b, c] = t;` copies; `auto& [a, b, c] = t;` binds references (needed to fill the
  tuples while reading, as in the solution).

## Related

- `tie(a.x, a.y) < tie(b.x, b.y)` compares members without copying, inside a lambda comparator;
  it cannot hold `-a.y` (a temporary), `make_tuple`/`tuple(...)` can.
- Structured bindings work for `pair`, `tuple`, arrays and plain structs, and in range-for:
  `for (auto& [key, value] : my_map)`.
- `ranges::sort(rows, {}, [](auto& r) { return tuple(get<0>(r), -get<1>(r)); })` sorts by a
  projection (C++20).
