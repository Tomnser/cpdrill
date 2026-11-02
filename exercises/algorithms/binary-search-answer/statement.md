A monastery owns $n$ books standing on one shelf in a fixed order; book $i$ has $a_i$ pages.
The abbot assigns the copying work to $k$ scribes. Each scribe receives a **contiguous** run of
books from the shelf (books $l, l+1, \dots, r$), every book is copied by exactly one scribe,
and books are never split. A scribe may also receive no books at all.

All scribes work in parallel at the same speed, so the work is done when the scribe with the
most pages finishes. Print the smallest possible number of pages of the busiest scribe.

## Input

The first line contains $n$ and $k$. The second line contains $a_1, \dots, a_n$.

## Output

One integer: the minimum, over all assignments, of the largest number of pages given to one
scribe.

## Constraints

- $1 \le k \le n \le 2 \cdot 10^5$
- $1 \le a_i \le 10^9$
