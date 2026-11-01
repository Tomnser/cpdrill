// Reads the grid, calls count_mines, prints the returned rows.
#include <bits/stdc++.h>
using namespace std;

#include "user.cpp"

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int rows, cols, k;
    cin >> rows >> cols >> k;
    vector<string> grid(rows);
    for (string& row : grid) cin >> row;
    for (const string& row : count_mines(grid, k)) cout << row << '\n';
}
