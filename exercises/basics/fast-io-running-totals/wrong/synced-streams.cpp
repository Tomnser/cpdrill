// expect: TLE
// Default iostreams (synchronised with stdio, cin tied to cout) and endl: about 1.5 s of CPU
// on the max tests.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    long long total = 0;
    for (int i = 0; i < n; ++i) {
        long long a;
        cin >> a;
        total += a;
        cout << total << endl;
    }
}
