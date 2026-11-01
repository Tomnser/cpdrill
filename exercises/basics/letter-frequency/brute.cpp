string letter_census(const string& text) {
    map<char, long long> count;
    for (char c : text) {
        if (c >= 'A' && c <= 'Z') c = static_cast<char>(c - 'A' + 'a');
        if (c >= 'a' && c <= 'z') count[c]++;
    }
    ostringstream out;
    for (auto [letter, n] : count) out << letter << n;
    return out.str();
}
