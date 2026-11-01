// expect: WA
// Puts the subject before the score in the tuple: the best subject becomes the alphabetically first one.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // (student, -score, subject): each student's best record sorts first in their group.
    vector<tuple<string, string, long long>> rows(n);
    for (auto& [student, subject, neg_score] : rows) {
        cin >> student >> subject >> neg_score;
        neg_score = -neg_score;
    }
    sort(rows.begin(), rows.end());
    for (size_t i = 0; i < rows.size();) {
        const auto& [student, best_subject, neg_best] = rows[i];
        long long total = 0;
        size_t j = i;
        for (; j < rows.size() && get<0>(rows[j]) == student; ++j) total -= get<2>(rows[j]);
        cout << student << ' ' << best_subject << ' ' << -neg_best << ' ' << total << '\n';
        i = j;
    }
}
