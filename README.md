# Intelligent Puzzle Solver Suite (UMT CCP — C02)

> **University of Management and Technology (UMT) — School of Artificial Intelligence**  
> **Course:** Introduction to Artificial Intelligence (5th Semester)  
> **Project:** Tier C — **C02 | Intelligent Puzzle Solver Suite**  
> **Engine:** Pure Python 3.10+ standard library core with zero platform-specific build dependencies, `pytest` test suite, reproducible benchmarks, SVG charts, CLI, and an interactive local web studio.

---

## 1. Problem Statement & Scope

General puzzle solving is a foundational testbed for automated reasoning because problem instances span **constraint satisfaction**, **state-space search**, and **deductive logic**, where naive methods suffer exponential blow-up on hard instances.

This repository implements an end-to-end **Intelligent Puzzle Solver Suite** covering three complementary puzzle domains:

1. **9×9 Sudoku** — constraint satisfaction, deductive rule-based hints with human-readable proofs, exact cover (Dancing Links), and propositional SAT solving (CNF + DPLL).
2. **8-Puzzle (Sliding Tile)** — uninformed vs. informed state-space search comparing optimality, node expansions, and heuristic dominance (Misplaced Tiles ≤ Manhattan ≤ Linear Conflict).
3. **N-Queens** — scalability comparison between chronological backtracking, CSP (MRV + Forward Checking), and iterative local search (Min-Conflicts) up to N = 20+.

---

## 2. Course Concept Mapping (≥ 3 Distinct Topics)

| Course Topic | Implemented Role | Source Module | Evidence of Correct Behavior |
|---|---|---|---|
| **Constraint Satisfaction (CSP)** | Formal variables/domains/constraints; Naive Backtracking baseline; MRV + Degree tie-breaking + LCV + Forward Checking; **AC-3 Arc Consistency (MAC)** | `src/puzzle_solver/sudoku/csp_solver.py`, `src/puzzle_solver/nqueens/solver.py` | Solves 8/8 Sudoku (AC-3) and 5/5 N-Queens (N=4..20), cutting Sudoku nodes from 278,603 to 1,394 avg |
| **Uninformed & Informed Search** | **BFS**, **IDS**, **Greedy Best-First**, and **A\*** with 3 admissible heuristics (Misplaced Tiles, Manhattan Distance, Linear Conflict) | `src/puzzle_solver/sliding/search.py`, `src/puzzle_solver/sliding/puzzle.py` | Exact optimal path verified against BFS; Linear Conflict expands 460× fewer nodes than BFS |
| **Logic & Knowledge Representation** | Forward-chaining deductive inference engine (Naked/Hidden Singles, Naked/Hidden Pairs, Pointing Candidates, Box-Line Reduction) + consistency checks + progressive **Hint Engine** | `src/puzzle_solver/sudoku/logic_engine.py`, `src/puzzle_solver/sudoku/board.py` | Solves easy Sudoku purely logically with step-by-step proof strings; powers Level 1–3 interactive hints |
| **Independent Exploration #1** | **Knuth's Algorithm X with Dancing Links (DLX)** modeling Sudoku as a 324-column Exact Cover binary matrix with O(1) cover/uncover | `src/puzzle_solver/sudoku/dlx_solver.py` | Solves 8/8 Sudoku including *AI Escargot* & *Inkala 2012* in **13.8 ms average** (72× faster than baseline) |
| **Independent Exploration #2** | **Propositional CNF Encoding + DPLL SAT Solver** (729 Boolean variables, unit propagation, shortest-clause branching) | `src/puzzle_solver/sudoku/sat_solver.py` | Solves 6/8 Sudoku cleanly; demonstrates real trade-off between general-purpose CNF solvers and specialized exact-cover structures |

---

## 3. Repository Structure

```text
.
├── src/puzzle_solver/
│   ├── models.py               # Shared SolverResult, Hint, SearchStep, PuzzleError
│   ├── cli.py                  # CLI: solve, hint, compare, benchmark, serve
│   ├── sudoku/                 # Board, LogicEngine, CSP/AC-3, DLX, DPLL SAT, Generator
│   ├── sliding/                # 8-Puzzle state space, parity check, BFS/IDS/Greedy/A*
│   ├── nqueens/                # Naive, CSP (MRV+FC), Min-Conflicts
│   ├── benchmarks/             # Runner + zero-dependency SVG chart generator
│   └── web/                    # Stdlib HTTP JSON API + interactive Puzzle Solver Studio UI
├── data/puzzles/               # Curated Easy, Medium, Hard, Evil & edge-case datasets
├── results/                    # Generated benchmark JSON, CSV, report & SVG charts
├── tests/                      # 53 pytest unit & integration tests
├── scripts/run_benchmarks.py   # Reproducible benchmark entry point
└── README.md, AGENTS.md, DECISIONS.md, FLOW.md, AI_USAGE.md, CONTRIBUTING.md, REFLECTION.md
```

---

## 4. Quick Start

### Prerequisites
- Python **3.10+** (verified on Python 3.13.1)
- `pytest>=8.0` (only external dependency for running the test suite)

### Install / Setup
```bash
pip install -r requirements.txt
# Editable install (optional)
pip install -e .
```
*(Alternatively, run directly with `PYTHONPATH=src`.)*

