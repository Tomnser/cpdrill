// expect: WA
// Forgets the + 1: levels start at 0.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<int> h(n);
    for (int& x : h) cin >> x;
    vector<int> vals = h;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    cout << vals.size() << '\n';
    for (int i = 0; i < n; ++i) {
        int level = static_cast<int>(lower_bound(vals.begin(), vals.end(), h[i]) - vals.begin());
        cout << level << " \n"[i == n - 1];
    }
}
