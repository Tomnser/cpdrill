// expect: WA
// CPDRILL-PLACEHOLDER: one file per known bug the tests must reject. The first line declares
// the verdict(s) it must get (WA, TLE, RE, or alternatives like WA|RE); explain the bug below it.
// This one adds in int, so edge-01 (values near 10^18) is truncated.
long long add(long long a, long long b) {
    return static_cast<int>(a) + static_cast<int>(b);
}
