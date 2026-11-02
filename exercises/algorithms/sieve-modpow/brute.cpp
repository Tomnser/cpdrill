// Trial division to count primes, and __int128 square-and-multiply written recursively.
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1'000'000'007;

long long power(long long b, long long e) {
    if (e == 0) return 1;
    long long half = power(b, e / 2);
    __int128 r = static_cast<__int128>(half) * half % MOD;
    if (e % 2) r = r * b % MOD;
    return static_cast<long long>(r);
}

bool is_prime(long long x) {
    if (x < 2) return false;
    for (long long d = 2; d * d <= x; ++d)
        if (x % d == 0) return false;
    return true;
}

int main() {
    int q;
    cin >> q;
    while (q--) {
        long long n, k;
        cin >> n >> k;
        long long count = 0;
        for (long long x = 2; x <= n; ++x) count += is_prime(x);
        cout << power(count % MOD, k) << '\n';
    }
}
