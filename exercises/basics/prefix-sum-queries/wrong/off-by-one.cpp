// expect: WA
// Uses pre[r] - pre[l], which drops a_l from every range.
vector<long long> range_sums(const vector<int>& a, const vector<pair<int, int>>& queries) {
    vector<long long> pre(a.size() + 1, 0);
    for (size_t i = 0; i < a.size(); ++i) pre[i + 1] = pre[i] + a[i];
    vector<long long> answers;
    for (auto [l, r] : queries) answers.push_back(pre[r] - pre[l]);
    return answers;
}
