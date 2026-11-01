// expect: WA
// Always loops while x < stop, so every negative-step range comes out empty.
vector<long long> py_range(long long start, long long stop, long long step) {
    vector<long long> values;
    for (long long x = start; x < stop; x += step) values.push_back(x);
    return values;
}
