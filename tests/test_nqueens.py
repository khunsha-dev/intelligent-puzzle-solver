"""Unit tests for N-Queens CSP, Naive Backtracking, and Min-Conflicts solvers."""

import pytest

from puzzle_solver.models import PuzzleError
from puzzle_solver.nqueens import (
    count_nqueens_solutions,
    is_valid_nqueens,
    solve_min_conflicts,
    solve_nqueens_csp,
    solve_nqueens_naive,
)


@pytest.mark.parametrize("n", [1, 4, 8, 12])
def test_nqueens_solvers_produce_valid_boards(n):
    for fn in (solve_nqueens_naive, solve_nqueens_csp, solve_min_conflicts):
        res = fn(n, timeout_s=4.0)
        assert res.solved is True
        assert res.solution is not None
        assert is_valid_nqueens(res.solution, n)


def test_nqueens_impossible_sizes():
    for n in (2, 3):
        assert solve_nqueens_naive(n).solved is False
        assert solve_nqueens_csp(n).solved is False
        assert solve_min_conflicts(n).solved is False


def test_nqueens_csp_scales_to_20():
    res = solve_nqueens_csp(20, timeout_s=4.0)
    assert res.solved is True
    assert is_valid_nqueens(res.solution, 20)


def test_invalid_n_raises():
    with pytest.raises(PuzzleError):
        solve_nqueens_csp(0)


def test_nqueens_solution_counts_match_known_values():
    assert count_nqueens_solutions(1) == 1
    assert count_nqueens_solutions(4) == 2
    assert count_nqueens_solutions(6) == 4
    assert count_nqueens_solutions(8) == 92


def test_nqueens_solution_counter_respects_limit():
    assert count_nqueens_solutions(8, limit=5) == 5


def test_nqueens_solution_counter_rejects_bad_limit():
    with pytest.raises(PuzzleError):
        count_nqueens_solutions(8, limit=0)
