A power meter sends $n$ readings, one per second. Reading $i$ is the energy $a_i$ (in joules)
gained or lost during that second. For every second, print the meter's total so far:

$$t_i = a_1 + a_2 + \dots + a_i.$$

## Input

The first line contains $n$. The second line contains $a_1, \dots, a_n$.

## Output

$n$ lines: the $i$-th line is $t_i$.

## Constraints

- $1 \le n \le 10^6$
- $-10^9 \le a_i \le 10^9$

## Notes

The input can be over 10 MB and the time limit is 400 ms: the default C++ stream setup is too
slow for that.
