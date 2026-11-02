#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, q;
    cin >> n >> q;
    vector<long long> shelf(n + 1);
    for (int i = 1; i <= n; ++i) cin >> shelf[i];
    string op;
    while (q--) {
        long long a, b;
        cin >> op >> a >> b;
        if (op == "add") {
            shelf[a] += b;
        } else {
            long long total = 0;
            for (long long i = a; i <= b; ++i) total += shelf[i];
            cout << total << '\n';
        }
    }
}
