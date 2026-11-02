// Prim's algorithm on an adjacency matrix, O(n^2).
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    const long long INF = LLONG_MAX;
    vector<vector<long long>> w(n + 1, vector<long long>(n + 1, INF));
    for (int i = 0; i < m; ++i) {
        long long u, v, c;
        cin >> u >> v >> c;
        w[u][v] = w[v][u] = min(w[u][v], c);
    }
    vector<long long> best(n + 1, INF);
    vector<bool> in_tree(n + 1, false);
    best[1] = 0;
    long long total = 0;
    for (int step = 0; step < n; ++step) {
        int u = -1;
        for (int v = 1; v <= n; ++v)
            if (!in_tree[v] && (u == -1 || best[v] < best[u])) u = v;
        if (best[u] == INF) {
            cout << -1 << '\n';
            return 0;
        }
        in_tree[u] = true;
        total += best[u];
        for (int v = 1; v <= n; ++v)
            if (!in_tree[v] && w[u][v] < best[v]) best[v] = w[u][v];
    }
    cout << total << '\n';
}
