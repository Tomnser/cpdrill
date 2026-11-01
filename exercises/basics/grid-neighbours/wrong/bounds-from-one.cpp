// expect: WA
// Off-by-one bounds check (nr > 0, nc > 0): mines in row 0 and column 0 are never counted.
vector<string> count_mines(const vector<string>& grid, int k) {
    static const int dr[] = {-1, 1, 0, 0, -1, -1, 1, 1};
    static const int dc[] = {0, 0, -1, 1, -1, 1, -1, 1};
    const int rows = static_cast<int>(grid.size());
    const int cols = static_cast<int>(grid[0].size());
    vector<string> result = grid;
    for (int r = 0; r < rows; ++r) {
        for (int c = 0; c < cols; ++c) {
            if (grid[r][c] == '*') continue;
            int mines = 0;
            for (int d = 0; d < k; ++d) {
                int nr = r + dr[d], nc = c + dc[d];
                if (nr > 0 && nr < rows && nc > 0 && nc < cols && grid[nr][nc] == '*') ++mines;
            }
            result[r][c] = static_cast<char>('0' + mines);
        }
    }
    return result;
}
