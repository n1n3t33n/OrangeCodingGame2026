"""Download and summarise the arena battles of our submissions.

Usage: py -3 tools/battles.py 41894914 41895282 ...   (submission ids; default: the current one)
Battle logs are cached in tools/.cache/ (JSON). A log holds both players' outputs per turn,
the seed (game_options) and the final scores; the map size equals the number of turns.
Prints, per submission: results by opponent rank and map size, and both sides' play style
(spreads, distinct targets per turn, all-5-on-one-planet turns).
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from online import CHALLENGE, call

CACHE = Path(__file__).resolve().parent / ".cache"
TEAM = "Vanguard"


def battle_ids(submission: int) -> list[int]:
    ids, before = [], None
    while True:
        query = f"/challenges/{CHALLENGE}/battles?submission={submission}&limit=100"
        page = call("GET", query + (f"&before={before}" if before else ""))
        ids += [b["game_id"] for b in page.get("battles", []) if b["done"]]
        before = page.get("next_before")
        if not before:
            return ids


def game_log(game_id: int) -> dict:
    path = CACHE / f"{game_id}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    CACHE.mkdir(exist_ok=True)
    log = call("GET", f"/games/{game_id}?format=json")
    path.write_text(json.dumps(log), encoding="utf-8")
    return log


def actions(log: dict, index: int) -> list[tuple[list[str], str]]:
    """Per turn: (assigned planet ids, spread id or NONE) of one agent."""
    out = []
    for frame in log["frames"]:
        if frame.get("agent") == index and "stdout" in frame:
            parts = frame["stdout"].split()
            out.append((parts[:5], parts[5] if len(parts) > 5 else "NONE"))
    return out


def style(acts: list[tuple[list[str], str]]) -> dict:
    turns = max(1, len(acts))
    return {
        "spreads": sum(sp != "NONE" for _, sp in acts) / turns,
        "distinct": sum(len(set(ids)) for ids, _ in acts) / turns,
        "stack5": sum(len(set(ids)) == 1 for ids, _ in acts) / turns,
    }


def summarise(game_id: int) -> dict | None:
    log = game_log(game_id)
    agents = log.get("agents") or []
    if len(agents) != 2 or not log.get("scores"):
        return None
    me = next((a["index"] for a in agents if a["name"] == TEAM), None)
    if me is None:
        return None
    them = 1 - me
    mine, theirs = actions(log, me), actions(log, them)
    return {
        "game": game_id, "seed": log.get("game_options", ""), "seat": me,
        "planets": max(len(mine), len(theirs)),
        "opponent": agents[them]["name"], "opp_rank": agents[them].get("rank", 999),
        "us": log["scores"][me], "them": log["scores"][them],
        "style_us": style(mine), "style_them": style(theirs),
    }


def bucket(value: int, edges: list[int]) -> str:
    for low, high in zip(edges, edges[1:]):
        if low <= value < high:
            return f"{low}-{high - 1}"
    return f"{edges[-1]}+"


def report(submission: int) -> list[dict]:
    games = [g for g in (summarise(i) for i in battle_ids(submission)) if g]
    print(f"\n=== submission {submission}: {len(games)} battles")
    for title, key in (("opponent rank", lambda g: bucket(g["opp_rank"], [1, 51, 101, 201, 401])),
                       ("map size", lambda g: bucket(g["planets"], [16, 30, 50, 70, 91])),
                       ("seat", lambda g: str(g["seat"]))):
        groups = defaultdict(list)
        for g in games:
            groups[key(g)].append(g)
        print(f"  by {title}:")
        for name in sorted(groups, key=lambda k: int(k.split("-")[0].rstrip("+"))):
            gs = groups[name]
            wins = sum(g["us"] > g["them"] for g in gs)
            diff = sum(g["us"] - g["them"] for g in gs) / len(gs)
            print(f"    {name:>8}: {len(gs):3d} games, {wins:3d} wins ({wins / len(gs):4.0%}), avg diff {diff:+5.1f}")
    for side in ("us", "them"):
        for outcome, sel in (("won", lambda g: g["us"] > g["them"]), ("lost", lambda g: g["us"] < g["them"])):
            gs = [g for g in games if sel(g)]
            if gs:
                avg = {k: sum(g[f"style_{side}"][k] for g in gs) / len(gs) for k in gs[0]["style_us"]}
                print(f"  style {side:>4} in games we {outcome:>4}: " + ", ".join(f"{k} {v:.2f}/turn" for k, v in avg.items()))
    return games


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("submissions", nargs="*", type=int)
    args = ap.parse_args()
    subs = args.submissions or [call("GET", f"/challenges/{CHALLENGE}/progress")["submission_id"]]
    for s in subs:
        report(s)


if __name__ == "__main__":
    main()
