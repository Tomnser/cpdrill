// expect: TLE
// Tries every start and extends it while affordable: O(n^2) when stretches are long.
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
    for (int l = 0; l < n; ++l) {
        long long total = 0;
        int r = l;
        while (r < n && total + c[r] <= budget) total += c[r++];
        if (r - l > best_len) best_len = r - l, best_start = l + 1;
    }
    cout << best_len << ' ' << best_start << '\n';
}
