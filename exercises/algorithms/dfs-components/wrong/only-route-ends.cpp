// expect: WA
// Starts searches only from islands that appear in a route: islands without routes are not groups.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<vector<int>> adj(n + 1);
    vector<bool> on_route(n + 1, false);
    for (int i = 0; i < m; ++i) {
        int u, v;
        cin >> u >> v;
        adj[u].push_back(v);
        on_route[u] = on_route[v] = true;
        adj[v].push_back(u);
    }

    vector<int> group(n + 1, 0), group_size{0};
    vector<int> stack;
    for (int start = 1; start <= n; ++start) {
        if (group[start] != 0 || !on_route[start]) continue;
        int id = static_cast<int>(group_size.size());
        group_size.push_back(0);
        group[start] = id;
        stack.push_back(start);
        while (!stack.empty()) {
            int u = stack.back();
            stack.pop_back();
            ++group_size[id];
            for (int v : adj[u]) {
                if (group[v] == 0) {
                    group[v] = id;
                    stack.push_back(v);
                }
            }
        }
    }
    int groups = static_cast<int>(group_size.size()) - 1;
    int largest = max(1, *max_element(group_size.begin(), group_size.end()));
    cout << groups << ' ' << largest << ' ' << (group[1] ? group_size[group[1]] : 1) << '\n';
}
