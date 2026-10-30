// Brute force: store the cables, answer every query with a fresh BFS.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, q;
    cin >> n >> q;
    vector<vector<int>> adj(n + 1);
    auto component = [&](int start) {
        vector<bool> seen(n + 1, false);
        vector<int> order{start};
        seen[start] = true;
        for (size_t i = 0; i < order.size(); ++i) {
            for (int next : adj[order[i]]) {
                if (!seen[next]) {
                    seen[next] = true;
                    order.push_back(next);
                }
            }
        }
        return seen;
    };
    string op;
    while (q--) {
        cin >> op;
        if (op == "link") {
            int u, v;
            cin >> u >> v;
            adj[u].push_back(v);
            adj[v].push_back(u);
        } else if (op == "same") {
            int u, v;
            cin >> u >> v;
            cout << (component(u)[v] ? "YES" : "NO") << '\n';
        } else {
            int u;
            cin >> u;
            vector<bool> seen = component(u);
            cout << count(seen.begin(), seen.end(), true) << '\n';
        }
    }
}
