// expect: TLE
// Relaxes all cells from their neighbours until nothing changes: one sweep per step of the
// longest shortest path, O((RC)^2) on a winding maze.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int rows, cols;
    cin >> rows >> cols;
    vector<string> g(rows);
    for (auto& row : g) cin >> row;
    const int INF = INT_MAX / 2;
    vector<vector<int>> d(rows, vector<int>(cols, INF));
    int tr = 0, tc = 0;
    for (int r = 0; r < rows; ++r)
        for (int c = 0; c < cols; ++c) {
            if (g[r][c] == 'S') d[r][c] = 0;
            if (g[r][c] == 'T') tr = r, tc = c;
        }
    for (bool changed = true; changed;) {
        changed = false;
        for (int r = 0; r < rows; ++r)
            for (int c = 0; c < cols; ++c) {
                if (g[r][c] == '#') continue;
                int best = d[r][c];
                if (r > 0 && g[r - 1][c] != '#') best = min(best, d[r - 1][c] + 1);
                if (r + 1 < rows && g[r + 1][c] != '#') best = min(best, d[r + 1][c] + 1);
                if (c > 0 && g[r][c - 1] != '#') best = min(best, d[r][c - 1] + 1);
                if (c + 1 < cols && g[r][c + 1] != '#') best = min(best, d[r][c + 1] + 1);
                if (best < d[r][c]) d[r][c] = best, changed = true;
            }
    }
    cout << (d[tr][tc] >= INF ? -1 : d[tr][tc]) << '\n';
}
