"""Lightweight stdlib HTTP server powering the Puzzle Solver Studio frontend."""

from __future__ import annotations

import json
import mimetypes
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ..benchmarks import load_datasets
from ..models import PuzzleError
from ..nqueens import SOLVERS as NQUEENS_SOLVERS
from ..sliding import SOLVERS as SLIDING_SOLVERS, is_solvable
from ..sudoku import (
    SOLVERS as SUDOKU_SOLVERS,
    explain_next_hint,
    generate_sudoku,
    parse_grid,
)
from ..sudoku.board import compute_candidates, find_conflicts

STATIC_DIR = Path(__file__).resolve().parent / "static"
ROOT_DIR = Path(__file__).resolve().parents[3]
RESULTS_FILE = ROOT_DIR / "results" / "benchmark_results.json"


def _dispatch_api(method: str, path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    try:
        if method == "GET" and path == "/api/health":
            return HTTPStatus.OK, {"status": "ok"}

        if method == "GET" and path == "/api/presets":
            return HTTPStatus.OK, load_datasets()

        if method == "GET" and path == "/api/benchmarks":
            if RESULTS_FILE.exists():
                return HTTPStatus.OK, json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
            return HTTPStatus.OK, {"records": [], "summaries": {}, "missing": True}

        if method == "POST" and path == "/api/sudoku/solve":
            grid = parse_grid(body["grid"])
            algo = body.get("algo", "ac3")
            if algo not in SUDOKU_SOLVERS:
                return HTTPStatus.BAD_REQUEST, {"error": f"Unknown Sudoku algorithm '{algo}'."}
            timeout_s = float(body.get("timeout_s", 4.0))
            record_steps = bool(body.get("record_steps", False))
            fn = SUDOKU_SOLVERS[algo]
            if algo in ("naive", "csp", "ac3", "logic_csp"):
                res = fn(grid, timeout_s=timeout_s, record_steps=record_steps)
            else:
                res = fn(grid, timeout_s=timeout_s)
            return HTTPStatus.OK, res.to_dict()

        if method == "POST" and path == "/api/sudoku/compare":
            grid = parse_grid(body["grid"])
            timeout_s = float(body.get("timeout_s", 3.0))
            results = []
            for key, fn in SUDOKU_SOLVERS.items():
                res = fn(grid, timeout_s=timeout_s)
                item = res.to_dict()
                item["algo_key"] = key
                results.append(item)
            return HTTPStatus.OK, {"results": results}

        if method == "POST" and path == "/api/sudoku/hint":
            grid = parse_grid(body["grid"])
            level = int(body.get("level", 3))
            hint = explain_next_hint(grid, max_level=max(1, min(3, level)))
            if hint is None:
                return HTTPStatus.OK, {"hint": None, "message": "Board is complete or unsolvable."}
            return HTTPStatus.OK, {"hint": hint.to_dict()}

        if method == "POST" and path == "/api/sudoku/generate":
            difficulty = str(body.get("difficulty", "medium"))
            raw_seed = body.get("seed")
            seed = int(raw_seed) if raw_seed is not None else None
            result = generate_sudoku(difficulty, seed=seed)
            return HTTPStatus.OK, result

        if method == "POST" and path == "/api/sudoku/validate":
            raw = body["grid"]
            grid = [[int(v) for v in row] for row in raw]
            conflicts = find_conflicts(grid)
            cands = compute_candidates(grid)
            return HTTPStatus.OK, {
                "valid": len(conflicts) == 0,
                "conflicts": conflicts,
                "empty_candidates": [
                    {"row": r, "col": c} for (r, c), ds in cands.items() if not ds
                ],
            }

        if method == "POST" and path == "/api/sliding/solve":
            state = tuple(int(x) for x in body["state"])
            goal = tuple(int(x) for x in body.get("goal", [1, 2, 3, 4, 5, 6, 7, 8, 0]))
            algo = body.get("algo", "astar_linear")
            if algo not in SLIDING_SOLVERS:
                return HTTPStatus.BAD_REQUEST, {"error": f"Unknown sliding algorithm '{algo}'."}
            timeout_s = float(body.get("timeout_s", 4.0))
            res = SLIDING_SOLVERS[algo](state, goal, timeout_s=timeout_s)
            out = res.to_dict()
            out["solvable"] = is_solvable(state, goal)
            return HTTPStatus.OK, out

        if method == "POST" and path == "/api/sliding/compare":
            state = tuple(int(x) for x in body["state"])
            goal = tuple(int(x) for x in body.get("goal", [1, 2, 3, 4, 5, 6, 7, 8, 0]))
            timeout_s = float(body.get("timeout_s", 3.0))
            solvable = is_solvable(state, goal)
            results = []
            for key, fn in SLIDING_SOLVERS.items():
                res = fn(state, goal, timeout_s=timeout_s)
                item = res.to_dict()
                item["algo_key"] = key
                results.append(item)
            return HTTPStatus.OK, {"solvable": solvable, "results": results}

        if method == "POST" and path == "/api/nqueens/solve":
            n = int(body.get("n", 8))
            if not (1 <= n <= 40):
                return HTTPStatus.BAD_REQUEST, {"error": "N must be between 1 and 40 for interactive UI."}
            algo = body.get("algo", "csp")
            if algo not in NQUEENS_SOLVERS:
                return HTTPStatus.BAD_REQUEST, {"error": f"Unknown N-Queens algorithm '{algo}'."}
            timeout_s = float(body.get("timeout_s", 4.0))
            res = NQUEENS_SOLVERS[algo](n, timeout_s=timeout_s)
            return HTTPStatus.OK, res.to_dict()

        if method == "POST" and path == "/api/nqueens/compare":
            n = int(body.get("n", 8))
            if not (1 <= n <= 30):
                return HTTPStatus.BAD_REQUEST, {"error": "N must be between 1 and 30 for comparison."}
            timeout_s = float(body.get("timeout_s", 3.0))
            results = []
            for key, fn in NQUEENS_SOLVERS.items():
                res = fn(n, timeout_s=timeout_s)
                item = res.to_dict()
                item["algo_key"] = key
                results.append(item)
            return HTTPStatus.OK, {"n": n, "results": results}

        return HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {method} {path}"}
    except (PuzzleError, KeyError, ValueError) as exc:
        return HTTPStatus.BAD_REQUEST, {"error": str(exc)}
    except Exception as exc:
        return HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Internal error: {exc}"}


class PuzzleRequestHandler(BaseHTTPRequestHandler):
    """Serves static frontend assets and handles JSON API calls."""

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep terminal output crisp

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _serve_static(self, rel_path: str) -> None:
        if rel_path in ("", "/"):
            rel_path = "index.html"
        target = (STATIC_DIR / rel_path.lstrip("/")).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        ctype, _ = mimetypes.guess_type(target.name)
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            status, payload = _dispatch_api("GET", parsed.path, {})
            self._send_json(status, payload)
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON payload."})
            return
        status, payload = _dispatch_api("POST", parsed.path, body)
        self._send_json(status, payload)


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), PuzzleRequestHandler)


def serve(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    server = create_server(host, port)
    url = f"http://{host}:{server.server_address[1]}/"
    print(f"Puzzle Solver Studio running at {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Puzzle Solver Studio.")
    finally:
        server.server_close()
