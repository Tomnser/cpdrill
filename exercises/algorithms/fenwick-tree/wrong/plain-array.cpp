// expect: TLE
// Keeps a plain array and loops over the range for every sum: O(nq) = 4·10^10.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<long long> shelf(n + 1);
    for (int i = 1; i <= n; ++i) cin >> shelf[i];
    string op;
    while (q--) {
        cin >> op;
        if (op == "add") {
            int i;
            long long x;
            cin >> i >> x;
            shelf[i] += x;
        } else {
            int l, r;
            cin >> l >> r;
            long long total = 0;
            for (int i = l; i <= r; ++i) total += shelf[i];
            cout << total << '\n';
        }
    }
}
