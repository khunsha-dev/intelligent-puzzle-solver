"""Sudoku representation, logic inference, CSP, DLX, and DPLL SAT solvers."""

from .board import (
    ALL_CELLS,
    ALL_DIGITS,
    PEERS,
    UNITS,
    UNITS_OF,
    copy_grid,
    count_givens,
    format_grid,
    grid_to_string,
    is_complete,
    is_consistent,
    is_valid_solution,
    parse_grid,
    validate_move,
)
from .csp_solver import (
    solve_ac3_csp,
    solve_csp_mrv_fc,
    solve_logic_csp,
    solve_naive_backtracking,
)
from .dlx_solver import count_solutions, solve_dlx
from .generator import DIFFICULTIES, generate_sudoku, grade_difficulty
from .logic_engine import LogicEngine, explain_next_hint, solve_with_logic
from .sat_solver import solve_dpll_sat

SOLVERS = {
    "naive": solve_naive_backtracking,
    "csp": solve_csp_mrv_fc,
    "ac3": solve_ac3_csp,
    "logic_csp": solve_logic_csp,
    "dlx": solve_dlx,
    "sat": solve_dpll_sat,
}

__all__ = [
    "ALL_CELLS",
    "ALL_DIGITS",
    "PEERS",
    "UNITS",
    "UNITS_OF",
    "SOLVERS",
    "DIFFICULTIES",
    "LogicEngine",
    "generate_sudoku",
    "grade_difficulty",
    "copy_grid",
    "count_givens",
    "count_solutions",
    "explain_next_hint",
    "format_grid",
    "grid_to_string",
    "is_complete",
    "is_consistent",
    "is_valid_solution",
    "parse_grid",
    "solve_ac3_csp",
    "solve_csp_mrv_fc",
    "solve_dlx",
    "solve_dpll_sat",
    "solve_logic_csp",
    "solve_naive_backtracking",
    "solve_with_logic",
    "validate_move",
]
