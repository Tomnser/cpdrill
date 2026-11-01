#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string line;
    while (getline(cin, line)) {
        istringstream in(line);
        long long total = 0, price;
        while (in >> price) total += price;
        cout << total << '\n';
    }
}
