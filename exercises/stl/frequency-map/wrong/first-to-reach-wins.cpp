// expect: WA
// Ignores the alphabetical tie-break: the first hashtag to reach the top count stays trending.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    unordered_map<string, int> count;
    count.reserve(2 * n);
    string best;
    int best_count = 0;
    for (int i = 0; i < n; ++i) {
        string tag;
        cin >> tag;
        int c = ++count[tag];
        cout << c << '\n';
        if (c > best_count) best = tag, best_count = c;
    }
    cout << best << ' ' << best_count << '\n';
}
