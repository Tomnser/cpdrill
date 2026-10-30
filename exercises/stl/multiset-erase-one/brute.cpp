#include <bits/stdc++.h>
using namespace std;

int main() {
    int q;
    cin >> q;
    vector<int> offers;
    string op;
    while (q--) {
        cin >> op;
        if (op == "add") {
            int x;
            cin >> x;
            offers.push_back(x);
        } else if (op == "remove") {
            int x;
            cin >> x;
            for (size_t i = 0; i < offers.size(); ++i) {
                if (offers[i] == x) {
                    offers.erase(offers.begin() + static_cast<long>(i));
                    break;
                }
            }
        } else if (op == "size") {
            cout << offers.size() << '\n';
        } else if (offers.empty()) {
            cout << "EMPTY\n";
        } else {
            int lo = offers[0], hi = offers[0];
            for (int x : offers) lo = min(lo, x), hi = max(hi, x);
            cout << lo << ' ' << hi << '\n';
        }
    }
}
