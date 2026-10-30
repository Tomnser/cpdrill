A marketplace shows a live board of open offers. Every offer has a price, and several offers
may have the same price. Process $q$ operations in order:

| Operation | Meaning |
|---|---|
| `add x` | A new offer with price $x$ appears. |
| `remove x` | **One** offer with price $x$ is withdrawn. If no open offer has price $x$, nothing happens. |
| `size` | Print the number of open offers. |
| `spread` | Print the lowest and the highest open price, separated by a space, or `EMPTY` if there are no open offers. |

## Input

The first line contains $q$. Each of the next $q$ lines contains one operation in the format
above.

## Output

One line for every `size` and every `spread` operation, in order.

## Constraints

- $1 \le q \le 2 \cdot 10^5$
- $1 \le x \le 10^9$
