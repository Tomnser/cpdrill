A hiking map marks $n$ points with altitudes $h_1, \dots, h_n$ (in metres, possibly negative,
possibly repeated). To print it in a few colours, the altitudes are replaced by **levels**: the
lowest altitude that occurs gets level $1$, the next higher altitude that occurs gets level $2$,
and so on. Equal altitudes get the same level.

Print the number of distinct levels, then the level of every point.

## Input

The first line contains $n$. The second line contains $h_1, \dots, h_n$.

## Output

The first line contains the number of distinct altitudes $d$. The second line contains $n$
integers: the levels of the points in input order (each between $1$ and $d$).

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $-10^9 \le h_i \le 10^9$
