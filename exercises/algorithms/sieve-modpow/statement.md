A bank's vault codes are derived from prime numbers. For a request $(n, k)$, let $\pi(n)$ be
the number of primes $p$ with $2 \le p \le n$. The code is

$$\pi(n)^k \bmod (10^9 + 7).$$

By convention $x^0 = 1$ for every $x$, including $x = 0$.

Answer $q$ requests.

## Input

The first line contains $q$. Each of the next $q$ lines contains $n$ and $k$.

## Output

$q$ lines: the code for each request.

## Constraints

- $1 \le q \le 2 \cdot 10^5$
- $1 \le n \le 10^7$
- $0 \le k \le 10^{18}$
