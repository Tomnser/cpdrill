A data centre has $n$ servers, numbered $1$ to $n$. At first no cables are installed. Engineers
install cables one at a time, and two servers can talk to each other when a path of cables
connects them. A **cluster** is a maximal group of servers that can all talk to each other.

Process $q$ operations in order:

| Operation | Meaning |
|---|---|
| `link u v` | Install a cable between servers $u$ and $v$. They may already be in the same cluster, and $u = v$ is allowed. |
| `same u v` | Print `YES` if $u$ and $v$ are in the same cluster, otherwise `NO`. |
| `size u` | Print the number of servers in $u$'s cluster. |

## Input

The first line contains $n$ and $q$. Each of the next $q$ lines contains one operation.

## Output

One line for every `same` and every `size` operation, in order.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $1 \le q \le 2 \cdot 10^5$
- $1 \le u, v \le n$
