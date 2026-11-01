// expect: WA
// Loops on !cin.eof(): when the input ends with a newline it prints one extra 0.
#include <bits/stdc++.h>
using namespace std;

int main() {
    string line;
    while (!cin.eof()) {
        getline(cin, line);
        istringstream in(line);
        long long total = 0, price;
        while (in >> price) total += price;
        cout << total << '\n';
    }
}
