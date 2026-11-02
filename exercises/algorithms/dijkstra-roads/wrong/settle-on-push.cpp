// expect: WA
// Treats a junction as final the first time it is reached (a visited flag set on push), like BFS.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<vector<pair<int, int>>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int u, v, w;
        cin >> u >> v >> w;
        adj[u].emplace_back(v, w);
        adj[v].emplace_back(u, w);
    }

    const long long INF = LLONG_MAX;
    vector<long long> dist(n + 1, INF);
    vector<bool> seen(n + 1, false);
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<>> pq;
    dist[1] = 0;
    seen[1] = true;
    pq.emplace(0, 1);
    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();
        if (d > dist[u]) continue;  // stale entry
        for (auto [v, w] : adj[u]) {
            if (!seen[v]) {
                seen[v] = true;
                dist[v] = d + w;
                pq.emplace(dist[v], v);
            }
        }
    }
    for (int i = 1; i <= n; ++i) cout << (dist[i] == INF ? -1 : dist[i]) << " \n"[i == n];
}
