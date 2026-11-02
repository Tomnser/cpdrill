// expect: WA
// Takes the n - 1 cheapest cables without checking whether a cable closes a loop.
#include <bits/stdc++.h>
using namespace std;

struct DSU {
    vector<int> parent, sz;
    explicit DSU(int n) : parent(n), sz(n, 1) { iota(parent.begin(), parent.end(), 0); }
    int find(int x) {
        while (parent[x] != x) x = parent[x] = parent[parent[x]];
        return x;
    }
    bool unite(int a, int b) {
        a = find(a), b = find(b);
        if (a == b) return false;
        if (sz[a] < sz[b]) swap(a, b);
        parent[b] = a;
        sz[a] += sz[b];
        return true;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<tuple<int, int, int>> cables(m);  // (cost, u, v)
    for (auto& [c, u, v] : cables) cin >> u >> v >> c;
    sort(cables.begin(), cables.end());

    DSU dsu(n + 1);
    long long total = 0;
    int used = 0;
    for (auto [c, u, v] : cables) {
        if (used == n - 1) break;
        dsu.unite(u, v);
        total += c;
        ++used;
    }
    bool connected = true;
    for (int i = 2; i <= n; ++i) connected = connected && dsu.find(i) == dsu.find(1);
    cout << (connected ? total : -1) << '\n';
}
