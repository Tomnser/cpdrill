#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, q;
    cin >> n >> q;
    vector<long long> t(n + 1);
    for (int i = 1; i <= n; ++i) cin >> t[i];
    string op;
    while (q--) {
        long long a, b;
        cin >> op >> a >> b;
        if (op == "set") t[a] = b;
        else cout << *min_element(t.begin() + a, t.begin() + b + 1) << '\n';
    }
}
