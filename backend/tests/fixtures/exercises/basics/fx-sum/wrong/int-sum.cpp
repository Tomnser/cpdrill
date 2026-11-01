// expect: WA
// The running sum is an int: the hidden edge case overflows it.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    int sum = 0;
    for (int i = 0; i < n; ++i) {
        long long x;
        cin >> x;
        sum += static_cast<int>(x);
    }
    cout << sum << '\n';
}
