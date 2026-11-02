A region has $n$ villages, numbered $1$ to $n$. A telecom company has surveyed $m$ possible
fibre cables: cable $i$ would connect villages $u_i$ and $v_i$ and cost $c_i$. Data travels
along cables in both directions and can pass through other villages.

Choose cables so that every village can exchange data with every other village, at the minimum
total cost. Print that cost, or `-1` if even all $m$ cables together cannot connect every
village. A region with a single village needs no cables.

## Input

The first line contains $n$ and $m$. Each of the next $m$ lines contains $u_i$, $v_i$ and
$c_i$.

## Output

One integer: the minimum total cost, or `-1`.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $0 \le m \le 2 \cdot 10^5$
- $1 \le u_i, v_i \le n$, $u_i \ne v_i$ (several cables may join the same pair)
- $1 \le c_i \le 10^9$
