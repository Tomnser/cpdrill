// Recounts with a sorted map at the end; running counts by rescanning the prefix.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<string> tags(n);
    for (auto& t : tags) cin >> t;
    for (int i = 0; i < n; ++i) cout << count(tags.begin(), tags.begin() + i + 1, tags[i]) << '\n';
    map<string, int> total;
    for (auto& t : tags) total[t]++;
    auto best = total.begin();
    for (auto it = total.begin(); it != total.end(); ++it)
        if (it->second > best->second) best = it;
    cout << best->first << ' ' << best->second << '\n';
}
