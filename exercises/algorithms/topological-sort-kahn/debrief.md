## Key idea

Kahn's algorithm: count the prerequisites each course still misses; courses at 0 are ready.
Taking a course decrements its successors, and a successor reaching 0 becomes ready. To get
the lexicographically smallest order, always take the **smallest** ready course — a min-heap:

```cpp
priority_queue<int, vector<int>, greater<>> ready;   // all courses with missing == 0
while (!ready.empty()) {
    int c = ready.top(); ready.pop(); order.push_back(c);
    for (int d : next[c]) if (--missing[d] == 0) ready.push(d);
}
if (order.size() < n) → IMPOSSIBLE   // the rest lie on or behind a cycle
```

$O((n + m) \log n)$; with a plain queue (any valid order) $O(n + m)$.

## Pitfalls

- **FIFO is valid but not smallest.** A queue takes courses in the order they became ready.
- **Cycle detection is the size check.** Courses on a cycle never reach in-degree 0; without the
  check you print a partial order.
- **Repeated rules** must be counted consistently: every copy increments `missing[b]` and every
  copy decrements it. Deduplicating only one side leaves courses stuck forever.
- **Scanning for the next ready course** costs $O(n)$ per step.

## Related

- DFS post-order reversed is the other classic topological sort (cycle = back edge to a gray
  vertex).
- Longest path / earliest finish times in a DAG: a DP in topological order.
- "Is the order unique?" — it is iff the queue never holds two courses at once.
