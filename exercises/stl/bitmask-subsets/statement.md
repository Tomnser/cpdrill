A company needs a project team that covers $m$ required skills, numbered $0$ to $m-1$. There
are $n$ candidates; candidate $i$ has a known set of skills. A team (a non-empty set of
candidates) **covers** the project when every one of the $m$ skills is held by at least one of
its members.

Find the smallest size of a covering team, and how many different covering teams have that
size. If no team covers the project, print `-1`.

## Input

The first line contains $n$ and $m$. Each of the next $n$ lines contains a string of $m$
characters `0`/`1`: character $j$ is `1` when the candidate has skill $j$.

## Output

Either two integers, the smallest team size $k$ and the number of covering teams of size $k$,
or `-1`.

## Constraints

- $1 \le n \le 20$
- $1 \le m \le 60$
