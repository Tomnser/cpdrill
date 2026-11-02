// expect: WA
// Updates on >=, so among equally long stretches it reports the last one, not the first.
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
        while (total > budget) total -= c[l++];
        if (r - l + 1 >= best_len && r >= l) best_len = r - l + 1, best_start = l + 1;
    }
    cout << best_len << ' ' << best_start << '\n';
}
