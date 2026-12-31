"""N-Queens CSP solver suite: Naive Backtracking, MRV + Forward Checking, Min-Conflicts."""

from .solver import (
    SOLVERS,
    count_nqueens_solutions,
    is_valid_nqueens,
    solve_min_conflicts,
    solve_nqueens_csp,
    solve_nqueens_naive,
)

__all__ = [
    "SOLVERS",
    "count_nqueens_solutions",
    "is_valid_nqueens",
    "solve_min_conflicts",
    "solve_nqueens_csp",
    "solve_nqueens_naive",
]
