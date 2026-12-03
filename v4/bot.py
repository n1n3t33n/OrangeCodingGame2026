"""ODC Champions 2026 - planet control bot, v4.

Single file because CodinGame accepts one source file.
Changes from v3:
- projected attrition: each planet's margin is projected HORIZON turns ahead with the
  current neighbourhood balance (enemy-surrounded planets bleed 1 unit per turn), so the
  bot prefers compact territory and encircling enemy planets.
Changes from v2 (kept):
- the opponent's move is predicted first (same greedy planner, from its side),
  then our move is chosen against that prediction (both play simultaneously);
- threats and opportunities include spreads (free when the source already has 5 units).
"""
import sys
import time

# ---------------------------------------------------------------- constants
UNITS_PER_TURN = 5
SPREAD_COST = 5
TIME_BUDGET = 0.030          # seconds, safety margin under the 50 ms limit
FIRST_TURN_BUDGET = 0.5
OPP_SHARE = 0.35             # share of the turn budget spent predicting the opponent
CANDIDATE_COUNT = 12
SPREAD_SOURCES = 4
PREDICTION_MIX = 0.6         # weight of "opponent plays the predicted move" vs "passive"
THREAT_FACTOR = 0.8
OPPORTUNITY_FACTOR = 0.35
TOLERANCE_VALUE = 0.03
DEGREE_WEIGHT = 0.05
UNIT_VALUE = 0.02
HORIZON = 5                  # turns of attrition projected in the evaluation
PROJECTION_WEIGHT = 0.7      # weight of projected ownership (current ownership keeps 1.0)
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
    rows = [tuple(map(int, input().split())) for _ in range(planet_count)]
    return [list(col) for col in zip(*rows)]


# ------------------------------------------------------------------- state
def owners(mine, opp):
    """Strict majority controls; a tie makes the planet neutral."""
    return [ME if m > o else OPP if o > m else NOBODY for m, o in zip(mine, opp)]


def reachable(adj, units, tol, owner, side):
    return [tol[p] > 0 and (units[p] > 0 or any(owner[q] == side for q in adj[p]))
            for p in range(len(adj))]


def make_view(adj, weight, mine, my_tol, opp, opp_tol, turns_left):
    """Everything the planner needs, seen from one side (ME = this side)."""
    owner = owners(mine, opp)
    return {
        "adj": adj, "weight": weight, "turns_left": turns_left,
        "mine": mine, "my_tol": my_tol, "opp": opp, "opp_tol": opp_tol, "owner": owner,
        "can": reachable(adj, mine, my_tol, owner, ME),
        "opp_can": reachable(adj, opp, opp_tol, owner, OPP),
    }


def swapped(view):
    return make_view(view["adj"], view["weight"], view["opp"], view["opp_tol"],
                     view["mine"], view["my_tol"], view["turns_left"])


# ---------------------------------------------------------- turn simulation
def simulate(view, my_act, opp_act):
    """Both assignments, both spreads, attrition. Never mutates the view."""
    adj = view["adj"]
    mine, opp = list(view["mine"]), list(view["opp"])
    my_tol, opp_tol = list(view["my_tol"]), view["opp_tol"]

    assign, spread = my_act
    can = view["can"]
    for p, k in assign.items():
        if can[p]:
            mine[p] += k
            my_tol[p] -= 1
    opp_spread = None
    if opp_act is not None:
        opp_assign, opp_spread = opp_act
        opp_tol = list(opp_tol)
        opp_can = view["opp_can"]
        for p, k in opp_assign.items():
            if opp_can[p]:
                opp[p] += k
                opp_tol[p] -= 1
    if spread is not None and mine[spread] >= SPREAD_COST:
        mine[spread] -= SPREAD_COST
        for q in adj[spread]:
            mine[q] += 1
    if opp_spread is not None and opp[opp_spread] >= SPREAD_COST:
        opp[opp_spread] -= SPREAD_COST
        for q in adj[opp_spread]:
            opp[q] += 1
    owner = owners(mine, opp)

    new_mine, new_opp = list(mine), list(opp)
    for p, nbrs in enumerate(adj):
        bal = 0
        for q in nbrs:
            bal += owner[q]
        if bal < 0 and mine[p] > 0:
            new_mine[p] -= 1
        elif bal > 0 and opp[p] > 0:
            new_opp[p] -= 1
    return new_mine, new_opp, owners(new_mine, new_opp), my_tol, opp_tol


# ---------------------------------------------------------------- evaluation
def best_gain(items, spreads, budget=UNITS_PER_TURN):
    """Greedy knapsack over (cost, value) items, plus at most one spread (cost, value)."""
    items.sort(key=lambda it: it[1] / it[0], reverse=True)

    def fill(left):
        total = 0.0
        for cost, value in items:
            if cost <= left:
                left -= cost
                total += value
                if left == 0:
                    break
        return total

    best = fill(budget)
    spreads.sort(key=lambda it: it[1], reverse=True)
    for cost, value in spreads[:2]:
        if value > 0:
            best = max(best, value + fill(budget - cost))
    return best


def side_items(adj, weight, owner, att, att_tol, dfd, side):
    """Captures and spreads `side` (attacker units att) can make next turn."""
    items, spreads = [], []
    for p in range(len(adj)):
        if att_tol[p] <= 0:
            continue
        near = att[p] > 0 or any(owner[q] == side for q in adj[p])
        if not near:
            continue
        diff = dfd[p] - att[p]
        w = weight[p]
        if diff == 0:
            items.append((1, w))
        elif diff > 0:
            items.append((diff + 1, 2 * w))
            items.append((diff, w))
        if att[p] + UNITS_PER_TURN >= SPREAD_COST:
            cost = max(0, SPREAD_COST - att[p])
            value = 0.0
            for q in adj[p]:
                d = dfd[q] - att[q]
                if d == 1 or d == 0:
                    value += weight[q]
            if att[p] + cost - SPREAD_COST <= dfd[p]:
                value -= w
            spreads.append((cost, value))
    return items, spreads


