An online shop lists $n$ products with prices $a_1, \dots, a_n$ (several products may cost the
same). Customers set a price filter: query $j$ asks how many products cost at least $l_j$ and
at most $r_j$.

A customer may set the bounds the wrong way round ($l_j > r_j$); then no product matches.

## Input

The first line contains $n$ and $q$. The second line contains $a_1, \dots, a_n$. Each of the
next $q$ lines contains $l_j$ and $r_j$.

## Output

$q$ lines: the number of products with $l_j \le a_i \le r_j$.

## Constraints

- $1 \le n, q \le 2 \cdot 10^5$
- $1 \le a_i, l_j, r_j \le 10^9$
