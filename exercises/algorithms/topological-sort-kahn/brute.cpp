// At every step, scan all courses for the smallest one whose prerequisites are all taken.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<pair<int, int>> rules(m);
    for (auto& [a, b] : rules) cin >> a >> b;
    vector<bool> taken(n + 1, false);
    vector<int> order;
    for (int step = 0; step < n; ++step) {
        int pick = -1;
        for (int c = 1; c <= n && pick == -1; ++c) {
            if (taken[c]) continue;
            bool ok = true;
            for (auto [a, b] : rules)
                if (b == c && !taken[a]) ok = false;
            if (ok) pick = c;
        }
        if (pick == -1) {
            cout << "IMPOSSIBLE\n";
            return 0;
        }
        taken[pick] = true;
        order.push_back(pick);
    }
    for (int i = 0; i < n; ++i) cout << order[i] << (i + 1 == n ? '\n' : ' ');
}
