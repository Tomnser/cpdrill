vector<long long> range_sums(const vector<int>& a, const vector<pair<int, int>>& queries) {
    vector<long long> answers;
    for (auto [l, r] : queries) {
        long long sum = 0;
        for (int i = l - 1; i < r; ++i) sum += a[i];
        answers.push_back(sum);
    }
    return answers;
}
