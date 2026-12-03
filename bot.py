"""ODC Champions 2026 - planet control bot.

Single file because CodinGame accepts one source file.
Sections: constants / input parsing / turn simulation / evaluation / planning / main loop.
"""
import sys
import time

# ---------------------------------------------------------------- constants
UNITS_PER_TURN = 5
SPREAD_COST = 5
TIME_BUDGET = 0.030          # seconds, safety margin under the 50 ms limit
FIRST_TURN_BUDGET = 0.5
CANDIDATE_COUNT = 12         # planets examined by the greedy unit placement
RISK_FACTOR = 0.45           # penalty for an owned planet the opponent can flip
OPPORTUNITY_FACTOR = 0.25    # bonus for an enemy planet we can flip next turn
TOLERANCE_VALUE = 0.04       # value of keeping one point of tolerance
DEGREE_WEIGHT = 0.06
UNIT_VALUE = 0.01            # tie-break: more units is slightly better
ME, OPP, NOBODY = 1, -1, 0


def log(*args):
    print(*args, file=sys.stderr, flush=True)


# ------------------------------------------------------------ input parsing
def read_graph():
    planet_count, edge_count = map(int, input().split())
    adj = [[] for _ in range(planet_count)]
    for _ in range(edge_count):
        a, b = map(int, input().split())
        adj[a].append(b)
        adj[b].append(a)
    return planet_count, adj


def read_turn(planet_count):
    mine, my_tol, opp, opp_tol, can = [], [], [], [], []
    for _ in range(planet_count):
        a, b, c, d, e = map(int, input().split())
        mine.append(a)
        my_tol.append(b)
        opp.append(c)
        opp_tol.append(d)
        can.append(e)
    return mine, my_tol, opp, opp_tol, can


def update_owners(owner, mine, opp):
    """Control persists until someone strictly outnumbers the other."""
    return [ME if m > o else OPP if o > m else owner[p]
            for p, (m, o) in enumerate(zip(mine, opp))]


# ---------------------------------------------------------- turn simulation
def simulate(game, assign, spread):
    """Apply our assignment + spread (opponent passive), then attrition.

    Returns (mine, opp, owner, my_tol) after the turn. Never mutates inputs.
    """
    adj = game["adj"]
    mine = list(game["mine"])
    opp = list(game["opp"])
    owner = list(game["owner"])
    my_tol = list(game["my_tol"])

    for p, k in assign.items():
        mine[p] += k
        my_tol[p] -= 1
        if mine[p] > opp[p]:
            owner[p] = ME

    if spread is not None and mine[spread] >= SPREAD_COST:
        mine[spread] -= SPREAD_COST
        for q in (spread, *adj[spread]):
            if q != spread:
                mine[q] += 1
            owner[q] = ME if mine[q] > opp[q] else OPP if opp[q] > mine[q] else owner[q]

    new_mine, new_opp = list(mine), list(opp)
    for p, nbrs in enumerate(adj):
        mc = oc = 0
        for q in nbrs:
            o = owner[q]
            if o == ME:
                mc += 1
            elif o == OPP:
                oc += 1
        if oc > mc and mine[p] > 0:
            new_mine[p] -= 1
        elif mc > oc and opp[p] > 0:
            new_opp[p] -= 1
    owner = update_owners(owner, new_mine, new_opp)
    return new_mine, new_opp, owner, my_tol


# ---------------------------------------------------------------- evaluation
def evaluate(game, mine, opp, owner, my_tol):
    adj, weight, opp_tol = game["adj"], game["weight"], game["opp_tol"]
    last_turn = game["turns_left"] <= 1
    score = 0.0
    for p, own in enumerate(owner):
        w = weight[p]
        if own == ME:
            score += w
            if not last_turn and opp_tol[p] > 0:
                opp_reach = opp[p] > 0 or any(owner[q] == OPP for q in adj[p])
                if opp_reach and mine[p] - opp[p] <= UNITS_PER_TURN:
                    score -= RISK_FACTOR * w
        elif own == OPP:
            score -= w
            if not last_turn and my_tol[p] > 0:
                my_reach = mine[p] > 0 or any(owner[q] == ME for q in adj[p])
                if my_reach and opp[p] - mine[p] < UNITS_PER_TURN:
                    score += OPPORTUNITY_FACTOR * w
        score += UNIT_VALUE * (mine[p] - opp[p])
        score += TOLERANCE_VALUE * my_tol[p]
    return score


