// expect: WA
// Default priority_queue is a max-heap: it picks the teller who is free latest.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    // (minute the teller becomes free, teller number); smallest first.
    priority_queue<pair<long long, int>> free_at;
    for (int j = 1; j <= k; ++j) free_at.emplace(0, j);
    for (int i = 0; i < n; ++i) {
        long long t;
        cin >> t;
        auto [start, teller] = free_at.top();
        free_at.pop();
        long long finish = start + t;
        cout << teller << ' ' << finish << '\n';
        free_at.emplace(finish, teller);
    }
}
