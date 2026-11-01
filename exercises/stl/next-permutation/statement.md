$n$ guests, numbered $1$ to $n$, sit in one row at a long table. For every pair of guests $i$
and $j$ you know their affinity $w_{ij} = w_{ji}$, which may be negative. The happiness of an
arrangement $p_1, p_2, \dots, p_n$ is the sum of the affinities of neighbours:

$$w_{p_1 p_2} + w_{p_2 p_3} + \dots + w_{p_{n-1} p_n}.$$

Find the maximum happiness, and the arrangement that achieves it. If several arrangements
achieve it, print the **lexicographically smallest** one (compare the sequences
$p_1, p_2, \dots$ element by element).

Each input contains $T$ independent tables.

## Input

The first line contains $T$. Each table starts with a line containing $n$, followed by $n$ lines
of $n$ integers: the matrix $w$.

## Output

For each table, two lines: the maximum happiness, then the arrangement $p_1, \dots, p_n$.

## Constraints

- $1 \le T \le 10$
- $1 \le n \le 9$
- $-10^9 \le w_{ij} \le 10^9$, $w_{ij} = w_{ji}$, $w_{ii} = 0$
- For $n = 1$ the happiness is $0$.
