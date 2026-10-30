You are given an array $a_1, a_2, \dots, a_n$ and $q$ queries. Query $j$ is a pair $(l_j, r_j)$
and asks for

$$a_{l_j} + a_{l_j + 1} + \dots + a_{r_j}.$$

Implement `range_sums` (its signature is shown above the statement), returning the answers in
query order. **Indices in the queries are 1-based**, but `a` is a normal
0-indexed `vector`: $a_1$ is `a[0]`.

The harness reads the input below, calls your function and prints one answer per line.

## Input

The first line contains $n$ and $q$. The second line contains $a_1, \dots, a_n$.
Each of the next $q$ lines contains $l_j$ and $r_j$.

## Output

$q$ lines: the $j$-th line is the sum of query $j$.

## Constraints

- $1 \le n, q \le 2 \cdot 10^5$
- $-10^9 \le a_i \le 10^9$
- $1 \le l_j \le r_j \le n$
