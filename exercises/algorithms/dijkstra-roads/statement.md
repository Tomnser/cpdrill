A city has $n$ junctions, numbered $1$ to $n$, and $m$ two-way roads. Road $i$ connects
junctions $u_i$ and $v_i$ and takes $w_i$ seconds to drive in either direction. Several roads
may connect the same pair of junctions.

The ambulance station is at junction $1$. For every junction, print the shortest driving time
from the station, or `-1` if the junction cannot be reached.

## Input

The first line contains $n$ and $m$. Each of the next $m$ lines contains $u_i$, $v_i$ and
$w_i$.

## Output

One line with $n$ integers: the shortest time to junctions $1, 2, \dots, n$ (the first one is
$0$), or `-1` for unreachable junctions.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $0 \le m \le 2 \cdot 10^5$
- $1 \le u_i, v_i \le n$, $u_i \ne v_i$
- $1 \le w_i \le 10^9$
