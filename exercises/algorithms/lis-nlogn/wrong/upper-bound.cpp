// expect: WA
// Uses upper_bound: equal altitudes extend the series, which counts non-decreasing runs.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // ends[len - 1] = lowest altitude that can end a strictly rising series of length len
    vector<int> ends;
    for (int i = 0; i < n; ++i) {
        int h;
        cin >> h;
        auto it = upper_bound(ends.begin(), ends.end(), h);
        if (it == ends.end()) ends.push_back(h);
        else *it = h;
    }
    cout << ends.size() << '\n';
}
