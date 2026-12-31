"""N-Queens solvers comparing naive backtracking, CSP (MRV + FC), and Min-Conflicts."""

from __future__ import annotations

import random
import time

from ..models import PuzzleError, SolverResult


def _validate_n(n: int) -> None:
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise PuzzleError(f"Board size N must be a positive integer, got {n!r}.")


def is_valid_nqueens(placement: list[int], n: int) -> bool:
    """Verify placement[row] == col satisfies all N-Queens constraints."""
    if len(placement) != n:
        return False
    cols: set[int] = set()
    diag1: set[int] = set()
    diag2: set[int] = set()
    for r, c in enumerate(placement):
        if not (0 <= c < n):
            return False
        if c in cols or (r - c) in diag1 or (r + c) in diag2:
            return False
        cols.add(c)
        diag1.add(r - c)
        diag2.add(r + c)
    return True


def solve_nqueens_naive(n: int, timeout_s: float = 5.0) -> SolverResult:
    """Baseline: row-by-row chronological backtracking with conflict check."""
    _validate_n(n)
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    placement = [-1] * n
    nodes = 0
    backtracks = 0
    timed_out = False

    def safe(row: int, col: int) -> bool:
        for r in range(row):
            c = placement[r]
            if c == col or abs(c - col) == row - r:
                return False
        return True

    def backtrack(row: int) -> bool:
        nonlocal nodes, backtracks, timed_out
        if nodes & 1023 == 0 and time.perf_counter() > deadline:
            timed_out = True
            return False
        if row == n:
            return True
        for col in range(n):
            nodes += 1
            if safe(row, col):
                placement[row] = col
                if backtrack(row + 1):
                    return True
                if timed_out:
                    return False
                placement[row] = -1
                backtracks += 1
        return False

    solved = backtrack(0) and not timed_out and is_valid_nqueens(placement, n)
    return SolverResult(
        algorithm="Naive Backtracking",
        puzzle_type="nqueens",
        solved=solved,
        solution=placement if solved else None,
        nodes_explored=nodes,
        backtracks=backtracks,
        runtime_ms=(time.perf_counter() - t0) * 1000.0,
        timed_out=timed_out,
        extra={"n": n},
    )


def solve_nqueens_csp(n: int, timeout_s: float = 5.0) -> SolverResult:
    """CSP solver using MRV variable ordering and Forward Checking pruning."""
    _validate_n(n)
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    nodes = 0
    backtracks = 0
    timed_out = False

    domains: list[set[int]] = [set(range(n)) for _ in range(n)]
    assignment: dict[int, int] = {}

    def select_mrv(dom: list[set[int]]) -> int | None:
        best_r: int | None = None
        best_size = n + 1
        for r in range(n):
            if r not in assignment:
                sz = len(dom[r])
                if sz < best_size:
                    best_size = sz
                    best_r = r
                    if sz <= 1:
                        break
        return best_r

    def search(dom: list[set[int]]) -> bool:
        nonlocal nodes, backtracks, timed_out
        if nodes & 511 == 0 and time.perf_counter() > deadline:
            timed_out = True
            return False
        row = select_mrv(dom)
        if row is None:
            return True
        if not dom[row]:
            return False
        for col in sorted(dom[row]):
            nodes += 1
            assignment[row] = col
            next_dom = [d.copy() for d in dom]
            next_dom[row] = {col}
            consistent = True
            for r in range(n):
                if r in assignment:
                    continue
                diff = abs(r - row)
                next_dom[r].discard(col)
                next_dom[r].discard(col + diff)
                next_dom[r].discard(col - diff)
                if not next_dom[r]:
                    consistent = False
                    break
            if consistent and search(next_dom):
                return True
            del assignment[row]
            if timed_out:
                return False
            backtracks += 1
        return False

    ok = search(domains) and not timed_out
    sol = [assignment[r] for r in range(n)] if ok else None
    solved = sol is not None and is_valid_nqueens(sol, n)
    return SolverResult(
        algorithm="CSP (MRV + FC)",
        puzzle_type="nqueens",
        solved=solved,
        solution=sol if solved else None,
        nodes_explored=nodes,
        backtracks=backtracks,
        runtime_ms=(time.perf_counter() - t0) * 1000.0,
        timed_out=timed_out,
        extra={"n": n},
    )


