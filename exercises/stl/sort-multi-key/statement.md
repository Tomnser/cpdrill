After a programming contest, $n$ teams have to be ranked. Team $i$ has a unique name, solved
$s_i$ problems and has a penalty of $p_i$ seconds. Teams are ordered by:

1. more problems solved first;
2. among teams with the same number solved, lower penalty first;
3. among teams that are still tied, name in alphabetical (ASCII) order.

Print the team names in final ranking order.

## Input

The first line contains $n$. Each of the next $n$ lines contains a name, $s_i$ and $p_i$.

## Output

$n$ lines: the team names, best first.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- Names are distinct, consist of 1 to 10 lowercase letters.
- $0 \le s_i \le 15$
- $0 \le p_i \le 10^{12}$
