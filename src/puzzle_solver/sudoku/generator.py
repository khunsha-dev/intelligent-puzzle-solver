"""Seeded Sudoku puzzle generator with unique solutions and difficulty grading.

Pipeline:
1. Fill an empty 9x9 board with a complete solution using randomized backtracking.
2. Remove clues one at a time in random order, keeping a removal only when the
   DLX solution counter confirms the puzzle still has exactly one solution.
3. Grade the puzzle by clue count (easy >= 36, medium >= 28, hard below 28) and
   report whether pure human-style LogicEngine deduction can solve it.
"""

from __future__ import annotations

import random
from typing import Any

from ..models import PuzzleError
from .board import ALL_CELLS, ALL_DIGITS, Grid, copy_grid, count_givens
from .dlx_solver import count_solutions
from .logic_engine import LogicEngine

DIFFICULTIES: tuple[str, ...] = ("easy", "medium", "hard")
TARGET_CLUES: dict[str, int] = {"easy": 40, "medium": 32, "hard": 28}
EASY_MIN_CLUES = 36
MEDIUM_MIN_CLUES = 28


def _can_place(grid: Grid, r: int, c: int, digit: int) -> bool:
    """Check row, column, and 3x3 box constraints for placing `digit` at (r, c)."""
    for i in range(9):
        if grid[r][i] == digit or grid[i][c] == digit:
            return False
    br, bc = (r // 3) * 3, (c // 3) * 3
    for dr in range(3):
        for dc in range(3):
            if grid[br + dr][bc + dc] == digit:
                return False
    return True


def generate_complete_grid(rng: random.Random) -> Grid:
    """Return a complete, valid 9x9 Sudoku grid built with randomized backtracking."""
    grid: Grid = [[0] * 9 for _ in range(9)]

    def fill(pos: int) -> bool:
        if pos == 81:
            return True
        r, c = divmod(pos, 9)
        digits = list(ALL_DIGITS)
        rng.shuffle(digits)
        for digit in digits:
            if _can_place(grid, r, c, digit):
                grid[r][c] = digit
                if fill(pos + 1):
                    return True
                grid[r][c] = 0
        return False

    if not fill(0):
        raise PuzzleError("Failed to generate a complete Sudoku grid.")
    return grid


def grade_difficulty(grid: Grid) -> str:
    """Grade puzzle difficulty from its clue count."""
    clues = count_givens(grid)
    if clues >= EASY_MIN_CLUES:
        return "easy"
    if clues >= MEDIUM_MIN_CLUES:
        return "medium"
    return "hard"


def generate_sudoku(
    difficulty: str = "medium",
    seed: int | None = None,
    target_clues: int | None = None,
) -> dict[str, Any]:
    """Generate a Sudoku puzzle with a unique solution.

    Args:
        difficulty: One of "easy", "medium", or "hard".
        seed: Optional random seed. A random seed is chosen when omitted and
            returned in the result so the puzzle can be reproduced.
        target_clues: Optional explicit number of clues (10..80). Overrides the
            default target for the chosen difficulty.

    Returns:
        Dictionary with keys: puzzle (9x9 grid, 0 for empty), solution (9x9 grid),
        difficulty, clues, seed, logic_solvable, and target_clues.
    """
    if difficulty not in DIFFICULTIES:
        raise PuzzleError(
            f"Unknown difficulty {difficulty!r}; expected one of {', '.join(DIFFICULTIES)}."
        )
    goal = TARGET_CLUES[difficulty] if target_clues is None else int(target_clues)
    if not (10 <= goal <= 80):
        raise PuzzleError(f"target_clues must be between 10 and 80, got {goal}.")

    used_seed = seed if seed is not None else random.SystemRandom().randrange(2**32)
    rng = random.Random(used_seed)
    solution = generate_complete_grid(rng)

    puzzle = copy_grid(solution)
    cells = list(ALL_CELLS)
    rng.shuffle(cells)
    clues = 81
    for r, c in cells:
        if clues <= goal:
            break
        saved = puzzle[r][c]
        puzzle[r][c] = 0
        if count_solutions(puzzle, limit=2) == 1:
            clues -= 1
        else:
            puzzle[r][c] = saved

    engine = LogicEngine(puzzle)
    engine.propagate_all()

    return {
        "puzzle": puzzle,
        "solution": solution,
        "difficulty": difficulty,
        "clues": clues,
        "seed": used_seed,
        "logic_solvable": engine.is_solved(),
        "target_clues": goal,
    }
