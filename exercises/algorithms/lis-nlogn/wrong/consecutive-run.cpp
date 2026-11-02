// expect: WA
// Finds the longest rising run of consecutive photos, but picked photos may skip others.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    // ends[len - 1] = lowest altitude that can end a strictly rising series of length len
    vector<int> ends;
    int run = 0, prev = 0;
    size_t longest = 0;
    for (int i = 0; i < n; ++i) {
        int h;
        cin >> h;
        run = (i > 0 && h > prev) ? run + 1 : 1;
        prev = h;
        longest = max(longest, static_cast<size_t>(run));
    }
    cout << longest << '\n';
}
