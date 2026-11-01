// expect: WA
// Uses lower_bound(r) for the end, which leaves out products priced exactly r.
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
        auto first = lower_bound(prices.begin(), prices.end(), l);
        auto last = lower_bound(prices.begin(), prices.end(), r);
        cout << last - first << '\n';
    }
}
