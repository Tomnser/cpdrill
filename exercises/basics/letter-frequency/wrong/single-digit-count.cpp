// expect: WA
// Appends char('0' + count), which is only a digit for counts below 10.
string letter_census(const string& text) {
    array<int, 26> count{};
    for (unsigned char c : text) {
        if (isalpha(c)) ++count[tolower(c) - 'a'];
    }
    string result;
    for (int i = 0; i < 26; ++i) {
        if (count[i] > 0) {
            result += static_cast<char>('a' + i);
            result += static_cast<char>('0' + count[i]);
        }
    }
    return result;
}
