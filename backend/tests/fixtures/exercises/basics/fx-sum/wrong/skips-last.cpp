// expect: WA
// Off by one: reads all n values but adds only the first n - 1.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    long long sum = 0;
    for (int i = 0; i < n; ++i) {
        long long x;
        cin >> x;
        if (i + 1 < n) sum += x;
    }
    cout << sum << '\n';
}
