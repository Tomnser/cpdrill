// expect: TLE
// Answers each query by scanning the range: O(nq).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<int> t(n + 1);
    for (int i = 1; i <= n; ++i) cin >> t[i];
    string op;
    while (q--) {
        int a, b;
        cin >> op >> a >> b;
        if (op == "set") t[a] = b;
        else cout << *min_element(t.begin() + a, t.begin() + b + 1) << '\n';
    }
}
