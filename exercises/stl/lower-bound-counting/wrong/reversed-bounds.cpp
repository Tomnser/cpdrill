// expect: WA
// No check for l > r: the iterator difference is negative.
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
        auto first = lower_bound(prices.begin(), prices.end(), l);
        auto last = upper_bound(prices.begin(), prices.end(), r);
        cout << last - first << '\n';
    }
}
