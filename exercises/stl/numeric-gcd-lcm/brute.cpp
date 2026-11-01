// Euclid by hand and __int128 for the lcm.
#include <bits/stdc++.h>
using namespace std;

long long euclid(long long a, long long b) {
    while (b != 0) {
        long long t = a % b;
        a = b;
        b = t;
    }
    return a;
}

int main() {
    int n;
    cin >> n;
    long long total = 0, tick = 0;
    __int128 sync = 1;
    bool too_big = false;
    for (int i = 0; i < n; ++i) {
        long long x;
        cin >> x;
        total += x;
        tick = euclid(tick, x);
        if (!too_big) {
            sync = sync / euclid(static_cast<long long>(sync), x) * x;
            if (sync > static_cast<__int128>(1e18)) too_big = true;
        }
    }
    cout << total << '\n' << tick << '\n' << (too_big ? -1 : static_cast<long long>(sync)) << '\n';
}
