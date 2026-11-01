## Key idea

A letter becomes an array index with `c - 'a'` after lower-casing it, so one pass fills a
26-element counter and a second pass over the alphabet builds the answer in order:

```cpp
array<int, 26> count{};
for (unsigned char c : text)
    if (isalpha(c)) ++count[tolower(c) - 'a'];
```

## Pitfalls

- **`'0' + count`** is a single character, a digit only for counts 0–9. Numbers are converted
  with `to_string` (or written to an `ostringstream`).
- **Case.** `tolower` before indexing, or capitals are lost (or index out of range).
- **Filter first.** `c - 'a'` for a digit or a space is negative: check `isalpha` before using
  it as an index. `isalnum` lets digits through.
- **Recounting.** Calling `count`/`count_if` over the whole string for each character is
  $O(n^2)$: $10^{12}$ steps here.
- `isalpha`/`tolower` take an `int` that must be representable as `unsigned char` (or EOF);
  iterate with `unsigned char` to stay safe on texts with bytes above 127.

## Related

- `'a' + i` back to a letter, `c - '0'` from a digit character to its value.
- Anagram checks compare two such count arrays; sliding-window anagram search updates one in
  $O(1)$ per step.
- `map<char, int>` works for any alphabet but keeps keys sorted at $O(\log k)$ per update.
