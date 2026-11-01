// Reads all of stdin as bytes and splits it on '\n' by hand.
#include <bits/stdc++.h>
using namespace std;

int main() {
    string data((istreambuf_iterator<char>(cin)), istreambuf_iterator<char>());
    if (data.empty()) return 0;
    if (data.back() != '\n') data += '\n';
    long long total = 0, value = 0;
    bool in_number = false, negative = false;
    for (char c : data) {
        if (c == '-') {
            negative = true;
        } else if (isdigit(static_cast<unsigned char>(c))) {
            value = value * 10 + (c - '0');
            in_number = true;
        } else {
            if (in_number) total += negative ? -value : value;
            value = 0, in_number = false, negative = false;
            if (c == '\n') {
                printf("%lld\n", total);
                total = 0;
            }
        }
    }
}
