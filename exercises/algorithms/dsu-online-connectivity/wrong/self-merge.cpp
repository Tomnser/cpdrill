// expect: WA
// Merges even when both ends are already in one cluster, so its size is added to itself.
#include <bits/stdc++.h>
using namespace std;

struct DSU {
    vector<int> parent, sz;

    explicit DSU(int n) : parent(n), sz(n, 1) { iota(parent.begin(), parent.end(), 0); }

    int find(int x) {
        while (parent[x] != x) {
            parent[x] = parent[parent[x]];
            x = parent[x];
        }
        return x;
    }

    bool unite(int a, int b) {
        a = find(a);
        b = find(b);
        if (sz[a] < sz[b]) swap(a, b);
        parent[b] = a;
        sz[a] += sz[b];
        return true;
    }

    int size(int x) { return sz[find(x)]; }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    DSU dsu(n + 1);
    string op;
    while (q--) {
        cin >> op;
        if (op == "link") {
            int u, v;
            cin >> u >> v;
            dsu.unite(u, v);
        } else if (op == "same") {
            int u, v;
            cin >> u >> v;
            cout << (dsu.find(u) == dsu.find(v) ? "YES" : "NO") << '\n';
        } else {
            int u;
            cin >> u;
            cout << dsu.size(u) << '\n';
        }
    }
}
