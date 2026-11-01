// expect: WA|RE
// Builds skill masks with 1 << j, an int shift: undefined for j >= 31, wrong bits in practice.
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<unsigned long long> skills(n, 0);
    for (auto& s : skills) {
        string row;
        cin >> row;
        for (int j = 0; j < m; ++j)
            if (row[j] == '1') s |= 1 << j;
    }
    const unsigned long long all = (1ULL << m) - 1;  // m <= 60
    // cover[mask] = skills of the team `mask`, built from the mask without its lowest member.
    vector<unsigned long long> cover(1u << n, 0);
    int best = n + 1;
    long long ways = 0;
    for (unsigned mask = 1; mask < (1u << n); ++mask) {
        cover[mask] = cover[mask & (mask - 1)] | skills[__builtin_ctz(mask)];
        if (cover[mask] != all) continue;
        int size = __builtin_popcount(mask);
        if (size < best) best = size, ways = 0;
        if (size == best) ++ways;
    }
    if (best > n) cout << -1 << '\n';
    else cout << best << ' ' << ways << '\n';
}
