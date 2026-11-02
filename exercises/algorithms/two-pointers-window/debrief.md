## Key idea

**Two pointers / sliding window.** Because every cost is positive, a stretch that is over budget
stays over budget when it grows. So as the end $r$ moves right, the best start $l$ never moves
left. Move both ends forward only:

```cpp
for (int l = 0, r = 0; r < n; ++r) {
    total += c[r];
    while (total > B) total -= c[l++];
    if (r - l + 1 > best) best = r - l + 1, start = l + 1;   // strict: keeps the leftmost
}
```

Each index enters and leaves the window once: $O(n)$.

## Pitfalls

- **Drop from the front, do not restart.** Starting a new stretch at the segment that broke the
  budget throws away its affordable tail: in `4 1 1 1 2` with $B = 5$ the answer `1 1 1 2` starts
  inside the abandoned stretch.
- **Ties.** A strict `>` keeps the first stretch of the best length.
- **Overflow.** A window of $10^5$ segments at $10^9$ costs $10^{14}$; the budget itself is
  up to $10^{15}$.
- **Restarting from every start** is $O(n^2)$ when affordable stretches are long.
- **Nothing affordable.** The window can be empty ($l = r + 1$); the answer is then `0 0`.

## Related

- With prefix sums, a binary search for the furthest affordable end of each start gives
  $O(n \log n)$ — also valid.
- Since only the *length* matters, `if` instead of `while` also works: an over-budget window then
  slides at constant length and only grows once it is affordable again. It is a valid trick, but
  the window is not always affordable, so do not use its contents.
- With negative costs, the monotonicity breaks: use prefix sums with a monotone deque or a
  sorted structure instead.
- Same pattern: longest substring with at most $k$ distinct characters, smallest window
  containing all required items.
