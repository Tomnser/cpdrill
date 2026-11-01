// Computes the count first: k = ceil((stop - start) / step) when positive, else 0.
vector<long long> py_range(long long start, long long stop, long long step) {
    __int128 dist = static_cast<__int128>(stop) - start;
    __int128 s = step;
    if (s < 0) dist = -dist, s = -s;
    __int128 k = dist <= 0 ? 0 : (dist + s - 1) / s;
    vector<long long> values;
    for (__int128 i = 0; i < k; ++i) values.push_back(static_cast<long long>(start + i * step));
    return values;
}
