// expect: TLE
// Scans all k tellers per customer: O(nk) = 4·10^10.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    // (minute the teller becomes free, teller number); smallest first.
    vector<long long> free_at(k + 1, 0);
    for (int i = 0; i < n; ++i) {
        long long t;
        cin >> t;
        int teller = 1;
        for (int j = 2; j <= k; ++j)
            if (free_at[j] < free_at[teller]) teller = j;
        free_at[teller] += t;
        cout << teller << ' ' << free_at[teller] << '\n';
    }
}
