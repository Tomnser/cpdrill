#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int q;
    cin >> q;
    multiset<int> offers;
    string op;
    while (q--) {
        cin >> op;
        if (op == "add") {
            int x;
            cin >> x;
            offers.insert(x);
        } else if (op == "remove") {
            int x;
            cin >> x;
            auto it = offers.find(x);
            if (it != offers.end()) offers.erase(it);
        } else if (op == "size") {
            cout << offers.size() << '\n';
        } else if (offers.empty()) {
            cout << "EMPTY\n";
        } else {
            cout << *offers.begin() << ' ' << *offers.rbegin() << '\n';
        }
    }
}
