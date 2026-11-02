A scenic road is split into $n$ consecutive segments, numbered $1$ to $n$. Driving segment $i$
costs $c_i$ (fuel and tolls). You want to drive one uninterrupted stretch of segments
$l, l+1, \dots, r$ whose total cost is **at most** your budget $B$, and you want it to be as
long as possible (the most segments).

Print the length of the longest affordable stretch and the number of its first segment. If
several stretches have that length, print the one that starts first. If not even a single
segment is affordable, print `0 0`.

## Input

The first line contains $n$ and $B$. The second line contains $c_1, \dots, c_n$.

## Output

Two integers: the length and the first segment of the chosen stretch, or `0 0`.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $1 \le c_i \le 10^9$
- $1 \le B \le 10^{15}$
