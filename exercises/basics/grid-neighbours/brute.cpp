// Tries every offset in a 3x3 window and keeps those at the right distance.
vector<string> count_mines(const vector<string>& grid, int k) {
    vector<string> result = grid;
    for (size_t r = 0; r < grid.size(); ++r) {
        for (size_t c = 0; c < grid[r].size(); ++c) {
            if (grid[r][c] == '*') continue;
            int mines = 0;
            for (int i = -1; i <= 1; ++i) {
                for (int j = -1; j <= 1; ++j) {
                    if ((i == 0 && j == 0) || (k == 4 && i != 0 && j != 0)) continue;
                    long nr = static_cast<long>(r) + i, nc = static_cast<long>(c) + j;
                    if (nr < 0 || nc < 0 || nr >= static_cast<long>(grid.size()) ||
                        nc >= static_cast<long>(grid[r].size()))
                        continue;
                    mines += grid[nr][nc] == '*';
                }
            }
            result[r][c] = static_cast<char>('0' + mines);
        }
    }
    return result;
}
