// expect: WA|TLE|RE
// The loop variable is an int: values beyond 2^31 are truncated and the loop may never end
// (capped here so the bug cannot exhaust memory during validation).
vector<long long> py_range(long long start, long long stop, long long step) {
    vector<long long> values;
    for (int x = static_cast<int>(start); step > 0 ? x < stop : x > stop;
         x += static_cast<int>(step)) {
        values.push_back(x);
        if (values.size() > 300000) break;
    }
    return values;
}
