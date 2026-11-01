#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, q;
    cin >> n >> q;
    vector<long long> prices(n);
    for (auto& p : prices) cin >> p;
    while (q--) {
        long long l, r;
        cin >> l >> r;
        int count = 0;
        for (long long p : prices) count += l <= p && p <= r;
        cout << count << '\n';
    }
}
