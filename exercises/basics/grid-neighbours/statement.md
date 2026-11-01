A minefield is an $R \times C$ grid. Each cell is either a mine (`*`) or free (`.`). Two cells
are **neighbours** if they are different and

- for $k = 4$: they share a side (up, down, left, right);
- for $k = 8$: they share a side or a corner.

Implement `count_mines` (its signature is shown above the statement). It returns a grid of the
same size where every mine stays `*` and every free cell is replaced by the digit giving its
number of neighbouring mines. `grid[r][c]` is row $r$, column $c$, both 0-based.

The harness reads the input, calls your function and prints the returned rows.

## Input

The first line contains $R$, $C$ and $k$. Each of the next $R$ lines contains $C$ characters,
each `*` or `.`.

## Output

$R$ lines of $C$ characters: the returned grid.

## Constraints

- $1 \le R, C \le 1000$
- $k \in \{4, 8\}$
