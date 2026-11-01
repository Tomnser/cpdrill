// Insertion sort on (-solved, penalty, name) tuples.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<tuple<long long, long long, string>> rows;
    for (int i = 0; i < n; ++i) {
        string name;
        long long s, p;
        cin >> name >> s >> p;
        rows.emplace_back(-s, p, name);
    }
    for (int i = 1; i < n; ++i)
        for (int j = i; j > 0 && rows[j] < rows[j - 1]; --j) swap(rows[j], rows[j - 1]);
    for (auto& r : rows) cout << get<2>(r) << '\n';
}
