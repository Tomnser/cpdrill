// Label propagation: every island repeatedly takes the smallest label among its routes.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<pair<int, int>> routes(m);
    for (auto& [u, v] : routes) cin >> u >> v;
    vector<int> label(n + 1);
    iota(label.begin(), label.end(), 0);
    for (bool changed = true; changed;) {
        changed = false;
        for (auto [u, v] : routes) {
            int low = min(label[u], label[v]);
            if (label[u] != low || label[v] != low) label[u] = label[v] = low, changed = true;
        }
    }
    map<int, int> size;
    for (int i = 1; i <= n; ++i) size[label[i]]++;
    int largest = 0;
    for (auto [l, s] : size) largest = max(largest, s);
    cout << size.size() << ' ' << largest << ' ' << size[label[1]] << '\n';
}
