A social network watches a stream of $n$ hashtags. After each hashtag arrives, print how many
times that hashtag has appeared so far, **including this occurrence**.

At the end, print the trending hashtag: the one that appeared most often, and its count. If
several hashtags share the highest count, the trending one is the alphabetically (ASCII)
smallest of them.

## Input

The first line contains $n$. The second line contains the $n$ hashtags, separated by spaces.

## Output

$n$ lines with the running counts, then one line with the trending hashtag and its count.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- Each hashtag consists of 1 to 10 lowercase letters (without the `#`).
