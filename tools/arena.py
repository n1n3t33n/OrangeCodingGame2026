"""Play two bot files against each other locally with the verified referee.

Usage: py -3 tools/arena.py v2/bot.py v1/bot.py --games 40 --jobs 6
Bots can be .py files (run with this Python) or .cpp files (compiled once with g++ -O2,
like CodinGame does; set the GXX environment variable if g++ is not on PATH).
Each map is played twice with swapped seats. Prints wins/draws/losses of bot A.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from referee import new_game, parse_action, play_turn, scores, turn_input

TURN_TIMEOUT = 1.0     # generous locally: the judge enforces 50 ms, we only report slow turns
SLOW_TURN = 0.045


def make_map(rng: random.Random) -> tuple[list[list[int]], tuple[int, int]]:
    """Point-symmetric random graph: planet p mirrors planet n-1-p."""
    half = rng.randint(8, 40)
    n = 2 * half
    pts = [(rng.random(), rng.random()) for _ in range(half)]
    pts += [(1 - x, 1 - y) for x, y in reversed(pts)]
    edges = set()

    def add(a: int, b: int) -> None:
        if a != b:
            edges.add((min(a, b), max(a, b)))
            ma, mb = n - 1 - a, n - 1 - b
            edges.add((min(ma, mb), max(ma, mb)))

    for p in range(n):
        dists = sorted(range(n), key=lambda q: (pts[p][0] - pts[q][0]) ** 2 + (pts[p][1] - pts[q][1]) ** 2)
        for q in dists[1:1 + rng.randint(2, 3)]:
            add(p, q)
    # Connectivity: link components to their nearest neighbour component.
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        parent[find(a)] = find(b)
    for p in range(n):
        if find(p) != find(0):
            add(p, 0 if p < half else n - 1)
            parent[find(p)] = find(0)
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    start = min(range(half), key=lambda p: pts[p][0] + pts[p][1])
    return adj, (start, n - 1 - start)


BUILD_DIR = Path(__file__).resolve().parent / ".build"


def command_for(path: str) -> list[str]:
    """Command line that runs a bot; compiles .cpp files once (cached by content hash)."""
    if not path.endswith(".cpp"):
        return [sys.executable, path]
    source = Path(path).read_bytes()
    exe = BUILD_DIR / f"{Path(path).stem}_{hashlib.sha1(source).hexdigest()[:10]}.exe"
    if not exe.exists():
        BUILD_DIR.mkdir(exist_ok=True)
        gxx = os.environ.get("GXX", "g++")
        subprocess.run([gxx, "-std=c++17", "-O2", "-o", str(exe), path], check=True)
    return [str(exe)]


class Bot:
    def __init__(self, path: str):
        self.proc = subprocess.Popen(
            command_for(path), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.slow = 0
        self.max_time = 0.0

    def send(self, lines: list[str]) -> None:
        self.proc.stdin.write("\n".join(lines) + "\n")
        self.proc.stdin.flush()

    def read(self, count: int) -> list[str]:
        start = time.perf_counter()
        out = [self.proc.stdout.readline().strip() for _ in range(count)]
        elapsed = time.perf_counter() - start
        self.max_time = max(self.max_time, elapsed)
        if elapsed > SLOW_TURN:
            self.slow += 1
        if elapsed > TURN_TIMEOUT or "" in out:
            raise TimeoutError("no answer")
        return out

    def close(self) -> None:
        self.proc.kill()


def play_game(paths: tuple[str, str], seed: int) -> tuple[int, int, list[Bot]]:
    rng = random.Random(seed)
    adj, starts = make_map(rng)
    state = new_game(adj, starts)
    edge_lines = [f"{a} {b}" for a in range(len(adj)) for b in adj[a] if a < b]
    bots = [Bot(p) for p in paths]
    try:
        for b in bots:
            b.send([f"{len(adj)} {len(edge_lines)}", *edge_lines])
        for _ in range(len(adj)):
            actions = []
            for pl, b in enumerate(bots):
                b.send(turn_input(state, pl))
            for pl, b in enumerate(bots):
                try:
                    actions.append(parse_action(b.read(6), len(adj)))
                except (ValueError, TimeoutError):
                    return (-1, 1, bots) if pl == 0 else (1, -1, bots)
            play_turn(state, actions)
            s0, s1 = scores(state)
            alive = [sum(state.units[pl]) > 0 for pl in (0, 1)]
            if not all(alive):
                return (int(alive[0]), int(alive[1]), bots)
            if s0 == len(adj) or s1 == len(adj):
                break
        s0, s1 = scores(state)
        return s0, s1, bots
    finally:
        for b in bots:
            b.close()


def run_pair(a: str, b: str, seed: int) -> list[int]:
    """Returns results for bot A over both seats: +1 win, 0 draw, -1 loss."""
    res = []
    s0, s1, _ = play_game((a, b), seed)
    res.append((s0 > s1) - (s0 < s1))
    s0, s1, _ = play_game((b, a), seed)
    res.append((s1 > s0) - (s1 < s0))
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("bot_a")
    ap.add_argument("bot_b")
    ap.add_argument("--games", type=int, default=20, help="number of maps (2 games each)")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    for bot in (args.bot_a, args.bot_b):
        command_for(bot)            # compile up front, not inside the worker threads
    with ThreadPoolExecutor(args.jobs) as pool:
        results = [r for pair in pool.map(lambda s: run_pair(args.bot_a, args.bot_b, s),
                                          range(args.seed, args.seed + args.games)) for r in pair]
    w, d, l = results.count(1), results.count(0), results.count(-1)
    print(f"{args.bot_a} vs {args.bot_b}: {w}W {d}D {l}L  winrate {(w + d / 2) / len(results):.0%}")


if __name__ == "__main__":
    main()
