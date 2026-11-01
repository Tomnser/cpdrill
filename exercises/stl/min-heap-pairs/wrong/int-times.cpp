// expect: WA
// Stores minutes as int: finish times reach 2·10^14.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    // (minute the teller becomes free, teller number); smallest first.
    priority_queue<pair<int, int>, vector<pair<int, int>>, greater<>> free_at;
    for (int j = 1; j <= k; ++j) free_at.emplace(0, j);
    for (int i = 0; i < n; ++i) {
        long long t;
        cin >> t;
        auto [start, teller] = free_at.top();
        free_at.pop();
        int finish = static_cast<int>(start + t);
        cout << teller << ' ' << finish << '\n';
        free_at.emplace(finish, teller);
    }
}
