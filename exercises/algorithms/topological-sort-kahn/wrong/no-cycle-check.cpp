// expect: WA
// Never checks whether every course was taken: prints a partial order when there is a cycle.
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

    for (size_t i = 0; i < order.size(); ++i) cout << order[i] << " \n"[i + 1 == order.size()];
    if (order.empty()) cout << '\n';
}
