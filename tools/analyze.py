"""Record and analyze one online test game, turn by turn.

Usage: py -3 tools/analyze.py v3/bot.py --opponent 6951910 --seed 22
Patches a copy of the bot so it logs the raw input (G/S lines on stderr), plays one
test game, checks it with the local referee, and prints per turn: both players' moves,
planets owned, and units / attrition losses per side.
"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from online import CHALLENGE, call
from referee import NOBODY, new_game, parse_action, play_turn, scores
from replay_check import build_adj, decode, parse_log

DUMP_GRAPH = '    log("G", planet_count, " ".join(f"{a}-{b}" for a in range(planet_count) for b in adj[a] if a < b))\n'
DUMP_STATE = '    print("S " + ";".join(",".join(map(str, c)) for c in zip(*cols)), file=sys.stderr, flush=True)\n'


def patch(code: str) -> str:
    """Inject G/S logging into a bot that has read_graph() and read_turn() functions."""
    code = code.replace("    return planet_count, adj\n", DUMP_GRAPH + "    return planet_count, adj\n", 1)
    marker = "def read_turn(planet_count):\n"
    head, tail = code.split(marker, 1)
    wrapped = ("def read_turn(planet_count):\n    cols = _read_turn_raw(planet_count)\n"
               + DUMP_STATE + "    return cols\n\n\ndef _read_turn_raw(planet_count):\n")
    return head + wrapped + tail


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("bot")
    ap.add_argument("--opponent", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    args = ap.parse_args()
    code = patch(Path(args.bot).read_text(encoding="utf-8"))
    res = call("POST", f"/challenges/{CHALLENGE}/test-games?wait=30", {
        "language": "Python3", "code": code, "opponents": [args.opponent],
        "game_options": f"seed={args.seed}"})
    while res.get("status") not in ("done", "failed"):
        res = call("GET", f"/test-games/{res['test_game_id']}?wait=30&format=json")
    text = res.get("log", "")
    Path(tempfile.gettempdir(), "cg_last_game.log").write_text(text, encoding="utf-8")
    graph, states, acts = parse_log(text)
    adj = build_adj(graph)
    first = decode(states[0])
    st = new_game(adj, (next(p for p, c in enumerate(first) if c[0]),
                        next(p for p, c in enumerate(first) if c[2])))
    print(f"planets {len(adj)}  edges {sum(map(len, adj)) // 2}")
    for t in range(min(len(acts[0]), len(acts[1]))):
        a = [parse_action(acts[pl][t], len(adj)) for pl in (0, 1)]
        before = [sum(st.units[pl]) for pl in (0, 1)]
        play_turn(st, a)
        s = scores(st)
        units = [sum(st.units[pl]) for pl in (0, 1)]
        # units lost to attrition (spread gains/costs included): before + 5 placed - after
        lost = [before[pl] + 5 - units[pl] for pl in (0, 1)]
        neutral = sum(o == NOBODY for o in st.owner)
        print(f"t{t + 1:2d} me {sorted(a[0][0])} sp={a[0][1]} | opp {sorted(a[1][0])} sp={a[1][1]}"
              f" | planets {s[0]}-{s[1]} neutral {neutral} | units {units[0]}-{units[1]}"
              f" lost {lost[0]}-{lost[1]}")


if __name__ == "__main__":
    main()
