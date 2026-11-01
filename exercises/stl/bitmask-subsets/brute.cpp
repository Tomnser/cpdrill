// Recursive include/exclude over candidates with bitset<60>.
#include <bits/stdc++.h>
using namespace std;

int n, m;
vector<bitset<60>> skills;
map<int, long long> covering_by_size;

void go(int i, bitset<60> have, int size) {
    if (i == n) {
        if (size > 0 && static_cast<int>(have.count()) == m) covering_by_size[size]++;
        return;
    }
    go(i + 1, have, size);
    go(i + 1, have | skills[i], size + 1);
}

int main() {
    cin >> n >> m;
    skills.resize(n);
    for (auto& s : skills) {
        string row;
        cin >> row;
        for (int j = 0; j < m; ++j) s[j] = row[j] == '1';
    }
    go(0, {}, 0);
    if (covering_by_size.empty()) cout << -1 << '\n';
    else cout << covering_by_size.begin()->first << ' ' << covering_by_size.begin()->second << '\n';
}
