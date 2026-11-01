// expect: WA
// Computes sync * x / gcd: the product overflows even when the lcm itself fits.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> p(n);
    for (auto& x : p) cin >> x;

    const long long LIMIT = 1'000'000'000'000'000'000LL;
    long long total = accumulate(p.begin(), p.end(), 0LL);
    long long tick = accumulate(p.begin(), p.end(), 0LL, [](long long g, long long x) { return gcd(g, x); });
    long long sync = 1;
    for (long long x : p) {
        long long next = sync * x / gcd(sync, x);
        if (next > LIMIT) {
            sync = -1;
            break;
        }
        sync = next;
    }
    cout << total << '\n' << tick << '\n' << sync << '\n';
}
