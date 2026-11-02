// expect: WA
// A plain FIFO queue gives a valid order, but not the lexicographically smallest one.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<vector<int>> next(n + 1);
    vector<int> missing(n + 1, 0);  // prerequisites not taken yet
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        next[a].push_back(b);
        ++missing[b];
    }

    queue<int> ready;
    for (int c = 1; c <= n; ++c)
        if (missing[c] == 0) ready.push(c);
    vector<int> order;
    while (!ready.empty()) {
        int c = ready.front();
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
