// expect: TLE
// Finds the next course by scanning all courses for the smallest ready one: O(n^2).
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

    vector<bool> taken(n + 1, false);
    vector<int> order;
    while (true) {
        int c = 0;
        for (int x = 1; x <= n && c == 0; ++x)
            if (!taken[x] && missing[x] == 0) c = x;
        if (c == 0) break;
        taken[c] = true;
        order.push_back(c);
        for (int d : next[c])
            --missing[d];
    }

    if (static_cast<int>(order.size()) < n) {
        cout << "IMPOSSIBLE\n";
        return 0;
    }
    for (int i = 0; i < n; ++i) cout << order[i] << " \n"[i == n - 1];
}