def projected_owner(adj, mine, opp, owner, turns):
    """Owner after `turns` turns of attrition with today's neighbourhood balance."""
    proj = []
    for p, nbrs in enumerate(adj):
        bal = 0
        for q in nbrs:
            bal += owner[q]
        m, o = mine[p], opp[p]
        if bal < 0:
            m = max(0, m - turns)
        elif bal > 0:
            o = max(0, o - turns)
        proj.append(ME if m > o else OPP if o > m else NOBODY)
    return proj


def evaluate(view, mine, opp, owner, my_tol, opp_tol):
    adj, weight = view["adj"], view["weight"]
    horizon = min(HORIZON, view["turns_left"] - 1)
    proj = projected_owner(adj, mine, opp, owner, horizon) if horizon > 0 else owner
    score = 0.0
    for p in range(len(adj)):
        score += ((owner[p] + PROJECTION_WEIGHT * proj[p]) * weight[p]
                  + UNIT_VALUE * (mine[p] - opp[p]) + TOLERANCE_VALUE * my_tol[p])
    if view["turns_left"] > 1:
        neg_owner = [-o for o in owner]
        score -= THREAT_FACTOR * best_gain(*side_items(adj, weight, neg_owner, opp, opp_tol, mine, ME))
        score += OPPORTUNITY_FACTOR * best_gain(*side_items(adj, weight, owner, mine, my_tol, opp, ME))
    return score


def plan_score(view, act, opp_pred):
    passive = evaluate(view, *simulate(view, act, None))
    if opp_pred is None:
        return passive
    vs_pred = evaluate(view, *simulate(view, act, opp_pred))
    return PREDICTION_MIX * vs_pred + (1 - PREDICTION_MIX) * passive


# ------------------------------------------------------------------ planning
def quick_priority(view, p):
    """Cheap pre-filter: contested, neutral or weak enemy planets first."""
    w = view["weight"][p]
    diff = view["mine"][p] - view["opp"][p]
    if diff > UNITS_PER_TURN:
        return 0.1 * w
    if diff >= 0:
        return w * (3.0 if diff <= 1 else 1.5)
    return w * (2.5 if -diff < UNITS_PER_TURN else 0.3)


def greedy_assign(view, candidates, base, spread, opp_pred, deadline):
    assign = dict(base)
    placed = sum(assign.values())
    while placed < UNITS_PER_TURN:
        best_p, best_s = None, None
        for p in candidates:
            if best_p is not None and time.perf_counter() > deadline:
                break
            assign[p] = assign.get(p, 0) + 1
            s = plan_score(view, (assign, spread), opp_pred)
            assign[p] -= 1
            if not assign[p]:
                del assign[p]
            if best_s is None or s > best_s:
                best_p, best_s = p, s
        if best_p is None:
            break
        assign[best_p] = assign.get(best_p, 0) + 1
        placed += 1
    return assign


def plan(view, opp_pred, deadline):
    can = view["can"]
    targets = [p for p, c in enumerate(can) if c]
    if not targets:
        return {}, None
    targets.sort(key=lambda p: quick_priority(view, p), reverse=True)
    candidates = targets[:CANDIDATE_COUNT]

    assign = greedy_assign(view, candidates, {}, None, opp_pred, deadline)
    best = (plan_score(view, (assign, None), opp_pred), assign, None)

    mine, adj, owner = view["mine"], view["adj"], view["owner"]
    sources = [p for p in range(len(mine))
               if mine[p] + (UNITS_PER_TURN if can[p] else 0) >= SPREAD_COST]
    sources.sort(key=lambda p: sum(owner[q] != ME for q in adj[p]) - 0.1 * mine[p], reverse=True)
    for s in sources[:SPREAD_SOURCES]:
        if time.perf_counter() > deadline:
            break
        if mine[s] + assign.get(s, 0) >= SPREAD_COST:
            sc = plan_score(view, (assign, s), opp_pred)
            if sc > best[0]:
                best = (sc, assign, s)
        need = max(0, SPREAD_COST - mine[s])
        if need and can[s]:
            a = greedy_assign(view, candidates, {s: need}, s, opp_pred, deadline)
            sc = plan_score(view, (a, s), opp_pred)
            if sc > best[0]:
                best = (sc, a, s)
    return best[1], best[2]


def choose_action(view, start, budget):
    opp_deadline = start + OPP_SHARE * budget
    opp_pred = plan(swapped(view), None, opp_deadline)
    return plan(view, opp_pred, start + budget)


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
    turn = 0
    while True:
        mine, my_tol, opp, opp_tol, can = read_turn(planet_count)
        start = time.perf_counter()
        turn += 1
        view = make_view(adj, weight, mine, my_tol, opp, opp_tol, planet_count - turn + 1)
        view["can"] = [bool(c) for c in can]     # trust the referee for our own reach
        budget = FIRST_TURN_BUDGET if turn == 1 else TIME_BUDGET
        assign, spread = choose_action(view, start, budget)
        fallback = next((p for p, c in enumerate(can) if c), 0)
        print(format_action(assign, spread, fallback), flush=True)
        log(f"t{turn} assign={assign} spread={spread} "
            f"{(time.perf_counter() - start) * 1000:.1f}ms")


if __name__ == "__main__":
    try:
        main()
    except EOFError:
        pass
