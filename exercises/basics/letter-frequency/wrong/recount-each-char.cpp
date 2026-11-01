// expect: TLE
// Recounts the whole text for every letter it meets: O(n^2) on 10^6 characters.
string letter_census(const string& text) {
    array<int, 26> count{};
    for (unsigned char c : text) {
        if (isalpha(c)) {
            count[tolower(c) - 'a'] = static_cast<int>(count_if(text.begin(), text.end(), [&](unsigned char d) {
                return tolower(d) == tolower(c);
            }));
        }
    }
    string result;
    for (int i = 0; i < 26; ++i) {
        if (count[i] > 0) result += static_cast<char>('a' + i) + to_string(count[i]);
    }
    return result;
}
