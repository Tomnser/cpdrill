// expect: WA|RE
// while (next_permutation(…)) never evaluates the starting order 1, 2, …, n (and nothing at all for n = 1).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int tables;
    cin >> tables;
    while (tables--) {
        int n;
        cin >> n;
        vector<vector<long long>> w(n, vector<long long>(n));
        for (auto& row : w)
            for (auto& x : row) cin >> x;
        vector<int> p(n);
        iota(p.begin(), p.end(), 0);
        long long best = LLONG_MIN;
        vector<int> best_p;
        while (next_permutation(p.begin(), p.end())) {
            long long total = 0;
            for (int i = 0; i + 1 < n; ++i) total += w[p[i]][p[i + 1]];
            if (total > best) best = total, best_p = p;
        }
        cout << best << '\n';
        for (int i = 0; i < n; ++i) cout << best_p[i] + 1 << " \n"[i == n - 1];
    }
}
