A bank opens at minute $0$ with $k$ tellers, numbered $1$ to $k$, and $n$ customers already
waiting in a single queue. Customer $i$ needs $t_i$ minutes at a counter.

Customers are served in queue order. When a customer reaches the front, they go to the teller
who becomes free **earliest**; if several tellers are free at that same minute, to the one with
the **smallest number**. A teller serves one customer at a time, without breaks: a customer who
starts at minute $s$ leaves at minute $s + t_i$, and the teller can take the next customer at
that minute.

For every customer, print the teller who serves them and the minute they leave.

## Input

The first line contains $n$ and $k$. The second line contains $t_1, \dots, t_n$.

## Output

$n$ lines: for customer $i$, the teller's number and the minute customer $i$ leaves.

## Constraints

- $1 \le n, k \le 2 \cdot 10^5$
- $1 \le t_i \le 10^9$
