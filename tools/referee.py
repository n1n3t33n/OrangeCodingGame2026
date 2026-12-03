"""Local re-implementation of the contest referee (rules from the statement,
checked against real game logs with replay_check.py).

Used by arena.py to play bot versions against each other offline.
"""
from __future__ import annotations

from dataclasses import dataclass, field

UNITS_PER_TURN = 5
SPREAD_COST = 5
START_TOLERANCE = 5
NOBODY = -1


@dataclass
class State:
    adj: list[list[int]]
    units: list[list[int]]          # units[player][planet]
    tol: list[list[int]]            # tol[player][planet]
    owner: list[int]                # player index, or NOBODY
    turn: int = 0
    alive: list[bool] = field(default_factory=lambda: [True, True])

    @property
    def planet_count(self) -> int:
        return len(self.adj)


def new_game(adj: list[list[int]], starts: tuple[int, int]) -> State:
    n = len(adj)
    units = [[0] * n, [0] * n]
    tol = [[START_TOLERANCE] * n, [START_TOLERANCE] * n]
    owner = [NOBODY] * n
    for player, planet in enumerate(starts):
        units[player][planet] = UNITS_PER_TURN
        tol[player][planet] -= 1
        owner[planet] = player
    return State(adj=adj, units=units, tol=tol, owner=owner)


def can_assign(state: State, player: int) -> list[int]:
    owned_nbr = [any(state.owner[q] == player for q in nbrs) for nbrs in state.adj]
    return [int(state.tol[player][p] > 0 and (state.units[player][p] > 0 or owned_nbr[p]))
            for p in range(state.planet_count)]


def turn_input(state: State, player: int) -> list[str]:
    other = 1 - player
    can = can_assign(state, player)
    return [f"{state.units[player][p]} {state.tol[player][p]} "
            f"{state.units[other][p]} {state.tol[other][p]} {can[p]}"
            for p in range(state.planet_count)]


def _refresh_owner(state: State, planets) -> None:
    """Strict majority controls; a tie (including 0-0) makes the planet neutral.
    Verified against real logs: 0 mismatching cells over 60 turns."""
    for p in planets:
        a, b = state.units[0][p], state.units[1][p]
        state.owner[p] = 0 if a > b else 1 if b > a else NOBODY


def parse_action(lines: list[str], planet_count: int) -> tuple[list[int], int | None]:
    """Returns (assign ids, spread id or None). Raises ValueError on bad output."""
    if len(lines) < UNITS_PER_TURN + 1:
        raise ValueError(f"expected {UNITS_PER_TURN + 1} lines, got {len(lines)}")
    ids = [int(x) for x in lines[:UNITS_PER_TURN]]
    last = lines[UNITS_PER_TURN].strip()
    spread = None if last == "NONE" else int(last)
    for p in ids + ([spread] if spread is not None else []):
        if not 0 <= p < planet_count:
            raise ValueError(f"planet id out of range: {p}")
    return ids, spread


def play_turn(state: State, actions: list[tuple[list[int], int | None]]) -> None:
    """Mutates state: both assignments, spreads, attrition (in rule order)."""
    n = state.planet_count
    valid = [can_assign(state, pl) for pl in (0, 1)]
    for pl, (ids, _) in enumerate(actions):
        touched = set()
        for p in ids:
            if valid[pl][p]:
                state.units[pl][p] += 1
                touched.add(p)
        for p in touched:
            state.tol[pl][p] -= 1
    _refresh_owner(state, range(n))

    for pl, (_, spread) in enumerate(actions):
        if spread is not None and state.units[pl][spread] >= SPREAD_COST:
            state.units[pl][spread] -= SPREAD_COST
            for q in state.adj[spread]:
                state.units[pl][q] += 1
    _refresh_owner(state, range(n))

    loss = [[0] * n, [0] * n]
    for p, nbrs in enumerate(state.adj):
        c = [0, 0]
        for q in nbrs:
            if state.owner[q] != NOBODY:
                c[state.owner[q]] += 1
        for pl in (0, 1):
            if c[1 - pl] > c[pl] and state.units[pl][p] > 0:
                loss[pl][p] = 1
    for pl in (0, 1):
        for p in range(n):
            state.units[pl][p] -= loss[pl][p]
    _refresh_owner(state, range(n))
    state.turn += 1


def scores(state: State) -> tuple[int, int]:
    return (sum(o == 0 for o in state.owner), sum(o == 1 for o in state.owner))
