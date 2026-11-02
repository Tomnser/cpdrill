// expect: WA
// Takes every photo higher than the last one taken: an early high photo blocks a longer series.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // ends[len - 1] = lowest altitude that can end a strictly rising series of length len
    vector<int> ends;
    long long last = LLONG_MIN;
    for (int i = 0; i < n; ++i) {
        int h;
        cin >> h;
        if (h > last) ends.push_back(h), last = h;
    }
    cout << ends.size() << '\n';
}
