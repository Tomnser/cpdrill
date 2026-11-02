// expect: WA
// Assumes the answer is max(largest book, ceil(total / k)): contiguous runs usually cannot be balanced that well.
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
    lo = max(lo, (hi + k - 1) / k);
    (void)feasible;
    cout << lo << '\n';
}
