// Bellman-Ford: relax every road n - 1 times.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<array<long long, 3>> roads(m);
    for (auto& [u, v, w] : roads) cin >> u >> v >> w;
    const long long INF = LLONG_MAX / 4;
    vector<long long> dist(n + 1, INF);
    dist[1] = 0;
    for (int round = 1; round < n; ++round)
        for (auto [u, v, w] : roads) {
            dist[v] = min(dist[v], dist[u] + w);
            dist[u] = min(dist[u], dist[v] + w);
        }
    for (int i = 1; i <= n; ++i) cout << (dist[i] >= INF ? -1 : dist[i]) << (i == n ? '\n' : ' ');
}
