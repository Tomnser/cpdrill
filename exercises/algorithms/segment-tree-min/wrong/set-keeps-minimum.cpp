// expect: WA
// Treats a correction as min(old, new) at the leaf: a reading can never go up.
#include <bits/stdc++.h>
using namespace std;

struct MinTree {
    int n;
    vector<int> tree;  // leaves at n .. 2n-1
    explicit MinTree(const vector<int>& a) : n(static_cast<int>(a.size())), tree(2 * a.size()) {
        copy(a.begin(), a.end(), tree.begin() + n);
        for (int i = n - 1; i > 0; --i) tree[i] = min(tree[2 * i], tree[2 * i + 1]);
    }
    void set(int i, int value) {  // 0-based
        for (tree[i += n] = min(tree[i + n], value); i > 1; i /= 2) tree[i / 2] = min(tree[i], tree[i ^ 1]);
    }
    int query(int l, int r) const {  // min over [l, r), 0-based
        int best = INT_MAX;
        for (l += n, r += n; l < r; l /= 2, r /= 2) {
            if (l & 1) best = min(best, tree[l++]);
            if (r & 1) best = min(best, tree[--r]);
        }
        return best;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<int> t(n);
    for (int& x : t) cin >> x;
    MinTree st(t);
    string op;
    while (q--) {
        int a, b;
        cin >> op >> a >> b;
        if (op == "set") st.set(a - 1, b);
        else cout << st.query(a - 1, b) << '\n';
    }
}