### Run the Interactive Web Studio (Recommended for Demo)
```bash
python -m puzzle_solver serve
```
Opens `http://127.0.0.1:8765/` with interactive **Sudoku** (hints + trace animation + compare all), **8-Puzzle** (manual play + path playback + heuristic comparison), **N-Queens**, and **Benchmark Lab** tabs.

### CLI Examples
```bash
# Solve a Sudoku puzzle with AC-3, DLX, or Hybrid Logic+CSP
python -m puzzle_solver solve sudoku --algo dlx

# Request a Level-3 explainable logical hint
python -m puzzle_solver hint --level 3

# Generate a fresh Sudoku with a unique solution (seeded, reproducible)
python -m puzzle_solver generate --difficulty medium --seed 42

# Compare all algorithms on a single instance
python -m puzzle_solver compare sudoku
python -m puzzle_solver compare sliding
python -m puzzle_solver compare nqueens --input 14

# Run full benchmark suite & regenerate reports + SVG charts
python scripts/run_benchmarks.py
```

### Puzzle Generator & Solution Counters
- `generate_sudoku(difficulty, seed)` builds a complete grid, removes clues while keeping the solution unique (checked with the DLX `count_solutions` helper), and grades the result as `easy`, `medium`, or `hard`.
- `count_nqueens_solutions(n, limit)` counts N-Queens solutions with bitmask backtracking (for example, 92 for N = 8).
- Web API: `POST /api/sudoku/generate` with `{"difficulty": "medium", "seed": 42}`.

### Run Automated Tests
```bash
pytest -v
```

---

## 5. Evaluation Results Summary

Measured via `python scripts/run_benchmarks.py` with a `2.0s` per-instance timeout (full per-instance table in [`results/BENCHMARK_REPORT.md`](results/BENCHMARK_REPORT.md)).

### Sudoku (Baseline: Naive Backtracking)
| Algorithm | Solved | Avg Runtime (ms) | Avg Nodes |
|---|---:|---:|---:|
| **Algorithm X (DLX)** | 8/8 (100.0%) | 13.797 | 360.6 |
| **Hybrid (Logic + AC-3 CSP)** | 8/8 (100.0%) | 105.613 | 278.8 |
| **CSP (AC-3 + MRV + LCV)** | 8/8 (100.0%) | 528.509 | 1,394.6 |
| **CSP (MRV + Degree + LCV + FC)** | 6/8 (75.0%) | 720.349 | 2,141.5 |
| **DPLL SAT (CNF)** | 6/8 (75.0%) | 1,605.973 | 7.5 |
| *Naive Backtracking (Baseline)* | *5/8 (62.5%)* | *994.546* | *278,603.2* |

### 8-Puzzle / Sliding Tile (Baseline: BFS)
| Algorithm | Solved | Avg Runtime (ms) | Avg Nodes |
|---|---:|---:|---:|
| **A\* (Manhattan)** | 5/5 (100.0%) | 1.866 | 38.6 |
| **A\* (Linear Conflict)** | 5/5 (100.0%) | 2.227 | 28.2 |
| **Greedy Best-First (Manhattan)** | 5/5 (100.0%) | 9.572 | 202.6 |
| **A\* (Misplaced Tiles)** | 5/5 (100.0%) | 11.550 | 591.2 |
| *BFS (Baseline)* | *5/5 (100.0%)* | *156.181* | *12,990.0* |
| *IDS (Iterative Deepening)* | *4/5 (80.0%)* | *476.271* | *66,917.6* |

### N-Queens (Baseline: Naive Backtracking)
| Algorithm | Solved | Avg Runtime (ms) | Avg Nodes |
|---|---:|---:|---:|
| **CSP (MRV + FC)** | 5/5 (100.0%) | 1.347 | 85.0 |
| **Min-Conflicts** | 5/5 (100.0%) | 3.105 | 64.4 |
| *Naive Backtracking (Baseline)* | *4/5 (80.0%)* | *494.310* | *170,356.8* |

Generated SVG charts:
- `results/charts/sudoku_runtime_ms.svg`
- `results/charts/sudoku_nodes.svg`
- `results/charts/sliding_nodes.svg`
- `results/charts/nqueens_runtime_ms.svg`

---

## 6. Architecture Overview

```mermaid
flowchart LR
    U[User / Evaluator] --> CLI[CLI: cli.py]
    U --> WEB[Web Studio: index.html / app.js]
    WEB --> API[Stdlib HTTP API: server.py]
    CLI --> CORE[Puzzle Solver Core]
    API --> CORE
    CORE --> S1[Sudoku: LogicEngine / CSP+AC-3 / DLX / DPLL SAT]
    CORE --> S2[8-Puzzle: BFS / IDS / Greedy / A*]
    CORE --> S3[N-Queens: Naive / CSP+FC / Min-Conflicts]
    CORE --> RES[Standardized SolverResult & Hint]
    BENCH[scripts/run_benchmarks.py] --> CORE
    BENCH --> OUT[results/*.json, *.csv, *.md, charts/*.svg]
```

See [`FLOW.md`](FLOW.md) and [`DECISIONS.md`](DECISIONS.md) for detailed design rationale and data flow.

---

## 7. Team & Submission Documentation
- Individual contributions: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Architectural decisions & trade-offs: [`DECISIONS.md`](DECISIONS.md)
- End-to-end data flow: [`FLOW.md`](FLOW.md)
- AI-assisted development log: [`AI_USAGE.md`](AI_USAGE.md)
- Reflection & limitations: [`REFLECTION.md`](REFLECTION.md)
