// expect: WA|RE
// Uses isalnum instead of isalpha: digits index outside the array.
string letter_census(const string& text) {
    array<int, 26> count{};
    for (unsigned char c : text) {
        if (isalnum(c)) ++count[tolower(c) - 'a'];
    }
    string result;
    for (int i = 0; i < 26; ++i) {
        if (count[i] > 0) result += static_cast<char>('a' + i) + to_string(count[i]);
    }
    return result;
}
