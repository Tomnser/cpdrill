## Key idea

A hash map from hashtag to count; `operator[]` inserts a missing key with value 0, so one
expression counts:

```cpp
int c = ++count[tag];   // count including this occurrence
```

$O(n)$ expected (times the string length). The trending hashtag can be tracked on the fly:
replace it when a count is larger, or equal with a smaller string.

## Pitfalls

- **Off by one.** Print after the increment: the statement includes the current occurrence.
- **Tie-break.** "First to reach the top" is not "alphabetically smallest". Here `zeta` reaches
  2 before `beta`, but `beta` wins.
- **Linear search** over a vector of pairs is $O(n \cdot d)$: with $2 \cdot 10^5$ distinct
  hashtags, $2 \cdot 10^{10}$ string compares.
- `count[tag]` inside a condition (`if (count[x] > 0)`) inserts `x`; use `count.find(x)` or
  `count.contains(x)` (C++20) to test without inserting.

## Related

- `map` keeps keys sorted, $O(\log d)$ per access: iterate it for alphabetical output.
- `unordered_map` can be attacked with keys that collide (anti-hash tests on Codeforces);
  a custom hash with a random seed (splitmix64) prevents it for integer keys.
- `reserve` avoids rehashing when the number of keys is known.
