// DP over (scribes used, books copied): O(k n^2).
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, k;
    cin >> n >> k;
    vector<long long> pre(n + 1, 0);
    for (int i = 1; i <= n; ++i) {
        long long x;
        cin >> x;
        pre[i] = pre[i - 1] + x;
    }
    const long long INF = LLONG_MAX;
    // best[i] = smallest maximum load copying the first i books with the scribes so far
    vector<long long> best(n + 1, INF);
    best[0] = 0;
    for (int s = 0; s < k; ++s) {
        vector<long long> next = best;  // this scribe may stay idle
        for (int i = 1; i <= n; ++i)
            for (int j = 0; j < i; ++j)
                if (best[j] != INF) next[i] = min(next[i], max(best[j], pre[i] - pre[j]));
        best = next;
    }
    cout << best[n] << '\n';
}
