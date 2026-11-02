A research station records the temperature of a glacier at $n$ fixed points, numbered $1$ to
$n$; point $i$ currently reads $t_i$ (in thousandths of a degree). Process $q$ operations:

| Operation | Meaning |
|---|---|
| `set i x` | The reading of point $i$ is corrected to $x$. |
| `min l r` | Print the lowest current reading among points $l, l+1, \dots, r$. |

## Input

The first line contains $n$ and $q$. The second line contains $t_1, \dots, t_n$. Each of the
next $q$ lines contains one operation.

## Output

One line for every `min` operation.

## Constraints

- $1 \le n, q \le 2 \cdot 10^5$
- $-10^9 \le t_i, x \le 10^9$
- $1 \le i \le n$, $1 \le l \le r \le n$
