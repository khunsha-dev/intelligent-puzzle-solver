"""Independent Exploration #1: Sudoku via Exact Cover (Knuth's Algorithm X + Dancing Links).

Models 9x9 Sudoku as a 324-column Exact Cover binary matrix:
- 81 cell constraints:   each cell (r, c) contains exactly one digit
- 81 row constraints:    each row r contains digit d exactly once
- 81 col constraints:    each col c contains digit d exactly once
- 81 box constraints:    each 3x3 box b contains digit d exactly once

Each candidate placement (r, c, d) becomes a row with exactly 4 ones.
Dancing Links (circular doubly linked lists) supports O(1) cover/uncover
backtracking with the S-heuristic (pick column with fewest remaining nodes).
"""

from __future__ import annotations

import time

from ..models import SolverResult
from .board import Grid, copy_grid, is_valid_solution


class _DLXNode:
    __slots__ = ("left", "right", "up", "down", "col", "row_id")

    def __init__(self, col: _DLXColumn | None = None, row_id: tuple[int, int, int] | None = None) -> None:
        self.left: _DLXNode = self
        self.right: _DLXNode = self
        self.up: _DLXNode = self
        self.down: _DLXNode = self
        self.col: _DLXColumn | None = col
        self.row_id: tuple[int, int, int] | None = row_id


class _DLXColumn(_DLXNode):
    __slots__ = ("size", "name")

    def __init__(self, name: int) -> None:
        super().__init__(col=self)
        self.size: int = 0
        self.name: int = name


def _cover(col: _DLXColumn) -> None:
    col.right.left = col.left
    col.left.right = col.right
    row = col.down
    while row is not col:
        node = row.right
        while node is not row:
            node.down.up = node.up
            node.up.down = node.down
            assert node.col is not None
            node.col.size -= 1
            node = node.right
        row = row.down


def _uncover(col: _DLXColumn) -> None:
    row = col.up
    while row is not col:
        node = row.left
        while node is not row:
            assert node.col is not None
            node.col.size += 1
            node.down.up = node
            node.up.down = node
            node = node.left
        row = row.up
    col.right.left = col
    col.left.right = col


def _build_matrix(grid: Grid) -> tuple[_DLXColumn, list[_DLXColumn]]:
    header = _DLXColumn(-1)
    columns: list[_DLXColumn] = []
    prev: _DLXNode = header
    for col_idx in range(324):
        col = _DLXColumn(col_idx)
        columns.append(col)
        col.left = prev
        col.right = header
        prev.right = col
        header.left = col
        prev = col

    def add_row(r: int, c: int, d: int) -> list[_DLXNode]:
        b = (r // 3) * 3 + (c // 3)
        col_indices = (
            r * 9 + c,                  # Cell constraint (0..80)
            81 + r * 9 + (d - 1),       # Row-digit constraint (81..161)
            162 + c * 9 + (d - 1),      # Col-digit constraint (162..242)
            243 + b * 9 + (d - 1),      # Box-digit constraint (243..323)
        )
        first: _DLXNode | None = None
        last: _DLXNode | None = None
        nodes: list[_DLXNode] = []
        for idx in col_indices:
            col = columns[idx]
            node = _DLXNode(col=col, row_id=(r, c, d))
            node.up = col.up
            node.down = col
            col.up.down = node
            col.up = node
            col.size += 1
            if first is None:
                first = node
                last = node
            else:
                assert last is not None
                node.left = last
                node.right = first
                last.right = node
                first.left = node
                last = node
            nodes.append(node)
        return nodes

    for r in range(9):
        for c in range(9):
            val = grid[r][c]
            digits = (val,) if val != 0 else range(1, 10)
            for d in digits:
                add_row(r, c, d)

    return header, columns


def solve_dlx(grid: Grid, timeout_s: float = 5.0) -> SolverResult:
    """Solve 9x9 Sudoku using Algorithm X with Dancing Links (DLX)."""
    start = time.perf_counter()
    deadline = start + timeout_s
    header, _ = _build_matrix(grid)
    solution_rows: list[tuple[int, int, int]] = []
    nodes = 0
    backtracks = 0
    timed_out = False

    def search() -> bool:
        nonlocal nodes, backtracks, timed_out
        if nodes & 1023 == 0 and time.perf_counter() > deadline:
            timed_out = True
            return False
        if header.right is header:
            return True

        # S-heuristic: select column with minimum remaining options
        best_col: _DLXColumn | None = None
        cur = header.right
        while cur is not header:
            assert isinstance(cur, _DLXColumn)
            if best_col is None or cur.size < best_col.size:
                best_col = cur
                if best_col.size == 0:
                    return False
                if best_col.size == 1:
                    break
            cur = cur.right

        assert best_col is not None
        _cover(best_col)
        row = best_col.down
        while row is not best_col:
            nodes += 1
            assert row.row_id is not None
            solution_rows.append(row.row_id)
            j = row.right
            while j is not row:
                assert j.col is not None
                _cover(j.col)
                j = j.right

            if search():
                return True
            if timed_out:
                return False

            solution_rows.pop()
            backtracks += 1
            j = row.left
            while j is not row:
                assert j.col is not None
                _uncover(j.col)
                j = j.left
            row = row.down

        _uncover(best_col)
        return False

    found = search() and not timed_out
    sol_grid: Grid | None = None
    if found:
        sol_grid = copy_grid(grid)
        for r, c, d in solution_rows:
            sol_grid[r][c] = d
        found = is_valid_solution(sol_grid, grid)

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return SolverResult(
        algorithm="Algorithm X (DLX)",
        puzzle_type="sudoku",
        solved=found,
        solution=sol_grid if found else None,
        nodes_explored=nodes,
        backtracks=backtracks,
        runtime_ms=elapsed_ms,
        timed_out=timed_out,
        extra={"exact_cover_columns": 324},
    )


def count_solutions(grid: Grid, limit: int = 2, timeout_s: float = 5.0) -> int:
    """Count Sudoku solutions with Algorithm X, stopping at `limit` found solutions.

    Use `limit=2` as a fast uniqueness test: a return value of 1 means the board
    has exactly one solution, while 2 means it has more than one solution.
    If the search times out, the number of solutions found so far is returned.
    """
    if limit < 1:
        raise ValueError("limit must be a positive integer.")
    start = time.perf_counter()
    deadline = start + timeout_s
    header, _ = _build_matrix(grid)
    found = 0
    nodes = 0
    timed_out = False

    def search() -> bool:
        """Return True when the global `found` counter reached `limit`."""
        nonlocal found, nodes, timed_out
        if nodes & 1023 == 0 and time.perf_counter() > deadline:
            timed_out = True
            return True
        if header.right is header:
            found += 1
            return found >= limit

        best_col: _DLXColumn | None = None
        cur = header.right
        while cur is not header:
            if best_col is None or cur.size < best_col.size:
                best_col = cur
                if best_col.size == 0:
                    return False
                if best_col.size == 1:
                    break
            cur = cur.right

        assert best_col is not None
        _cover(best_col)
        row = best_col.down
        while row is not best_col:
            nodes += 1
            j = row.right
            while j is not row:
                _cover(j.col)
                j = j.right

            if search():
                _uncover(best_col)
                return True

            j = row.left
            while j is not row:
                _uncover(j.col)
                j = j.left
            row = row.down

        _uncover(best_col)
        return False

    search()
    return found
