// expect: TLE
// Keeps (hashtag, count) pairs in a vector and searches it linearly: O(n·d).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<pair<string, int>> count;
    string best;
    int best_count = 0;
    for (int i = 0; i < n; ++i) {
        string tag;
        cin >> tag;
        auto it = find_if(count.begin(), count.end(), [&](const auto& p) { return p.first == tag; });
        if (it == count.end()) it = count.insert(count.end(), {tag, 0});
        int c = ++it->second;
        cout << c << '\n';
        if (c > best_count || (c == best_count && tag < best)) best = tag, best_count = c;
    }
    cout << best << ' ' << best_count << '\n';
}
