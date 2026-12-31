"""Tests for the web API dispatcher and benchmark pipeline."""

import json
from pathlib import Path

from puzzle_solver.benchmarks import load_datasets
from puzzle_solver.web.server import _dispatch_api


def test_health_and_presets():
    status, data = _dispatch_api("GET", "/api/health", {})
    assert status == 200
    assert data["status"] == "ok"

    status, presets = _dispatch_api("GET", "/api/presets", {})
    assert status == 200
    assert "sudoku" in presets and "sliding" in presets and "nqueens" in presets


def test_sudoku_solve_and_hint_endpoints():
    ds = load_datasets()
    raw = ds["sudoku"][0]["grid"]
    grid = [[int(raw[r * 9 + c]) for c in range(9)] for r in range(9)]

    status, hint_resp = _dispatch_api("POST", "/api/sudoku/hint", {"grid": grid, "level": 3})
    assert status == 200
    assert hint_resp["hint"]["rule"]

    status, solve_resp = _dispatch_api("POST", "/api/sudoku/solve", {"grid": grid, "algo": "dlx"})
    assert status == 200
    assert solve_resp["solved"] is True


def test_sliding_compare_endpoint():
    status, resp = _dispatch_api(
        "POST",
        "/api/sliding/compare",
        {"state": [4, 1, 2, 7, 5, 3, 0, 8, 6]},
    )
    assert status == 200
    assert resp["solvable"] is True
    assert len(resp["results"]) == 6


def test_nqueens_solve_endpoint():
    status, resp = _dispatch_api("POST", "/api/nqueens/solve", {"n": 8, "algo": "csp"})
    assert status == 200
    assert resp["solved"] is True
    assert len(resp["solution"]) == 8


def test_sudoku_generate_endpoint():
    status, resp = _dispatch_api(
        "POST", "/api/sudoku/generate", {"difficulty": "easy", "seed": 11}
    )
    assert status == 200
    assert resp["difficulty"] == "easy"
    assert resp["seed"] == 11
    assert resp["clues"] >= 36
    assert len(resp["puzzle"]) == 9

    status, _ = _dispatch_api("POST", "/api/sudoku/generate", {"difficulty": "impossible"})
    assert status == 400


def test_bad_endpoint_returns_404():
    status, _ = _dispatch_api("GET", "/api/nope", {})
    assert status == 404
