// expect: WA|TLE
// Depth-first search: returns the length of the first path it finds, which is rarely the shortest.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int rows, cols;
    cin >> rows >> cols;
    vector<string> grid(rows);
    for (auto& row : grid) cin >> row;
    const int dr[] = {-1, 1, 0, 0};
    const int dc[] = {0, 0, -1, 1};
    vector<vector<int>> dist(rows, vector<int>(cols, -1));
    vector<pair<int, int>> stack;
    for (int r = 0; r < rows; ++r)
        for (int c = 0; c < cols; ++c)
            if (grid[r][c] == 'S') dist[r][c] = 0, stack.emplace_back(r, c);
    while (!stack.empty()) {
        auto [r, c] = stack.back();
        stack.pop_back();
        if (grid[r][c] == 'T') {
            cout << dist[r][c] << '\n';
            return 0;
        }
        for (int d = 0; d < 4; ++d) {
            int nr = r + dr[d], nc = c + dc[d];
            if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
            if (grid[nr][nc] == '#' || dist[nr][nc] != -1) continue;
            dist[nr][nc] = dist[r][c] + 1;
            stack.emplace_back(nr, nc);
        }
    }
    cout << -1 << '\n';
}
