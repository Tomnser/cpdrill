// expect: WA
// The total is an int: 10^6 readings of 10^9 overflow it.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    int total = 0;
    for (int i = 0; i < n; ++i) {
        int a;
        cin >> a;
        total += a;
        cout << total << '\n';
    }
}
