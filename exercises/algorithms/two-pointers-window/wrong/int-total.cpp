// expect: WA
// Keeps the running total in an int: long stretches of expensive segments overflow it.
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
    int total = 0;
    for (int l = 0, r = 0; r < n; ++r) {
        total += static_cast<int>(c[r]);
        while (total > budget) total -= static_cast<int>(c[l++]);
        if (r - l + 1 > best_len) best_len = r - l + 1, best_start = l + 1;
    }
    cout << best_len << ' ' << best_start << '\n';
}
