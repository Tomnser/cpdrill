## Key idea

Loop on the read itself, and parse each line separately:

```cpp
string line;
while (getline(cin, line)) {
    istringstream in(line);
    long long total = 0, price;
    while (in >> price) total += price;
    cout << total << '\n';
}
```

`getline` returns the stream, which converts to `false` once a read fails at the end of the
input. A last line without a final newline is still read; a final newline does not create an
extra empty line.

## Pitfalls

- **`while (!cin.eof())`.** `eof()` becomes true only *after* a read has hit the end, so the body
  runs once more with an empty line whenever the input ends in `'\n'`. The same bug appears as
  `while (cin) { cin >> x; … }`.
- **Token reading loses lines.** `cin >> x` skips newlines like any whitespace, so it cannot see
  where one receipt ends, and it skips empty lines entirely.
- **Empty lines are data here.** Skipping them drops a receipt.
- **Overflow.** One line can hold $10^6$ prices of $10^9$.

## Related

- Token input until EOF is `while (cin >> x)`; mixing `cin >> n` with a following `getline`
  needs `cin.ignore()` (or `getline` once) to consume the rest of the first line.
- Windows line endings leave a `'\r'` at the end of each line read with `getline`; contest
  judges usually use `'\n'` only.
