// expect: TLE
// Tries limits one by one from the largest book upwards: up to 2·10^14 checks.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<long long> a(n);
    for (auto& x : a) cin >> x;

    // Can k scribes copy everything with at most `limit` pages each? (limit >= every book)
    auto feasible = [&](long long limit) {
        int scribes = 1;
        long long current = 0;
        for (long long pages : a) {
            if (current + pages > limit) ++scribes, current = 0;
            current += pages;
        }
        return scribes <= k;
    };

    long long lo = *max_element(a.begin(), a.end());
    long long hi = accumulate(a.begin(), a.end(), 0LL);
    while (!feasible(lo)) ++lo;
    (void)hi;
    cout << lo << '\n';
}
