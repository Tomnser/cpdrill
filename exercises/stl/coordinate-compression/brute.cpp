// Level = 1 + number of distinct altitudes strictly below, counted with a set.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<long long> h(n);
    for (auto& x : h) cin >> x;
    set<long long> distinct(h.begin(), h.end());
    cout << distinct.size() << '\n';
    for (int i = 0; i < n; ++i) {
        int below = 0;
        for (long long v : distinct) below += v < h[i];
        cout << below + 1 << (i + 1 == n ? '\n' : ' ');
    }
}
