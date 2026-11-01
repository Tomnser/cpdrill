vector<long long> py_range(long long start, long long stop, long long step) {
    vector<long long> values;
    for (long long x = start; step > 0 ? x < stop : x > stop; x += step) values.push_back(x);
    return values;
}
