"""Command-line interface for the Intelligent Puzzle Solver Suite (CCP C02)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .benchmarks import generate_all_charts, load_datasets, run_all_benchmarks, save_reports
from .models import PuzzleError
from .nqueens import SOLVERS as NQUEENS_SOLVERS
from .sliding import SOLVERS as SLIDING_SOLVERS
from .sudoku import (
    SOLVERS as SUDOKU_SOLVERS,
    DIFFICULTIES,
    explain_next_hint,
    format_grid,
    generate_sudoku,
    parse_grid,
)
from .web import serve

ROOT_DIR = Path(__file__).resolve().parents[2]


def _cmd_solve(args: argparse.Namespace) -> int:
    if args.puzzle == "sudoku":
        raw = args.input
        if not raw:
            datasets = load_datasets()
            raw = datasets["sudoku"][0]["grid"]
            print(f"(No input provided; using preset '{datasets['sudoku'][0]['name']}')\n")
        grid = parse_grid(raw)
        solver = SUDOKU_SOLVERS[args.algo]
        res = solver(grid, timeout_s=args.timeout)
        print(f"Algorithm:      {res.algorithm}")
        print(f"Solved:         {res.solved} (timeout={res.timed_out})")
        print(f"Runtime:        {res.runtime_ms:.3f} ms")
        print(f"Nodes explored: {res.nodes_explored}")
        print(f"Backtracks:     {res.backtracks}")
        if res.solved and res.solution is not None:
            print("\nSolution:")
            print(format_grid(res.solution))
        return 0 if res.solved else 1

    if args.puzzle == "sliding":
        if args.input:
            state = tuple(int(x.strip()) for x in args.input.replace(" ", ",").split(",") if x.strip())
        else:
            datasets = load_datasets()
            state = tuple(datasets["sliding"][2]["state"])
            print(f"(No input provided; using preset '{datasets['sliding'][2]['name']}')\n")
        solver = SLIDING_SOLVERS[args.algo]
        res = solver(state, timeout_s=args.timeout)
        print(f"Algorithm:      {res.algorithm}")
        print(f"Solved:         {res.solved} (timeout={res.timed_out})")
        print(f"Runtime:        {res.runtime_ms:.3f} ms")
        print(f"Nodes expanded: {res.nodes_explored}")
        print(f"Path length:    {res.path_length}")
        if res.solved and res.solution:
            print(f"Moves:          {' -> '.join(res.solution['moves'])}")
        return 0 if res.solved else 1

    if args.puzzle == "nqueens":
        n = int(args.input) if args.input else 8
        solver = NQUEENS_SOLVERS[args.algo]
        res = solver(n, timeout_s=args.timeout)
        print(f"Algorithm:      {res.algorithm}")
        print(f"N:              {n}")
        print(f"Solved:         {res.solved} (timeout={res.timed_out})")
        print(f"Runtime:        {res.runtime_ms:.3f} ms")
        print(f"Nodes explored: {res.nodes_explored}")
        print(f"Backtracks:     {res.backtracks}")
        if res.solved and res.solution:
            print(f"Columns/row:    {res.solution}")
        return 0 if res.solved else 1

    raise PuzzleError(f"Unknown puzzle type: {args.puzzle}")


def _cmd_hint(args: argparse.Namespace) -> int:
    raw = args.input
    if not raw:
        datasets = load_datasets()
        raw = datasets["sudoku"][0]["grid"]
        print(f"(No input provided; using preset '{datasets['sudoku'][0]['name']}')\n")
    grid = parse_grid(raw)
    hint = explain_next_hint(grid, max_level=args.level)
    if hint is None:
        print("Board is already complete or unsolvable; no hint available.")
        return 1
    if args.json:
        print(json.dumps(hint.to_dict(), indent=2))
    else:
        print(f"Hint Level {hint.level} | Rule: {hint.rule}")
        print(f"Unit:        {hint.unit_name}")
        print(f"Summary:     {hint.summary}")
        print(f"Explanation: {hint.explanation}")
        if hint.eliminations:
            print(f"Eliminates:  {hint.eliminations}")
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    result = generate_sudoku(args.difficulty, seed=args.seed)
    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    print(
        f"Difficulty: {result['difficulty']} | Clues: {result['clues']} | "
        f"Seed: {result['seed']} | Logic-solvable: {result['logic_solvable']}"
    )
    print("\nPuzzle:")
    print(format_grid(result["puzzle"]))
    print("\nSolution:")
    print(format_grid(result["solution"]))
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    if args.puzzle == "sudoku":
        raw = args.input or load_datasets()["sudoku"][2]["grid"]
        grid = parse_grid(raw)
        print(f"{'Algorithm':<32} {'Solved':<8} {'Runtime (ms)':>13} {'Nodes':>10} {'Backtracks':>11}")
        print("-" * 78)
        for fn in SUDOKU_SOLVERS.values():
            res = fn(grid, timeout_s=args.timeout)
            status = "Yes" if res.solved else ("Timeout" if res.timed_out else "No")
            print(
                f"{res.algorithm:<32} {status:<8} {res.runtime_ms:>13.3f} "
                f"{res.nodes_explored:>10} {res.backtracks:>11}"
            )
        return 0

    if args.puzzle == "sliding":
        if args.input:
            state = tuple(int(x.strip()) for x in args.input.replace(" ", ",").split(",") if x.strip())
        else:
            state = tuple(load_datasets()["sliding"][3]["state"])
        print(f"{'Algorithm':<32} {'Solved':<8} {'Runtime (ms)':>13} {'Nodes':>10} {'Path Len':>9}")
        print("-" * 76)
        for fn in SLIDING_SOLVERS.values():
            res = fn(state, timeout_s=args.timeout)
            status = "Yes" if res.solved else ("Timeout" if res.timed_out else "No")
            plen = str(res.path_length) if res.path_length is not None else "—"
            print(
                f"{res.algorithm:<32} {status:<8} {res.runtime_ms:>13.3f} "
                f"{res.nodes_explored:>10} {plen:>9}"
            )
        return 0

    if args.puzzle == "nqueens":
        n = int(args.input) if args.input else 12
        print(f"{'Algorithm':<26} {'Solved':<8} {'Runtime (ms)':>13} {'Nodes':>10} {'Backtracks':>11}")
        print("-" * 72)
        for fn in NQUEENS_SOLVERS.values():
            res = fn(n, timeout_s=args.timeout)
            status = "Yes" if res.solved else ("Timeout" if res.timed_out else "No")
            print(
                f"{res.algorithm:<26} {status:<8} {res.runtime_ms:>13.3f} "
                f"{res.nodes_explored:>10} {res.backtracks:>11}"
            )
        return 0

    raise PuzzleError(f"Unknown puzzle type: {args.puzzle}")


def _cmd_benchmark(args: argparse.Namespace) -> int:
    payload = run_all_benchmarks(timeout_s=args.timeout)
    out_dir = Path(args.out_dir) if args.out_dir else ROOT_DIR / "results"
    paths = save_reports(payload, out_dir)
    charts = generate_all_charts(payload, out_dir / "charts")
    print(f"Benchmarks complete. Saved:\n  - {paths['markdown']}\n  - {paths['json']}\n  - {paths['csv']}\n  - {len(charts)} SVG charts in {out_dir / 'charts'}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    host = args.host or os.environ.get("PUZZLE_SOLVER_HOST", "127.0.0.1")
    port = args.port or int(os.environ.get("PUZZLE_SOLVER_PORT", "8765"))
    serve(host=host, port=port, open_browser=not args.no_browser)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="puzzle-solver",
        description="Intelligent Puzzle Solver Suite (CSP, Informed Search, Logic Inference, DLX & DPLL SAT)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_solve = sub.add_parser("solve", help="Solve a single puzzle instance.")
    p_solve.add_argument("puzzle", choices=["sudoku", "sliding", "nqueens"])
    p_solve.add_argument("--algo", default="csp", help="Algorithm key (e.g. naive, csp, ac3, logic_csp, dlx, sat, bfs, ids, greedy, astar_manhattan, astar_linear, min_conflicts)")
    p_solve.add_argument("--input", default="", help="Sudoku 81-char string, comma-separated 8-puzzle state, or integer N for N-Queens.")
    p_solve.add_argument("--timeout", type=float, default=5.0, help="Timeout in seconds.")
    p_solve.set_defaults(func=_cmd_solve)

    p_hint = sub.add_parser("hint", help="Get an explainable logical hint for a Sudoku board.")
    p_hint.add_argument("--input", default="", help="81-character Sudoku string.")
    p_hint.add_argument("--level", type=int, choices=[1, 2, 3], default=3, help="Hint verbosity level (1=focus, 2=rule, 3=value+proof).")
    p_hint.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_hint.set_defaults(func=_cmd_hint)

    p_gen = sub.add_parser("generate", help="Generate a Sudoku puzzle with a unique solution.")
    p_gen.add_argument("--difficulty", choices=list(DIFFICULTIES), default="medium", help="Target difficulty (default: medium).")
    p_gen.add_argument("--seed", type=int, default=None, help="Random seed for reproducible puzzles.")
    p_gen.add_argument("--json", action="store_true", help="Output structured JSON.")
    p_gen.set_defaults(func=_cmd_generate)

    p_cmp = sub.add_parser("compare", help="Compare every algorithm on a single instance.")
    p_cmp.add_argument("puzzle", choices=["sudoku", "sliding", "nqueens"])
    p_cmp.add_argument("--input", default="", help="Puzzle input string or N.")
    p_cmp.add_argument("--timeout", type=float, default=3.0, help="Per-algorithm timeout in seconds.")
    p_cmp.set_defaults(func=_cmd_compare)

    p_bench = sub.add_parser("benchmark", help="Run full benchmark suite and generate SVG charts.")
    p_bench.add_argument("--timeout", type=float, default=2.0, help="Per-instance timeout in seconds.")
    p_bench.add_argument("--out-dir", default="", help="Output directory (defaults to ./results).")
    p_bench.set_defaults(func=_cmd_benchmark)

    p_serve = sub.add_parser("serve", help="Launch the interactive Puzzle Solver Studio web UI.")
    p_serve.add_argument("--host", default="", help="Bind address (default: 127.0.0.1).")
    p_serve.add_argument("--port", type=int, default=0, help="Port (default: 8765).")
    p_serve.add_argument("--no-browser", action="store_true", help="Do not auto-open the browser.")
    p_serve.set_defaults(func=_cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (PuzzleError, KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
