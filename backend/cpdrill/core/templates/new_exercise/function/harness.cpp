// Reads the input, calls the user's function, prints the result.
// The user's code is compiled as user.cpp and included below.
#include <bits/stdc++.h>
using namespace std;

#include "user.cpp"

int main() {
    long long a, b;
    cin >> a >> b;
    cout << add(a, b) << '\n';
}
