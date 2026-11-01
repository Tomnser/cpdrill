A till prints one receipt per line. A receipt lists the prices of the items bought, as integers
separated by single spaces. A line with no prices at all is a receipt for a cancelled sale.

Print the total of every receipt, in order. The number of receipts is not given: read until the
end of the input.

## Input

Zero or more lines. Each line contains zero or more integers separated by single spaces, with no
leading or trailing spaces. The last line may or may not end with a newline. An empty input
contains no receipts.

## Output

One line per receipt: the sum of its prices ($0$ for an empty line).

## Constraints

- At most $2 \cdot 10^5$ lines and at most $10^6$ prices in total.
- $-10^9 \le \text{price} \le 10^9$ (refunds are negative).
