// expect: WA
// Combines keys with || so a lower penalty can beat more solved problems.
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
        return a.solved > b.solved || (a.penalty < b.penalty) || (a.penalty == b.penalty && a.name < b.name);
    });
    for (const auto& t : teams) cout << t.name << '\n';
}
