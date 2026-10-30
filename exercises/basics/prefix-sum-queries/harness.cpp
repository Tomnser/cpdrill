// Reads the input, calls range_sums, prints one answer per line.
#include <bits/stdc++.h>
using namespace std;

#include "user.cpp"

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<int> a(n);
    for (int& x : a) cin >> x;
    vector<pair<int, int>> queries(q);
    for (auto& [l, r] : queries) cin >> l >> r;
    for (long long answer : range_sums(a, queries)) cout << answer << '\n';
}
