// Recursive search in lexicographic order; keeps the first optimum.
#include <bits/stdc++.h>
using namespace std;

int n;
vector<vector<long long>> w;
vector<int> cur, best_p;
vector<bool> used;
long long best;
bool found;

void go(long long total) {
    if (static_cast<int>(cur.size()) == n) {
        if (!found || total > best) best = total, best_p = cur, found = true;
        return;
    }
    for (int g = 0; g < n; ++g) {
        if (used[g]) continue;
        long long add = cur.empty() ? 0 : w[cur.back()][g];
        used[g] = true;
        cur.push_back(g);
        go(total + add);
        cur.pop_back();
        used[g] = false;
    }
}

int main() {
    int tables;
    cin >> tables;
    while (tables--) {
        cin >> n;
        w.assign(n, vector<long long>(n));
        for (auto& row : w)
            for (auto& x : row) cin >> x;
        used.assign(n, false);
        cur.clear();
        found = false;
        go(0);
        cout << best << '\n';
        for (int i = 0; i < n; ++i) cout << best_p[i] + 1 << (i + 1 == n ? '\n' : ' ');
    }
}
