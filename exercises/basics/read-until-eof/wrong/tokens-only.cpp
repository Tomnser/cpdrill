// expect: WA
// Reads tokens with cin >>, which skips newlines, so it cannot tell receipts apart: prints one
// grand total.
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long total = 0, price;
    bool any = false;
    while (cin >> price) total += price, any = true;
    if (any) cout << total << '\n';
}
