"""ODC Champions 2026 - planet control bot, v2.

Single file because CodinGame accepts one source file.
Changes from v1:
- a tie (including 0-0) makes a planet neutral (rule verified on real logs);
- threat = what the opponent can really take next turn with its 5 units
  (cheapest captures first) instead of a penalty on every exposed planet;
- bonus for our own cheap captures next turn (expansion potential).
"""
import sys
import time

# ---------------------------------------------------------------- constants
UNITS_PER_TURN = 5
SPREAD_COST = 5
TIME_BUDGET = 0.030          # seconds, safety margin under the 50 ms limit
FIRST_TURN_BUDGET = 0.5
CANDIDATE_COUNT = 14         # planets examined by the greedy unit placement
SPREAD_SOURCES = 5
THREAT_FACTOR = 0.8          # share of the opponent's best next-turn gain we expect to suffer
OPPORTUNITY_FACTOR = 0.35    # share of our best next-turn gain we count now
TOLERANCE_VALUE = 0.03       # value of keeping one point of tolerance
DEGREE_WEIGHT = 0.05
UNIT_VALUE = 0.02            # tie-break: more units (vs opponent) is slightly better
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


def owners(mine, opp):
    """Strict majority controls; a tie makes the planet neutral."""
    return [ME if m > o else OPP if o > m else NOBODY for m, o in zip(mine, opp)]


# ---------------------------------------------------------- turn simulation
def simulate(game, assign, spread):
    """Apply our assignment + spread (opponent passive), then attrition.

    Returns (mine, opp, owner, my_tol) after the turn. Never mutates inputs.
    """
    adj = game["adj"]
    mine = list(game["mine"])
    opp = game["opp"]
    my_tol = list(game["my_tol"])

    for p, k in assign.items():
        mine[p] += k
        my_tol[p] -= 1
    if spread is not None and mine[spread] >= SPREAD_COST:
        mine[spread] -= SPREAD_COST
        for q in adj[spread]:
            mine[q] += 1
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
    return new_mine, new_opp, owners(new_mine, new_opp), my_tol


# ---------------------------------------------------------------- evaluation
def best_gain(items, budget=UNITS_PER_TURN):
    """Greedy knapsack: items are (cost, value); best value per unit first."""
    items.sort(key=lambda it: it[1] / it[0], reverse=True)
    total = 0.0
    for cost, value in items:
        if cost <= budget:
            budget -= cost
            total += value
            if budget == 0:
                break
    return total


def evaluate(game, mine, opp, owner, my_tol):
    adj, weight, opp_tol = game["adj"], game["weight"], game["opp_tol"]
    last_turn = game["turns_left"] <= 1
    score = 0.0
    opp_items, my_items = [], []
    for p, own in enumerate(owner):
        w = weight[p]
        score += own * w + UNIT_VALUE * (mine[p] - opp[p]) + TOLERANCE_VALUE * my_tol[p]
        if last_turn:
            continue
        diff = mine[p] - opp[p]
        nb_me = nb_opp = False
        for q in adj[p]:
            if owner[q] == ME:
                nb_me = True
            elif owner[q] == OPP:
                nb_opp = True
        # What the opponent can take next turn.
        if opp_tol[p] > 0 and (opp[p] > 0 or nb_opp) and diff >= 0:
            if diff == 0:
                opp_items.append((1, w))                    # neutral -> theirs
            else:
                opp_items.append((diff + 1, 2 * w))         # ours -> theirs
                opp_items.append((diff, w))                 # ours -> neutral
        # What we can take next turn.
        if my_tol[p] > 0 and (mine[p] > 0 or nb_me) and diff <= 0:
            if diff == 0:
                my_items.append((1, w))
            else:
                my_items.append((1 - diff, 2 * w))
    if not last_turn:
        score -= THREAT_FACTOR * best_gain(opp_items)
        score += OPPORTUNITY_FACTOR * best_gain(my_items)
    return score


def plan_score(game, assign, spread):
    return evaluate(game, *simulate(game, assign, spread))


# ------------------------------------------------------------------ planning
def quick_priority(game, p):
    """Cheap pre-filter: contested, neutral or enemy planets near us first."""
    mine, opp = game["mine"], game["opp"]
    w = game["weight"][p]
    diff = mine[p] - opp[p]
    if diff > UNITS_PER_TURN:
        return 0.1 * w
    if diff >= 0:
        return w * (3.0 if diff <= 1 else 1.5)
    return w * (2.5 if -diff < UNITS_PER_TURN else 0.3)


def greedy_assign(game, candidates, base, spread, deadline):
    assign = dict(base)
    placed = sum(assign.values())
    while placed < UNITS_PER_TURN:
        best_p, best_s = None, None
        for p in candidates:
            if best_p is not None and time.perf_counter() > deadline:
                break
            assign[p] = assign.get(p, 0) + 1
            s = plan_score(game, assign, spread)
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


def choose_action(game, deadline):
    can = game["can"]
    targets = [p for p, c in enumerate(can) if c]
    if not targets:
        return {}, None
    targets.sort(key=lambda p: quick_priority(game, p), reverse=True)
    candidates = targets[:CANDIDATE_COUNT]

    assign = greedy_assign(game, candidates, {}, None, deadline)
    best = (plan_score(game, assign, None), assign, None)

    mine, adj, owner = game["mine"], game["adj"], game["owner"]
    sources = [p for p in range(len(mine))
               if mine[p] + (UNITS_PER_TURN if can[p] else 0) >= SPREAD_COST]
    sources.sort(key=lambda p: sum(owner[q] != ME for q in adj[p]) - 0.1 * mine[p],
                 reverse=True)
    for s in sources[:SPREAD_SOURCES]:
        if time.perf_counter() > deadline:
            break
        if mine[s] + assign.get(s, 0) >= SPREAD_COST:
            sc = plan_score(game, assign, s)
            if sc > best[0]:
                best = (sc, assign, s)
        need = max(0, SPREAD_COST - mine[s])
        if need and can[s]:
            a = greedy_assign(game, candidates, {s: need}, s, deadline)
            sc = plan_score(game, a, s)
            if sc > best[0]:
                best = (sc, a, s)
    return best[1], best[2]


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
        game = {
            "adj": adj, "weight": weight, "mine": mine, "my_tol": my_tol,
            "opp": opp, "opp_tol": opp_tol, "can": can, "owner": owners(mine, opp),
            "turns_left": planet_count - turn + 1,
        }
        budget = FIRST_TURN_BUDGET if turn == 1 else TIME_BUDGET
        assign, spread = choose_action(game, start + budget)
        fallback = next((p for p, c in enumerate(can) if c), 0)
        print(format_action(assign, spread, fallback), flush=True)
        log(f"t{turn} assign={assign} spread={spread} "
            f"{(time.perf_counter() - start) * 1000:.1f}ms")


if __name__ == "__main__":
    try:
        main()
    except EOFError:
        pass
