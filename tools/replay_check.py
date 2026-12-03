"""Check referee.py against a real CodinGame test-game log.

The log must come from a bot that prints to stderr:
  "G <planetCount> a-b a-b ..."  once (the graph)
  "S u,t,ou,ot,c;u,t,ou,ot,c;..." every turn (the raw turn input)
Agent 0 must be that bot. Usage: py -3 tools/replay_check.py game.log
"""
from __future__ import annotations

import re
import sys

from referee import can_assign, new_game, play_turn, parse_action, scores


def parse_log(text: str):
    frames = re.split(r"\nframe ", text)[1:]
    graph, states, actions = None, [], {0: [], 1: []}
    for frame in frames:
        lines = frame.split("\n")
        agent = int(lines[0].split()[-1]) if "agent" in lines[0] else None
        block, out = None, []
        for line in lines[1:]:
            s = line.strip()
            if line.startswith("  stdout:"):
                block = "out"
                out.append(s[len("stdout:"):].strip())
            elif line.startswith("  stderr:"):
                block = "err"
                s = s[len("stderr:"):].strip()
            elif not line.startswith("      "):
                block = None
            elif block == "out":
                out.append(s)
            if block == "err":
                if s.startswith("G "):
                    graph = s
                elif s.startswith("S "):
                    states.append(s[2:])
        if agent is not None and out:
            actions[agent].append(out)
    return graph, states, actions


def build_adj(graph_line: str) -> list[list[int]]:
    parts = graph_line.split()
    n = int(parts[1])
    adj = [[] for _ in range(n)]
    for edge in parts[2:]:
        a, b = map(int, edge.split("-"))
        adj[a].append(b)
        adj[b].append(a)
    return adj


def decode(state_line: str) -> list[tuple[int, ...]]:
    return [tuple(map(int, cell.split(","))) for cell in state_line.split(";")]


def main(path: str) -> int:
    graph, states, actions = parse_log(open(path, encoding="utf-8").read())
    adj = build_adj(graph)
    first = decode(states[0])
    me_start = next(p for p, c in enumerate(first) if c[0] > 0)
    opp_start = next(p for p, c in enumerate(first) if c[2] > 0)
    state = new_game(adj, (me_start, opp_start))
    mismatches = 0
    for turn, line in enumerate(states):
        real = decode(line)
        can = can_assign(state, 0)
        for p, (u, t, ou, ot, c) in enumerate(real):
            pred = (state.units[0][p], state.tol[0][p], state.units[1][p], state.tol[1][p], can[p])
            if pred != (u, t, ou, ot, c):
                mismatches += 1
                if mismatches <= 15:
                    print(f"turn {turn + 1} planet {p}: predicted {pred} real {(u, t, ou, ot, c)}")
        if turn >= min(len(actions[0]), len(actions[1])):
            break
        acts = [parse_action(actions[pl][turn], len(adj)) for pl in (0, 1)]
        play_turn(state, acts)
    print(f"{len(states)} turns checked, {mismatches} mismatching cells, final predicted score {scores(state)}")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