def plan_score(game, assign, spread):
    return evaluate(game, *simulate(game, assign, spread))


# ------------------------------------------------------------------ planning
def quick_priority(game, p):
    """Cheap pre-filter: contested, neutral or enemy planets near us first."""
    mine, opp, owner = game["mine"], game["opp"], game["owner"]
    w = game["weight"][p]
    if owner[p] == ME:
        return w * (2.0 if mine[p] - opp[p] <= UNITS_PER_TURN else 0.2)
    if opp[p] - mine[p] < UNITS_PER_TURN:
        return w * 3.0
    return w * 0.5


def greedy_assign(game, candidates, base, spread, deadline):
    assign = dict(base)
    placed = sum(assign.values())
    while placed < UNITS_PER_TURN and time.perf_counter() < deadline:
        best_p, best_s = None, None
        for p in candidates:
            if best_p is not None and time.perf_counter() > deadline:
                break
            trial = dict(assign)
            trial[p] = trial.get(p, 0) + 1
            s = plan_score(game, trial, spread)
            if best_s is None or s > best_s:
                best_p, best_s = p, s
        if best_p is None:
            break
        assign[best_p] = assign.get(best_p, 0) + 1
        placed += 1
    return assign


def choose_action(game, deadline):
    can = game["can"]
    targets = [p for p, c in enumerate(can) if c]
    if not targets:
        return {}, None
    targets.sort(key=lambda p: quick_priority(game, p), reverse=True)
    candidates = targets[:CANDIDATE_COUNT]

    plans = []
    # Plan A: no spread, greedy placement.
    assign = greedy_assign(game, candidates, {}, None, deadline)
    plans.append((plan_score(game, assign, None), assign, None))

    # Plan B: spread from planets that would reach 5 units, filling them first.
    mine, adj, owner = game["mine"], game["adj"], game["owner"]
    sources = [p for p in range(len(mine))
               if mine[p] + (UNITS_PER_TURN if can[p] else 0) >= SPREAD_COST
               and len(adj[p]) >= 2]
    sources.sort(key=lambda p: sum(owner[q] != ME for q in adj[p]), reverse=True)
    for s in sources[:4]:
        if time.perf_counter() > deadline:
            break
        need = max(0, SPREAD_COST - mine[s])
        base = {s: need} if need else {}
        a = greedy_assign(game, candidates, base, s, deadline)
        plans.append((plan_score(game, a, s), a, s))
        # Also consider spreading after plan A's placement.
        if (mine[s] + assign.get(s, 0) >= SPREAD_COST
                and time.perf_counter() < deadline):
            plans.append((plan_score(game, assign, s), assign, s))

    plans.sort(key=lambda t: t[0], reverse=True)
    return plans[0][1], plans[0][2]


def format_action(assign, spread, fallback):
    ids = [p for p, k in assign.items() for _ in range(k)]
    while len(ids) < UNITS_PER_TURN:
        ids.append(ids[0] if ids else fallback)
    lines = [str(p) for p in ids[:UNITS_PER_TURN]]
    lines.append("NONE" if spread is None else str(spread))
    return "\n".join(lines)


# ----------------------------------------------------------------- main loop
def main():
    planet_count, adj = read_graph()
    weight = [1.0 + DEGREE_WEIGHT * len(n) for n in adj]
    owner = [NOBODY] * planet_count
    turn = 0
    while True:
        mine, my_tol, opp, opp_tol, can = read_turn(planet_count)
        start = time.perf_counter()
        turn += 1
        owner = update_owners(owner, mine, opp)
        game = {
            "adj": adj, "weight": weight, "mine": mine, "my_tol": my_tol,
            "opp": opp, "opp_tol": opp_tol, "can": can, "owner": owner,
            "turns_left": planet_count - turn + 1,
        }
        budget = FIRST_TURN_BUDGET if turn == 1 else TIME_BUDGET
        assign, spread = choose_action(game, start + budget)
        fallback = next((p for p, c in enumerate(can) if c), 0)
        print(format_action(assign, spread, fallback), flush=True)
        log(f"t{turn} assign={assign} spread={spread} "
            f"{(time.perf_counter() - start) * 1000:.1f}ms")
        log("mine:", {p: m for p, m in enumerate(mine) if m})


if __name__ == "__main__":
    try:
        main()
    except EOFError:
        pass
