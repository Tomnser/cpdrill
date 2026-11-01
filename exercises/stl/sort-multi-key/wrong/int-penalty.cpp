// expect: WA
// Reads the penalty into an int: values above 2^31 - 1 break the input.
#include <bits/stdc++.h>
using namespace std;

struct Team {
    string name;
    int solved;
    int penalty;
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
        if (a.penalty != b.penalty) return a.penalty < b.penalty;
        return a.name < b.name;
    });
    for (const auto& t : teams) cout << t.name << '\n';
}
