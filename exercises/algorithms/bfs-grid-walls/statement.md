A warehouse floor is an $R \times C$ grid. Some cells hold shelves (`#`) and cannot be entered;
the others are free (`.`). A robot stands on the cell marked `S` and has to reach the loading
bay `T`. In one move it goes to the cell directly above, below, left or right of it, never
diagonally and never off the floor.

Print the minimum number of moves the robot needs, or `-1` if it cannot reach the bay.

## Input

The first line contains $R$ and $C$. Each of the next $R$ lines contains $C$ characters from
`.#ST`. There is exactly one `S` and exactly one `T`; both are free cells.

## Output

One integer: the minimum number of moves, or `-1`.

## Constraints

- $1 \le R, C \le 1000$
- $R \cdot C \ge 2$
