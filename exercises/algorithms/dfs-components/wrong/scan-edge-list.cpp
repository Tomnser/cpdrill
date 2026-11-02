// expect: TLE
// Finds the neighbours of each island by scanning the whole route list: O(n·m).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<pair<int, int>> routes(m);
    for (auto& [u, v] : routes) cin >> u >> v;

    vector<int> group(n + 1, 0), group_size{0};
    vector<int> stack;
    for (int start = 1; start <= n; ++start) {
        if (group[start] != 0) continue;
        int id = static_cast<int>(group_size.size());
        group_size.push_back(0);
        group[start] = id;
        stack.push_back(start);
        while (!stack.empty()) {
            int u = stack.back();
            stack.pop_back();
            ++group_size[id];
            for (auto [a, b] : routes) {
                int v = a == u ? b : b == u ? a : 0;
                if (v != 0 && group[v] == 0) {
                    group[v] = id;
                    stack.push_back(v);
                }
            }
        }
    }
    int groups = static_cast<int>(group_size.size()) - 1;
    int largest = *max_element(group_size.begin(), group_size.end());
    cout << groups << ' ' << largest << ' ' << group_size[group[1]] << '\n';
}
