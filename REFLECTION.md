# REFLECTION.md — Challenges, Limitations, Lessons Learned & Future Work

## 1. Key Challenges Faced
1. **Balancing Speed vs. Explainability in Sudoku:**
   - Algorithm X (DLX) solved *AI Escargot* and *Inkala 2012* in milliseconds, but its exact-cover matrix operations offer no human-friendly explanation. Conversely, our `LogicEngine` produces clear step-by-step proofs but stalls on evil puzzles lacking singles/pairs/locked candidates. Combining them in our **Hybrid (Logic + AC-3 CSP)** pipeline delivered the best of both worlds (8/8 solved, lowest average node count).
2. **Subtle Interaction Between Forward Checking & Variable Selection:**
   - Skipping `len(domain) == 1` cells without tracking an explicit `assigned` set caused Forward Checking to silently miss a double-singleton peer contradiction. Strict post-solve verification (`is_valid_solution`) caught it immediately.
3. **Pure-Python SAT Solver Overhead:**
   - Encoding 9×9 Sudoku into CNF produces 729 variables and ~11,988 clauses. Without two-watched-literal indexing or conflict-driven clause learning (CDCL), linear clause scanning inside unit propagation makes Python DPLL substantially slower than DLX on hard instances.
4. **Even/Odd Parity Subtlety in Sliding Tile Puzzles:**
   - Classic textbook 8-puzzle examples often use a *spiral* goal rather than a *row-major* goal, flipping solvability parity. Implementing a goal-remapped `is_solvable()` check eliminated wasted search on impossible states.

## 2. Current Limitations
- **Logic Engine Rule Ceiling:** Covers Singles, Naked/Hidden Pairs, Pointing Candidates, and Box-Line Reduction. Advanced human rules (Naked Triples, X-Wing, Swordfish, XY-Wing, forcing chains) are not yet implemented, so evil puzzles fall back to AC-3 CSP deduction for hints.
- **DPLL SAT Scalability:** Pure Python DPLL times out (`2.0s`) on the two hardest evil Sudoku instances.
- **15-Puzzle Scalability:** While `validate_state` and `is_solvable` support arbitrary `N×N` boards, plain A\* in Python is tuned for 8-puzzle; 15-puzzle requires IDA\* or pattern databases to solve worst-case depths quickly.
- **Single-Instance Local Server:** The interactive web studio uses Python's `ThreadingHTTPServer` meant for local demos and vivas rather than public multi-tenant deployment.

## 3. Lessons Learned
- **Representation determines performance more than micro-optimization.** Switching from a 9×9 grid scan (Naive) to arc-consistent domains (AC-3) to a 324-column Exact Cover doubly-linked list (DLX) achieved orders-of-magnitude speedups using the *same* Python interpreter.
- **Always validate outputs independently of the solver.** Post-solve verification (`is_valid_solution`, `is_valid_nqueens`, optimal path length check against BFS) caught bugs that unit checks on "easy" instances alone would miss.
- **Structured documentation reduces viva friction.** Keeping `DECISIONS.md` and `FLOW.md` synchronized with actual code makes trade-off explanations effortless.

## 4. Potential Future Improvements
1. **Advanced Sudoku Logic Rules:** Add X-Wing, Swordfish, and Naked/Hidden Triples to explain hard/evil boards without CSP fallback.
2. **CDCL & Two-Watched Literals for SAT:** Upgrade `sat_solver.py` to support watched literals and learned conflict clauses, or add an optional `python-sat` comparison backend.
3. **IDA\* & Pattern Databases for 15-Puzzle:** Enable fast optimal solving on 4×4 sliding puzzles.
4. **Additional CSP Puzzles:** Extend the suite with Kakuro, KenKen, or Graph Coloring using the same generic `SolverResult` & AC-3 framework.
5. **Sudoku Generator with Controlled Difficulty:** Generate unique-solution boards graded by the highest `LogicEngine` rule required to solve them. **Implemented** in `src/puzzle_solver/sudoku/generator.py` (`generate_sudoku`): clues are removed one by one while the DLX `count_solutions` helper confirms a unique solution, and boards are graded by clue count with a `logic_solvable` flag from the `LogicEngine`.
