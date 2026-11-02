// expect: TLE
// The O(n^2) DP over pairs of photos: 2·10^10 comparisons at n = 2·10^5.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<int> h(n), best(n, 1);
    for (int& x : h) cin >> x;
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < i; ++j)
            if (h[j] < h[i]) best[i] = max(best[i], best[j] + 1);
    cout << *max_element(best.begin(), best.end()) << '\n';
}
