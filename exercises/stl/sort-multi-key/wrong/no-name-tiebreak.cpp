// expect: WA
// Forgets the last key: teams tied on solved and penalty come out in arbitrary order.
#include <bits/stdc++.h>
using namespace std;

struct Team {
    string name;
    int solved;
    long long penalty;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<Team> teams(n);
    for (auto& t : teams) cin >> t.name >> t.solved >> t.penalty;
    sort(teams.begin(), teams.end(), [](const Team& a, const Team& b) {
        if (a.solved != b.solved) return a.solved > b.solved;
        return a.penalty < b.penalty;
    });
    for (const auto& t : teams) cout << t.name << '\n';
}
