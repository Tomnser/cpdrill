// expect: TLE
// Looks each altitude up with find, a linear scan: O(n·d) = 4·10^10.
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
        int level = static_cast<int>(find(vals.begin(), vals.end(), h[i]) - vals.begin()) + 1;
        cout << level << " \n"[i == n - 1];
    }
}
