// expect: WA
// When the stretch goes over budget, starts a new stretch at the current segment instead of
// dropping segments from the front: the best stretch can start inside the abandoned one.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long budget;
    cin >> n >> budget;
    vector<long long> c(n);
    for (auto& x : c) cin >> x;

    int best_len = 0, best_start = 0;
    long long total = 0;
    for (int l = 0, r = 0; r < n; ++r) {
        total += c[r];
        if (total > budget) l = r, total = c[r];
        if (total > budget) {
            l = r + 1, total = 0;
            continue;
        }
        if (r - l + 1 > best_len) best_len = r - l + 1, best_start = l + 1;
    }
    cout << best_len << ' ' << best_start << '\n';
}
