## Key idea

Two classic tools:

1. **Sieve of Eratosthenes** up to $10^7$, then prefix counts `primes_upto[n]`, so $\pi(n)$ is a
   lookup: $O(N \log \log N)$ once.
2. **Binary exponentiation** for $x^k \bmod p$ in $O(\log k)$:

```cpp
long long power(long long b, long long e) {
    long long r = 1; b %= MOD;
    for (; e > 0; e >>= 1) {
        if (e & 1) r = r * b % MOD;
        b = b * b % MOD;
    }
    return r;
}
```

## Pitfalls

- **Products in 64 bits.** Both factors are below $10^9 + 7$, so a product is below $\approx
  10^{18}$: fine in `long long`, overflow in `int`.
- **$\le n$, not $< n$.** For prime $n$ the count includes $n$.
- **1 is not prime** (and neither is 0): mark both before sieving.
- **$k$ up to $10^{18}$.** Multiplying $k$ times is hopeless; square and multiply per bit.
- **Trial division per query** costs $O(n \sqrt n)$.
- Sieve inner loop from $p^2$ with `long long` (or a guard): $p \cdot p$ overflows `int` for
  larger limits.

## Related

- Linear sieve: also yields the smallest prime factor of every number, for $O(\log n)$
  factorisation.
- Modular inverse by Fermat: $a^{p-2} \bmod p$ for prime $p$.
- Segmented sieve for primes in $[L, R]$ with large $R$.
