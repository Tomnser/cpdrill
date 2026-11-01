A junction has $n$ traffic lights. Light $i$ repeats a cycle of $p_i$ seconds and starts a new
cycle at second $0$. The traffic engineers want three numbers:

1. **Test run:** the time to observe one full cycle of every light, one light after the
   other: $p_1 + p_2 + \dots + p_n$.
2. **Tick:** the longest tick length (a whole number of seconds) such that every cycle is a
   whole number of ticks.
3. **Sync:** the first second $t > 0$ at which all lights start a new cycle at the same time.
   If $t > 10^{18}$, print `-1` instead.

## Input

The first line contains $n$. The second line contains $p_1, \dots, p_n$.

## Output

Three lines: the test run, the tick, the sync time (or `-1`).

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- $1 \le p_i \le 10^9$
