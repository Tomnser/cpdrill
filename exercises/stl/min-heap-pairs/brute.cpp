// Scans every teller for each customer.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, k;
    cin >> n >> k;
    vector<long long> free_at(k + 1, 0);
    for (int i = 0; i < n; ++i) {
        long long t;
        cin >> t;
        int best = 1;
        for (int j = 2; j <= k; ++j)
            if (free_at[j] < free_at[best]) best = j;
        free_at[best] += t;
        cout << best << ' ' << free_at[best] << '\n';
    }
}
