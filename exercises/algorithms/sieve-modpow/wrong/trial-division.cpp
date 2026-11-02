// expect: TLE
// Counts primes by trial division for every request: O(n √n) each.
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1'000'000'007;

long long power(long long base, long long exp) {
    long long result = 1;
    base %= MOD;
    for (; exp > 0; exp >>= 1) {
        if (exp & 1) result = result * base % MOD;
        base = base * base % MOD;
    }
    return result;
}

bool is_prime(int x) {
    if (x < 2) return false;
    for (int d = 2; d * d <= x; ++d)
        if (x % d == 0) return false;
    return true;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int q;
    cin >> q;
    while (q--) {
        int n;
        long long k;
        cin >> n >> k;
        long long count = 0;
        for (int x = 2; x <= n; ++x) count += is_prime(x);
        cout << power(count, k) << '\n';
    }
}
