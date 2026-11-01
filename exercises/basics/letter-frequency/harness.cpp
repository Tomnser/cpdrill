// Reads one line of text, calls letter_census, prints the result.
#include <bits/stdc++.h>
using namespace std;

#include "user.cpp"

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string text;
    getline(cin, text);
    cout << letter_census(text) << '\n';
}
