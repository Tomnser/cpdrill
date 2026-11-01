Python's `range(start, stop, step)` produces the values

$$\text{start},\ \text{start} + \text{step},\ \text{start} + 2\cdot\text{step},\ \dots$$

for as long as they are **strictly before** `stop` in the direction of `step`:

- if $\text{step} > 0$, every value $x$ satisfies $x < \text{stop}$;
- if $\text{step} < 0$, every value $x$ satisfies $x > \text{stop}$.

`stop` itself is never produced, and the result is empty when `start` is already at or past
`stop`. For example `range(1, 10, 3)` is `1 4 7`, `range(10, 0, -3)` is `10 7 4 1` and
`range(5, 5, 1)` is empty.

Implement `py_range` (its signature is shown above the statement) returning the values in
order.

The harness reads $q$ queries and prints, for each query, the number of values followed by the
values themselves, on one line.

## Input

The first line contains $q$. Each of the next $q$ lines contains `start stop step`.

## Output

For each query, one line: $k$, then the $k$ values of `py_range(start, stop, step)`.

## Constraints

- $1 \le q \le 10^4$
- $-10^{18} \le \text{start}, \text{stop} \le 10^{18}$
- $1 \le |\text{step}| \le 10^{18}$
- The total number of produced values over all queries is at most $2 \cdot 10^5$.
