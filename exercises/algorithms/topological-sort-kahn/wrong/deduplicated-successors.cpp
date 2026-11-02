// expect: WA
// Stores successors in a set (dropping repeated rules) but counts every rule as a missing prerequisite: those courses never become ready.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<set<int>> next(n + 1);
    vector<int> missing(n + 1, 0);  // prerequisites not taken yet
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        next[a].insert(b);
        ++missing[b];
    }

    priority_queue<int, vector<int>, greater<>> ready;
    for (int c = 1; c <= n; ++c)
        if (missing[c] == 0) ready.push(c);
    vector<int> order;
    while (!ready.empty()) {
        int c = ready.top();
        ready.pop();
        order.push_back(c);
        for (int d : next[c])
            if (--missing[d] == 0) ready.push(d);
    }

    if (static_cast<int>(order.size()) < n) {
        cout << "IMPOSSIBLE\n";
        return 0;
    }
    for (int i = 0; i < n; ++i) cout << order[i] << " \n"[i == n - 1];
}
