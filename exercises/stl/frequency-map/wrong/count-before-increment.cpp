// expect: WA
// Prints the count before adding this occurrence (off by one).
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
        cout << count[tag] << '\n';
        int c = ++count[tag];
        if (c > best_count || (c == best_count && tag < best)) best = tag, best_count = c;
    }
    cout << best << ' ' << best_count << '\n';
}
