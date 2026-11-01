// expect: WA
// CPDRILL-PLACEHOLDER: one file per known bug the tests must reject. The first line declares
// the verdict(s) it must get (WA, TLE, RE, or alternatives like WA|RE); explain the bug below it.
// This one reads into int, so edge-01 (values near 10^18) cannot be read correctly.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int a, b;
    cin >> a >> b;
    cout << a + b << '\n';
}
