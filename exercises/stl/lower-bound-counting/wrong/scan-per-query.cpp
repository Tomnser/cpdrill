// expect: TLE
// Counts by scanning every price per query: O(nq) = 4·10^10.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<int> prices(n);
    for (int& p : prices) cin >> p;
    sort(prices.begin(), prices.end());
    while (q--) {
        int l, r;
        cin >> l >> r;
        if (l > r) {
            cout << 0 << '\n';
            continue;
        }
        int count = 0;
        for (int p : prices) count += l <= p && p <= r;
        cout << count << '\n';
    }
}
