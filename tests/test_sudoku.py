"""Unit and integration tests for Sudoku board, logic engine, CSP, DLX, and DPLL SAT."""

import json
from pathlib import Path

import pytest

from puzzle_solver.models import PuzzleError
from puzzle_solver.sudoku import (
    LogicEngine,
    SOLVERS,
    count_solutions,
    explain_next_hint,
    generate_sudoku,
    grid_to_string,
    is_valid_solution,
    parse_grid,
    solve_ac3_csp,
    solve_csp_mrv_fc,
    solve_dlx,
    solve_dpll_sat,
    solve_logic_csp,
    solve_naive_backtracking,
    solve_with_logic,
)

DATASET = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "puzzles" / "sudoku_dataset.json").read_text(
        encoding="utf-8"
    )
)


def test_parse_grid_accepts_dots_and_zeros():
    g1 = parse_grid(DATASET[0]["grid"])
    g2 = parse_grid(DATASET[0]["grid"].replace("0", "."))
    assert g1 == g2
    assert len(grid_to_string(g1)) == 81


def test_parse_grid_rejects_wrong_length():
    with pytest.raises(PuzzleError):
        parse_grid("12345")


def test_parse_grid_rejects_duplicate_constraint():
    bad = "55" + "0" * 79
    with pytest.raises(PuzzleError, match="duplicate"):
        parse_grid(bad)


def test_logic_engine_solves_easy_puzzle():
    grid = parse_grid(DATASET[0]["grid"])
    solved_grid, hints, solved = solve_with_logic(grid)
    assert solved is True
    assert len(hints) > 0
    assert is_valid_solution(solved_grid, grid)


@pytest.mark.parametrize("level", [1, 2, 3])
def test_explain_next_hint_respects_levels(level):
    grid = parse_grid(DATASET[0]["grid"])
    hint = explain_next_hint(grid, max_level=level)
    assert hint is not None
    assert hint.level == level
    assert hint.rule
    assert hint.explanation
    if level < 3:
        assert hint.value is None
    else:
        assert hint.value in range(1, 10)


@pytest.mark.parametrize("algo_key", list(SOLVERS.keys()))
def test_all_solvers_solve_easy_sudoku(algo_key):
    grid = parse_grid(DATASET[0]["grid"])
    res = SOLVERS[algo_key](grid, timeout_s=5.0)
    assert res.solved is True
    assert res.solution is not None
    assert is_valid_solution(res.solution, grid)


def test_hard_and_evil_solved_by_dlx_and_hybrid():
    for idx in (4, 6, 7):  # Hard 1, AI Escargot, Inkala 2012
        grid = parse_grid(DATASET[idx]["grid"])
        r_dlx = solve_dlx(grid, timeout_s=5.0)
        assert r_dlx.solved is True
        assert is_valid_solution(r_dlx.solution, grid)

        r_hyb = solve_logic_csp(grid, timeout_s=5.0)
        assert r_hyb.solved is True
        assert is_valid_solution(r_hyb.solution, grid)


def test_csp_mrv_fc_and_ac3_agree_with_dlx():
    grid = parse_grid(DATASET[2]["grid"])  # Medium
    r_fc = solve_csp_mrv_fc(grid, timeout_s=5.0)
    r_ac3 = solve_ac3_csp(grid, timeout_s=5.0)
    r_dlx = solve_dlx(grid, timeout_s=5.0)
    r_naive = solve_naive_backtracking(grid, timeout_s=5.0)
    assert r_fc.solved and r_ac3.solved and r_dlx.solved and r_naive.solved
    assert r_fc.solution == r_ac3.solution == r_dlx.solution == r_naive.solution


def test_dpll_sat_solves_easy_and_medium():
    for idx in (0, 2):
        grid = parse_grid(DATASET[idx]["grid"])
        res = solve_dpll_sat(grid, timeout_s=8.0)
        assert res.solved is True
        assert is_valid_solution(res.solution, grid)
        assert res.extra["cnf_variables"] == 729


def test_already_solved_board_returns_no_hint():
    grid = parse_grid(DATASET[0]["grid"])
    solved = solve_dlx(grid).solution
    assert explain_next_hint(solved) is None


def test_record_steps_produces_trace():
    grid = parse_grid(DATASET[0]["grid"])
    res = solve_logic_csp(grid, record_steps=True)
    assert res.solved is True
    assert "steps" in res.extra
    assert len(res.extra["steps"]) > 0


def test_count_solutions_unique_and_multiple():
    grid = parse_grid(DATASET[0]["grid"])
    assert count_solutions(grid, limit=2) == 1

    solved = solve_dlx(grid).solution
    assert count_solutions(solved, limit=2) == 1

    empty = parse_grid("0" * 81)
    assert count_solutions(empty, limit=2) == 2


def test_count_solutions_rejects_bad_limit():
    grid = parse_grid(DATASET[0]["grid"])
    with pytest.raises(ValueError):
        count_solutions(grid, limit=0)


def test_generate_sudoku_is_deterministic_and_unique():
    first = generate_sudoku("easy", seed=123)
    second = generate_sudoku("easy", seed=123)
    assert first == second
    assert first["seed"] == 123
    assert first["difficulty"] == "easy"
    assert first["clues"] >= 36
    assert is_valid_solution(first["solution"], first["puzzle"])

    puzzle = parse_grid(grid_to_string(first["puzzle"]))
    assert count_solutions(puzzle, limit=2) == 1


@pytest.mark.parametrize(
    "difficulty,min_clues",
    [("easy", 36), ("medium", 28), ("hard", 28)],
)
def test_generate_sudoku_difficulty_clue_bounds(difficulty, min_clues):
    result = generate_sudoku(difficulty, seed=42)
    assert result["difficulty"] == difficulty
    assert result["clues"] >= min_clues
    assert is_valid_solution(result["solution"], result["puzzle"])


def test_generate_sudoku_rejects_bad_difficulty():
    with pytest.raises(PuzzleError):
        generate_sudoku("impossible", seed=1)


def test_generate_sudoku_rejects_bad_target_clues():
    with pytest.raises(PuzzleError):
        generate_sudoku("easy", seed=1, target_clues=5)
