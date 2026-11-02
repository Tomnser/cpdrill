// expect: TLE|WA|RE
// Converts shelf numbers to 0-based: an update at index 0 never moves (0 & -0 == 0) and loops forever.
#include <bits/stdc++.h>
using namespace std;

struct Fenwick {
    int n;
    vector<long long> tree;  // 1-based
    explicit Fenwick(int size) : n(size), tree(size + 1, 0) {}
    void add(int i, long long delta) {
        for (; i <= n; i += i & -i) tree[i] += delta;
    }
    long long prefix(int i) const {
        long long sum = 0;
        for (; i > 0; i -= i & -i) sum += tree[i];
        return sum;
    }
    long long range(int l, int r) const { return prefix(r) - prefix(l - 1); }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    Fenwick fw(n);
    for (int i = 1; i <= n; ++i) {
        long long a;
        cin >> a;
        fw.add(i - 1, a);
    }
    string op;
    while (q--) {
        cin >> op;
        if (op == "add") {
            int i;
            long long x;
            cin >> i >> x;
            fw.add(i - 1, x);
        } else {
            int l, r;
            cin >> l >> r;
            cout << fw.range(l - 1, r - 1) << '\n';
        }
    }
}
