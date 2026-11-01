// expect: WA
// Puts the teller number first in the pair, so the heap orders by teller, not by time.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    // (minute the teller becomes free, teller number); smallest first.
    priority_queue<pair<int, long long>, vector<pair<int, long long>>, greater<>> free_at;
    for (int j = 1; j <= k; ++j) free_at.emplace(j, 0);
    for (int i = 0; i < n; ++i) {
        long long t;
        cin >> t;
        auto [teller, start] = free_at.top();
        free_at.pop();
        long long finish = start + t;
        cout << teller << ' ' << finish << '\n';
        free_at.emplace(teller, finish);
    }
}
