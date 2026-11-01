#include <cstdio>

int main() {
    int n;
    if (std::scanf("%d", &n) != 1) return 1;
    long long total = 0;
    for (int i = 0; i < n; ++i) {
        long long a;
        if (std::scanf("%lld", &a) != 1) return 1;
        total += a;
        std::printf("%lld\n", total);
    }
}
