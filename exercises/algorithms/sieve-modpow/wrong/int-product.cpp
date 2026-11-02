// expect: WA
// Multiplies in int: result * base reaches 10^18 and overflows before the modulo.
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1'000'000'007;

long long power(long long base_ll, long long exp) {
    int result = 1;
    int base = static_cast<int>(base_ll);
    base %= MOD;
    for (; exp > 0; exp >>= 1) {
        if (exp & 1) result = static_cast<int>(result * base % MOD);
        base = static_cast<int>(base * base % MOD);
    }
    return result;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    const int N = 10'000'000;
    vector<bool> composite(N + 1, false);
    composite[0] = composite[1] = true;
    for (long long p = 2; p * p <= N; ++p)
        if (!composite[p])
            for (long long m = p * p; m <= N; m += p) composite[m] = true;
    vector<int> primes_upto(N + 1, 0);
    for (int i = 1; i <= N; ++i) primes_upto[i] = primes_upto[i - 1] + !composite[i];

    int q;
    cin >> q;
    while (q--) {
        int n;
        long long k;
        cin >> n >> k;
        cout << power(primes_upto[n], k) << '\n';
    }
}
