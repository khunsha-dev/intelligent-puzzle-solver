"""Tests for the CLI entry point: solve, hint, compare and generate commands."""

import json
from pathlib import Path

from puzzle_solver.cli import main

DATASET = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "puzzles" / "sudoku_dataset.json").read_text(
        encoding="utf-8"
    )
)


def test_cli_solve_sudoku_preset(capsys):
    assert main(["solve", "sudoku", "--algo", "dlx", "--timeout", "5"]) == 0
    out = capsys.readouterr().out
    assert "Algorithm X (DLX)" in out
    assert "Solved:         True" in out


def test_cli_hint_json(capsys):
    grid = DATASET[0]["grid"]
    assert main(["hint", "--input", grid, "--level", "3", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["rule"]
    assert payload["level"] == 3


def test_cli_generate_json(capsys):
    assert main(["generate", "--difficulty", "easy", "--seed", "7", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["difficulty"] == "easy"
    assert payload["seed"] == 7
    assert len(payload["puzzle"]) == 9


def test_cli_compare_nqueens(capsys):
    assert main(["compare", "nqueens", "--input", "6"]) == 0
    out = capsys.readouterr().out
    assert "CSP (MRV + FC)" in out


def test_cli_invalid_input_returns_error_code(capsys):
    code = main(["solve", "sudoku", "--input", "123"])
    assert code == 2
    assert "Error:" in capsys.readouterr().err
