"""Self-play tuning of the v4 C++ bot constants (SPSA + successive halving).

The algorithm stays the one of v4/bot.cpp: each parameter vector is rendered by
substituting the `constexpr` constants of v4/bot.cpp, compiled into v6/.tune/, and
played with the verified local referee (tools/referee.py via tools/arena.py).

Usage (from any directory, set GXX if g++ is not on PATH):
  py -3 v6/tune.py speed                          # games per second, max turn time
  py -3 v6/tune.py spsa --iters 200 --maps 8      # SPSA, head-to-head theta+ vs theta-
  py -3 v6/tune.py race a.json b.json ... --maps 32 --rounds 3
  py -3 v6/tune.py vs a.json --maps 100           # params vs v4 (both seats)
  py -3 v6/tune.py emit best.json                 # writes v6/bot.cpp
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = HERE / ".tune"
sys.path.insert(0, str(ROOT / "tools"))

# Two tuning targets, chosen with the TUNE_BASE environment variable (default v5).
# Each: source file, its per-turn budget constant, and the search box
# name: (low, high, is_int), normalised to [0, 1] for SPSA.
EVAL_SPACE = {
    "THREAT_FACTOR": (0.0, 2.0, False),
    "OPPORTUNITY_FACTOR": (0.0, 1.2, False),
    "TOLERANCE_VALUE": (0.0, 0.15, False),
    "DEGREE_WEIGHT": (0.0, 0.3, False),
    "UNIT_VALUE": (0.0, 0.1, False),
    "HORIZON": (0, 10, True),
    "PROJECTION_WEIGHT": (0.0, 2.0, False),
}
PROFILES = {
    "v4": (ROOT / "v4" / "bot.cpp", "TIME_BUDGET", {
        "CANDIDATE_COUNT": (8, 32, True),
        "SPREAD_SOURCES": (2, 12, True),
        "PREDICTION_MIX": (0.0, 1.0, False),
        **EVAL_SPACE,
    }),
    "v5": (HERE / "v5_base.cpp", "TURN_BUDGET", {
        **EVAL_SPACE,
        "CUT_VERTEX_BONUS": (0.0, 0.5, False),
        "NAIVE_MIX": (0.0, 1.0, False),
        "PASSIVE_WEIGHT": (0.0, 1.0, False),
        "PREDICTION_WEIGHT": (0.0, 1.0, False),
        "RESPONSE_WEIGHT": (0.0, 1.0, False),
        "WORST_CASE_WEIGHT": (0.0, 1.0, False),
    }),
}
BASE_SOURCE, BUDGET_NAME, SPACE = PROFILES[os.environ.get("TUNE_BASE", "v5")]
# Reduced per-turn budget (seconds) for tuning builds only; emit keeps the original.
TUNE_BUDGET = os.environ.get("TUNE_BUDGET")


# ------------------------------------------------------------------ params
def base_params() -> dict:
    src = BASE_SOURCE.read_text(encoding="utf-8")
    out = {}
    for name, (_, _, is_int) in SPACE.items():
        m = re.search(rf"constexpr (?:int|double) {name} = ([^;]+);", src)
        out[name] = int(m.group(1)) if is_int else float(m.group(1))
    return out


def clean(params: dict) -> dict:
    """Clip to the box and round integers / floats to a readable precision."""
    out = {}
    for name, (lo, hi, is_int) in SPACE.items():
        v = min(hi, max(lo, params[name]))
        out[name] = int(round(v)) if is_int else round(v, 3)
    return out


def to_unit(params: dict) -> list[float]:
    return [(params[n] - lo) / (hi - lo) for n, (lo, hi, _) in SPACE.items()]


def from_unit(x: list[float]) -> dict:
    return clean({n: lo + min(1.0, max(0.0, xi)) * (hi - lo)
                  for xi, (n, (lo, hi, _)) in zip(x, SPACE.items())})


def render(params: dict, budget: str | None = None) -> str:
    src = BASE_SOURCE.read_text(encoding="utf-8")
    if budget:
        src, count = re.subn(rf"(constexpr double {BUDGET_NAME} = )[^;]+;", rf"\g<1>{budget};", src)
        assert count == 1, BUDGET_NAME
        src = re.sub(r"(constexpr double FIRST_TURN_BUDGET = )[^;]+;", r"\g<1>0.1;", src)
    for name, value in clean(params).items():
        text = str(value) if isinstance(value, int) else repr(float(value))
        src, count = re.subn(rf"(constexpr (?:int|double) {name} = )[^;]+;", rf"\g<1>{text};", src)
        assert count == 1, name
    return src


# ------------------------------------------------------------------ build
def gxx() -> str:
    if os.environ.get("GXX"):
        return os.environ["GXX"]
    home = Path.home() / "AppData/Local/Microsoft/WinGet"
    for pattern in (str(home / "Links/g++.exe"),
                    str(home / "Packages/BrechtSanders.WinLibs*/mingw64/bin/g++.exe")):
        found = glob.glob(pattern)
        if found:
            return found[0]
    return "g++"


def build(params: dict) -> str:
    src = render(params, TUNE_BUDGET)
    key = hashlib.sha1(src.encode()).hexdigest()[:12]
    exe = OUT_DIR / f"bot_{key}.exe"
    if not exe.exists():
        OUT_DIR.mkdir(exist_ok=True)
        cpp = OUT_DIR / f"bot_{key}.cpp"
        cpp.write_text(src, encoding="utf-8")
        subprocess.run([gxx(), "-std=c++17", "-O2", "-o", str(exe), str(cpp)], check=True)
    return str(exe)


# ------------------------------------------------------------------ games
def _worker_init() -> None:
    import arena
    arena.command_for = lambda path: [path]      # run our own executables, compile nothing


def play(exe_a: str, exe_b: str, seed: int, a_first: bool) -> tuple[float, float, float]:
    """One game. Returns (result for A in {-1,0,1}, planet diff / N for A, max turn time A)."""
    import arena
    paths = (exe_a, exe_b) if a_first else (exe_b, exe_a)
    s0, s1, bots = arena.play_game(paths, seed)
    n = len(arena.make_map(random.Random(seed))[0])
    diff = (s0 - s1) if a_first else (s1 - s0)
    bot_a = bots[0] if a_first else bots[1]
    return float((diff > 0) - (diff < 0)), diff / n, bot_a.max_time


class Arena:
    def __init__(self, jobs: int):
        self.pool = ProcessPoolExecutor(jobs, initializer=_worker_init)

    def match(self, exe_a: str, exe_b: str, seeds: list[int]) -> dict:
        """A vs B on every seed, both seats."""
        futs = [self.pool.submit(play, exe_a, exe_b, s, first) for s in seeds for first in (True, False)]
        res = [f.result() for f in futs]
        wins = sum(r[0] > 0 for r in res)
        draws = sum(r[0] == 0 for r in res)
        return {
            "games": len(res),
            "score": sum(r[0] for r in res) / len(res),          # in [-1, 1]
            "winrate": (wins + draws / 2) / len(res),
            "margin": sum(r[1] for r in res) / len(res),
            "max_ms": 1000 * max(r[2] for r in res),
            # per-map score (both seats summed), for consistency checks
            "per_map": [res[2 * i][0] + res[2 * i + 1][0] for i in range(len(seeds))],
        }


def fitness(m: dict) -> float:
    """Win/loss plus the planet margin as a low-variance tie breaker."""
    return m["score"] + 0.5 * m["margin"]


# ------------------------------------------------------------------ commands
def cmd_speed(args) -> None:
    ar = Arena(args.jobs)
    exe = build(base_params())
    t = time.time()
    m = ar.match(exe, exe, list(range(1, args.maps + 1)))
    dt = time.time() - t
    print(f"{m['games']} games in {dt:.1f}s ({m['games'] / dt:.2f}/s), max turn {m['max_ms']:.1f} ms")


def cmd_spsa(args) -> None:
    rng = random.Random(args.seed)
    fixed = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in args.fix.split(",") if kv}
    start = {**base_params(), **(json.loads(Path(args.start).read_text()) if args.start else {}), **fixed}
    x = to_unit(start)
    d = len(x)
    free = [name not in fixed for name in SPACE]
    log = OUT_DIR / f"spsa_{args.seed}.jsonl"
    OUT_DIR.mkdir(exist_ok=True)
    ar = Arena(args.jobs)
    history = []
    seed_base = 100_000 + 10_000 * args.seed
    for k in range(args.iters):
        ak = args.a / (k + 1 + args.A) ** 0.602
        ck = args.c / (k + 1) ** 0.101
        delta = [rng.choice((-1, 1)) if f else 0 for f in free]
        plus = from_unit([xi + ck * di for xi, di in zip(x, delta)])
        minus = from_unit([xi - ck * di for xi, di in zip(x, delta)])
        seeds = [seed_base + k * args.maps + i for i in range(args.maps)]
        if plus == minus:
            continue
        m = ar.match(build(plus), build(minus), seeds)       # head to head, common maps
        diff = fitness(m)                                    # f(plus) - f(minus) estimate
        step = [max(-args.max_step, min(args.max_step, ak * diff / (2 * ck * di))) if di else 0.0
                for di in delta]
        x = [min(1.0, max(0.0, xi + si)) for xi, si in zip(x, step)]
        history.append(x)
        record = {"k": k, "diff": round(diff, 3), "max_ms": round(m["max_ms"], 1),
                  "params": from_unit(x)}
        with log.open("a") as f:
            f.write(json.dumps(record) + "\n")
        print(json.dumps(record), flush=True)
    tail = history[len(history) // 2:]
    avg = [sum(h[i] for h in tail) / len(tail) for i in range(d)]
    out = {"last": from_unit(x), "avg": from_unit(avg)}
    (OUT_DIR / f"spsa_{args.seed}_result.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def load_candidates(paths: list[str]) -> list[tuple[str, dict]]:
    out = []
    for p in paths:
        if p == "v4":
            out.append(("v4", base_params()))
            continue
        name, _, sub = p.partition(":")
        data = json.loads(Path(name).read_text())
        out.append((p, clean({**base_params(), **(data[sub] if sub else data)})))
    return out


def reference(args) -> str:
    return build(load_candidates([args.ref])[0][1])


def cmd_vs(args) -> None:
    ar = Arena(args.jobs)
    ref = reference(args)
    seeds = list(range(args.first_seed, args.first_seed + args.maps))
    for name, params in load_candidates(args.cands):
        m = ar.match(build(params), ref, seeds)
        good = sum(v > 0 for v in m["per_map"])
        bad = sum(v < 0 for v in m["per_map"])
        print(f"{name}: winrate {m['winrate']:.1%} margin {m['margin']:+.3f} "
              f"maps +{good}/-{bad} max {m['max_ms']:.1f} ms  {json.dumps(params)}", flush=True)


def cmd_race(args) -> None:
    """Successive halving vs v4 on fresh maps; scores accumulate across rounds."""
    ar = Arena(args.jobs)
    ref = reference(args)
    alive = load_candidates(args.cands)
    totals = {name: [] for name, _ in alive}
    seed = args.first_seed
    for rnd in range(args.rounds):
        seeds = list(range(seed, seed + args.maps * (2 ** rnd)))
        seed += len(seeds)
        for name, params in alive:
            m = ar.match(build(params), ref, seeds)
            totals[name].append(m)
        def summary(name):
            ms = totals[name]
            g = sum(m["games"] for m in ms)
            return (sum(m["winrate"] * m["games"] for m in ms) / g,
                    sum(m["margin"] * m["games"] for m in ms) / g, g, max(m["max_ms"] for m in ms))
        alive.sort(key=lambda c: summary(c[0])[0] + 0.5 * summary(c[0])[1], reverse=True)
        print(f"--- round {rnd}")
        for name, params in alive:
            wr, mg, g, mx = summary(name)
            print(f"{name}: winrate {wr:.1%} margin {mg:+.3f} games {g} max {mx:.1f} ms", flush=True)
        alive = alive[:max(1, math.ceil(len(alive) / 2))]
    print("best:", alive[0][0], json.dumps(alive[0][1]))


class _BigMapRandom(random.Random):
    """Forces the arena map generator to its 90-planet worst case (half = 45)."""
    def randint(self, a: int, b: int) -> int:
        if (a, b) == (8, 40):
            return 45
        return super().randint(a, b)


def cmd_timing(args) -> None:
    """Per-turn answer times (first turn apart) on 90-planet maps, one game at a time."""
    import arena
    arena.command_for = lambda path: [path]
    times: list[list[float]] = []
    original_read = arena.Bot.read

    def timed_read(self, count):
        t = time.perf_counter()
        out = original_read(self, count)
        times[-1].append(time.perf_counter() - t)
        return out

    arena.Bot.read = timed_read
    arena.random.Random = _BigMapRandom
    ref = build(base_params())
    for name, params in load_candidates(args.cands):
        exe = build(params)
        first, rest = [], []
        for seed in range(args.maps):
            times.append([])
            arena.play_game((exe, ref), 700_000 + seed)
            mine = times[-1][0::2]                    # seat 0 reads first each turn
            first.append(mine[0])
            rest.extend(mine[1:])
        rest.sort()
        print(f"{name}: first turn max {1000 * max(first):.0f} ms, other turns max "
              f"{1000 * rest[-1]:.1f} ms, p99 {1000 * rest[int(0.99 * len(rest))]:.1f} ms, "
              f"mean {1000 * sum(rest) / len(rest):.1f} ms", flush=True)


def cmd_emit(args) -> None:
    name, params = load_candidates([args.cand])[0]
    src = render(params)
    rest = src.split("\n", 1)[1]
    src = ("// ODC Champions 2026 - planet control bot, v6 (v5 search algorithm, "
           "evaluation constants tuned by self-play).\n" + rest)
    (HERE / args.out).write_text(src, encoding="utf-8", newline="\n")
    print(f"wrote v6/{args.out} from", name, json.dumps(params))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=5)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("speed")
    p.add_argument("--maps", type=int, default=10)
    p = sub.add_parser("spsa")
    p.add_argument("--iters", type=int, default=200)
    p.add_argument("--maps", type=int, default=8)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--start")
    p.add_argument("--a", type=float, default=0.25)
    p.add_argument("--A", type=float, default=10)
    p.add_argument("--c", type=float, default=0.12)
    p.add_argument("--max-step", type=float, default=0.05)
    p.add_argument("--fix", default="", help="NAME=value,... kept constant")
    p = sub.add_parser("vs")
    p.add_argument("cands", nargs="+")
    p.add_argument("--maps", type=int, default=50)
    p.add_argument("--first-seed", type=int, default=900_000)
    p.add_argument("--ref", default="v4")
    p = sub.add_parser("race")
    p.add_argument("cands", nargs="+")
    p.add_argument("--maps", type=int, default=24)
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--first-seed", type=int, default=500_000)
    p.add_argument("--ref", default="v4")
    p = sub.add_parser("timing")
    p.add_argument("cands", nargs="+")
    p.add_argument("--maps", type=int, default=4)
    p = sub.add_parser("emit")
    p.add_argument("cand")
    p.add_argument("--out", default="bot.cpp")
    args = ap.parse_args()
    {"speed": cmd_speed, "spsa": cmd_spsa, "vs": cmd_vs, "race": cmd_race, "timing": cmd_timing,
     "emit": cmd_emit}[args.cmd](args)


if __name__ == "__main__":
    main()
