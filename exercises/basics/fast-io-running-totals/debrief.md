## Key idea

Two lines at the top of `main` make iostreams fast enough for $10^6$ numbers:

```cpp
ios::sync_with_stdio(false);  // stop syncing with C stdio: cin/cout buffer on their own
cin.tie(nullptr);             // do not flush cout before every read from cin
```

Then keep the total in a `long long` and end lines with `'\n'`.

## Pitfalls

- **Synchronised streams.** By default every `cin >>` and `cout <<` goes through C stdio
  character by character, and cin flushes cout before each read: about 20× slower here.
- **`endl`** writes `'\n'` *and flushes*: one system call per line. Use `'\n'`; the buffer is
  flushed at exit anyway.
- **Overflow.** $|t_i|$ reaches $10^6 \cdot 10^9 = 10^{15}$, far beyond `int`
  ($\approx 2.1 \cdot 10^9$). Three readings of $10^9$ are enough to overflow.
- After `sync_with_stdio(false)`, do not mix `cin`/`cout` with `scanf`/`printf` in the same
  program: their buffers are independent and the output order breaks.

## Related

- `scanf("%lld")` / `printf("%lld\n")` are also fast enough (and exactly what the brute force
  uses), but mismatched format specifiers are a classic silent bug.
- For even larger inputs, read the whole of stdin with `fread` into a buffer and parse digits
  by hand.
