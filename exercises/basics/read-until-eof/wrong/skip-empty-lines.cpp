// expect: WA
// Skips empty lines instead of printing 0 for a cancelled sale.
#include <bits/stdc++.h>
using namespace std;

int main() {
    string line;
    while (getline(cin, line)) {
        if (line.empty()) continue;
        istringstream in(line);
        long long total = 0, price;
        while (in >> price) total += price;
        cout << total << '\n';
    }
}
