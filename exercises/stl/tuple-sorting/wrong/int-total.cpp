// expect: WA
// Sums a student's scores in an int: 2·10^5 scores of up to 10^9 overflow it.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // (student, -score, subject): each student's best record sorts first in their group.
    vector<tuple<string, long long, string>> rows(n);
    for (auto& [student, neg_score, subject] : rows) {
        cin >> student >> subject >> neg_score;
        neg_score = -neg_score;
    }
    sort(rows.begin(), rows.end());
    for (size_t i = 0; i < rows.size();) {
        const auto& [student, neg_best, best_subject] = rows[i];
        int total = 0;
        size_t j = i;
        for (; j < rows.size() && get<0>(rows[j]) == student; ++j) total -= static_cast<int>(get<1>(rows[j]));
        cout << student << ' ' << best_subject << ' ' << -neg_best << ' ' << total << '\n';
        i = j;
    }
}
