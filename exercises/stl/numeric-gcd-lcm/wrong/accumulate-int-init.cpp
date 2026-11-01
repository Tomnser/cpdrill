// expect: WA
// accumulate(…, 0) adds in int, the type of its initial value: the total overflows.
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
    long long total = accumulate(p.begin(), p.end(), 0);
    long long tick = accumulate(p.begin(), p.end(), 0LL, [](long long g, long long x) { return gcd(g, x); });
    long long sync = 1;
    for (long long x : p) {
        long long part = sync / gcd(sync, x);
        if (part > LIMIT / x) {
            sync = -1;
            break;
        }
        sync = part * x;
    }
    cout << total << '\n' << tick << '\n' << sync << '\n';
}
