// expect: WA
// Sums a receipt in an int: a long receipt of large prices overflows it.
#include <bits/stdc++.h>
using namespace std;

int main() {
    string line;
    while (getline(cin, line)) {
        istringstream in(line);
        int total = 0;
        long long price;
        while (in >> price) total += static_cast<int>(price);
        cout << total << '\n';
    }
}
