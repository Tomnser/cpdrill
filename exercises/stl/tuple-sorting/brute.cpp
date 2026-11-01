// Per-student scan with explicit comparisons, no sorting of records.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    map<string, vector<pair<string, long long>>> by_student;
    for (int i = 0; i < n; ++i) {
        string student, subject;
        long long score;
        cin >> student >> subject >> score;
        by_student[student].push_back({subject, score});
    }
    for (auto& [student, records] : by_student) {
        string best_subject = records[0].first;
        long long best = records[0].second, total = 0;
        for (auto& [subject, score] : records) {
            total += score;
            if (score > best || (score == best && subject < best_subject)) best = score, best_subject = subject;
        }
        cout << student << ' ' << best_subject << ' ' << best << ' ' << total << '\n';
    }
}
