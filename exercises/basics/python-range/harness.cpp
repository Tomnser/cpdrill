// Reads the queries, calls py_range, prints the count and the values of each result.
#include <bits/stdc++.h>
using namespace std;

#include "user.cpp"

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int q;
    cin >> q;
    while (q--) {
        long long start, stop, step;
        cin >> start >> stop >> step;
        vector<long long> values = py_range(start, stop, step);
        cout << values.size();
        for (long long x : values) cout << ' ' << x;
        cout << '\n';
    }
}
