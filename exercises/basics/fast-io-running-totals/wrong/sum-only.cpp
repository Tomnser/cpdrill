// expect: WA
// Prints only the final total instead of one line per reading.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    long long total = 0;
    for (int i = 0; i < n; ++i) {
        long long a;
        cin >> a;
        total += a;
    }
    cout << total << '\n';
}
