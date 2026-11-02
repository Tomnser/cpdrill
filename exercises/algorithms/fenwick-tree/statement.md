A warehouse has $n$ shelves in a row, numbered $1$ to $n$; shelf $i$ starts with $a_i$ items.
The ledger processes $q$ operations in order:

| Operation | Meaning |
|---|---|
| `add i x` | $x$ items are added to shelf $i$ ($x < 0$ means items are taken away). |
| `sum l r` | Print the total number of items on shelves $l, l+1, \dots, r$. |

Shelves may go negative on paper (back-orders); just keep the arithmetic.

## Input

The first line contains $n$ and $q$. The second line contains $a_1, \dots, a_n$. Each of the
next $q$ lines contains one operation.

## Output

One line for every `sum` operation: the total.

## Constraints

- $1 \le n, q \le 2 \cdot 10^5$
- $-10^9 \le a_i, x \le 10^9$
- $1 \le i \le n$, $1 \le l \le r \le n$
