// expect: WA
// Adds pages in int: the total and the running load overflow beyond 2^31.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<int> a(n);
    for (auto& x : a) cin >> x;

    // Can k scribes copy everything with at most `limit` pages each? (limit >= every book)
    auto feasible = [&](long long limit) {
        int scribes = 1;
        int current = 0;
        for (int pages : a) {
            if (current + pages > limit) ++scribes, current = 0;
            current += pages;
        }
        return scribes <= k;
    };

    long long lo = *max_element(a.begin(), a.end());
    long long hi = accumulate(a.begin(), a.end(), 0);
    while (lo < hi) {  // invariant: hi is feasible, everything below lo is not
        long long mid = lo + (hi - lo) / 2;
        if (feasible(mid)) hi = mid;
        else lo = mid + 1;
    }
    cout << lo << '\n';
}