def solve_min_conflicts(
    n: int,
    max_steps: int = 10000,
    seed: int = 42,
    timeout_s: float = 5.0,
) -> SolverResult:
    """Iterative local search (Min-Conflicts) with deterministic seed."""
    _validate_n(n)
    if n in (2, 3):
        return SolverResult(
            algorithm="Min-Conflicts",
            puzzle_type="nqueens",
            solved=False,
            runtime_ms=0.0,
            extra={"n": n, "reason": "No solution exists for N=2 or N=3"},
        )
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    rng = random.Random(seed)
    queens = [rng.randrange(n) for _ in range(n)]

    col_cnt = [0] * n
    d1_cnt = [0] * (2 * n)
    d2_cnt = [0] * (2 * n)
    for r, c in enumerate(queens):
        col_cnt[c] += 1
        d1_cnt[r - c + n] += 1
        d2_cnt[r + c] += 1

    def conflicts(r: int, c: int) -> int:
        total = col_cnt[c] + d1_cnt[r - c + n] + d2_cnt[r + c]
        if queens[r] == c:
            total -= 3
        return total

    steps = 0
    timed_out = False
    while steps < max_steps:
        if steps & 255 == 0 and time.perf_counter() > deadline:
            timed_out = True
            break
        conflicted = [r for r in range(n) if conflicts(r, queens[r]) > 0]
        if not conflicted:
            return SolverResult(
                algorithm="Min-Conflicts",
                puzzle_type="nqueens",
                solved=is_valid_nqueens(queens, n),
                solution=queens,
                nodes_explored=steps,
                runtime_ms=(time.perf_counter() - t0) * 1000.0,
                extra={"n": n, "seed": seed},
            )
        r = rng.choice(conflicted)
        old_c = queens[r]
        best_c = old_c
        best_val = n * 4
        ties: list[int] = []
        for c in range(n):
            val = conflicts(r, c)
            if val < best_val:
                best_val = val
                ties = [c]
            elif val == best_val:
                ties.append(c)
        best_c = rng.choice(ties)
        if best_c != old_c:
            col_cnt[old_c] -= 1
            d1_cnt[r - old_c + n] -= 1
            d2_cnt[r + old_c] -= 1
            queens[r] = best_c
            col_cnt[best_c] += 1
            d1_cnt[r - best_c + n] += 1
            d2_cnt[r + best_c] += 1
        steps += 1

    solved = is_valid_nqueens(queens, n)
    return SolverResult(
        algorithm="Min-Conflicts",
        puzzle_type="nqueens",
        solved=solved,
        solution=queens if solved else None,
        nodes_explored=steps,
        runtime_ms=(time.perf_counter() - t0) * 1000.0,
        timed_out=timed_out,
        extra={"n": n, "seed": seed},
    )


def count_nqueens_solutions(
    n: int,
    limit: int | None = None,
    timeout_s: float = 5.0,
) -> int:
    """Count distinct N-Queens solutions using bitmask backtracking.

    Stops early once `limit` solutions are found, which keeps large boards
    practical for sanity checks (e.g. N=8 has 92 solutions, N=8 with limit=5
    returns 5). If the search times out, the count found so far is returned.
    """
    _validate_n(n)
    if limit is not None and limit < 1:
        raise PuzzleError("limit must be a positive integer or None.")
    deadline = time.perf_counter() + timeout_s
    full = (1 << n) - 1
    count = 0
    nodes = 0
    timed_out = False

    def search(cols: int, diag1: int, diag2: int) -> None:
        nonlocal count, nodes, timed_out
        if timed_out or (limit is not None and count >= limit):
            return
        nodes += 1
        if nodes & 1023 == 0 and time.perf_counter() > deadline:
            timed_out = True
            return
        if cols == full:
            count += 1
            return
        free = full & ~(cols | diag1 | diag2)
        while free and not (limit is not None and count >= limit):
            bit = free & -free
            free -= bit
            search(cols | bit, (diag1 | bit) << 1, (diag2 | bit) >> 1)

    search(0, 0, 0)
    return count


SOLVERS = {
    "naive": solve_nqueens_naive,
    "csp": solve_nqueens_csp,
    "min_conflicts": solve_min_conflicts,
}
