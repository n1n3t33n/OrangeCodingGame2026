// ODC Champions 2026 - planet control bot, v6 (v4 algorithm, constants tuned by self-play).
//
// Single file because CodinGame accepts one source file.
// Same algorithm as the Python v4:
// - predict the opponent's move with the greedy planner seen from its side;
// - greedy placement of the 5 units + a few spread plans, each scored by simulating the
//   turn (both assignments, both spreads, attrition) and evaluating the result;
// - evaluation = ownership now + projected ownership after HORIZON turns of attrition
//   - opponent's best next-turn gain (budgeted knapsack, spreads included)
//   + our best next-turn gain.
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <iostream>
#include <string>
#include <vector>

using namespace std;

// ------------------------------------------------------------------ constants
constexpr int MAXP = 90;
constexpr int UNITS_PER_TURN = 5;
constexpr int SPREAD_COST = 5;
constexpr double TIME_BUDGET = 0.030;       // seconds, safety margin under 50 ms
constexpr double FIRST_TURN_BUDGET = 0.5;
constexpr double OPP_SHARE = 0.35;          // share of the budget predicting the opponent
constexpr int CANDIDATE_COUNT = 24;
constexpr int SPREAD_SOURCES = 8;
constexpr double PREDICTION_MIX = 0.6;      // "opponent plays prediction" vs "passive"
constexpr double THREAT_FACTOR = 0.8;
constexpr double OPPORTUNITY_FACTOR = 0.35;
constexpr double TOLERANCE_VALUE = 0.03;
constexpr double DEGREE_WEIGHT = 0.05;
constexpr double UNIT_VALUE = 0.02;
constexpr int HORIZON = 5;
constexpr double PROJECTION_WEIGHT = 0.7;
constexpr int ME = 1, OPP = -1, NOBODY = 0;

using Clock = chrono::steady_clock;

// ---------------------------------------------------------------------- graph
int N;
vector<int> adj[MAXP];
double weight[MAXP];

// ---------------------------------------------------------------------- state
// One side's view: "mine" is the side we plan for.
struct View {
    int mine[MAXP], opp[MAXP], myTol[MAXP], oppTol[MAXP], owner[MAXP];
    bool can[MAXP], oppCan[MAXP];
    int turnsLeft;
};

struct Action {
    int assign[MAXP];       // units per planet
    int spread = -1;        // -1 = NONE
    Action() { fill(assign, assign + MAXP, 0); }
    int placed() const {
        int s = 0;
        for (int p = 0; p < N; ++p) s += assign[p];
        return s;
    }
};

inline int ownerOf(int m, int o) { return m > o ? ME : (o > m ? OPP : NOBODY); }

void computeOwners(const int* mine, const int* opp, int* owner) {
    for (int p = 0; p < N; ++p) owner[p] = ownerOf(mine[p], opp[p]);
}

void computeReach(const int* units, const int* tol, const int* owner, int side, bool* out) {
    for (int p = 0; p < N; ++p) {
        bool r = tol[p] > 0 && units[p] > 0;
        if (tol[p] > 0 && !r)
            for (int q : adj[p]) if (owner[q] == side) { r = true; break; }
        out[p] = r;
    }
}

View makeView(const int* mine, const int* myTol, const int* opp, const int* oppTol, int turnsLeft) {
    View v;
    copy(mine, mine + N, v.mine);
    copy(myTol, myTol + N, v.myTol);
    copy(opp, opp + N, v.opp);
    copy(oppTol, oppTol + N, v.oppTol);
    v.turnsLeft = turnsLeft;
    computeOwners(v.mine, v.opp, v.owner);
    computeReach(v.mine, v.myTol, v.owner, ME, v.can);
    computeReach(v.opp, v.oppTol, v.owner, OPP, v.oppCan);
    return v;
}

View swapped(const View& v) { return makeView(v.opp, v.oppTol, v.mine, v.myTol, v.turnsLeft); }

// ------------------------------------------------------------- turn simulation
struct After {
    int mine[MAXP], opp[MAXP], owner[MAXP], myTol[MAXP], oppTol[MAXP];
};

void simulate(const View& v, const Action& me, const Action* op, After& r) {
    int mine[MAXP], opp[MAXP], owner[MAXP];
    copy(v.mine, v.mine + N, mine);
    copy(v.opp, v.opp + N, opp);
    copy(v.myTol, v.myTol + N, r.myTol);
    copy(v.oppTol, v.oppTol + N, r.oppTol);
    for (int p = 0; p < N; ++p)
        if (me.assign[p] && v.can[p]) { mine[p] += me.assign[p]; r.myTol[p]--; }
    if (op)
        for (int p = 0; p < N; ++p)
            if (op->assign[p] && v.oppCan[p]) { opp[p] += op->assign[p]; r.oppTol[p]--; }
    if (me.spread >= 0 && mine[me.spread] >= SPREAD_COST) {
        mine[me.spread] -= SPREAD_COST;
        for (int q : adj[me.spread]) mine[q]++;
    }
    if (op && op->spread >= 0 && opp[op->spread] >= SPREAD_COST) {
        opp[op->spread] -= SPREAD_COST;
        for (int q : adj[op->spread]) opp[q]++;
    }
    computeOwners(mine, opp, owner);
    for (int p = 0; p < N; ++p) {
        int bal = 0;
        for (int q : adj[p]) bal += owner[q];
        r.mine[p] = mine[p] - (bal < 0 && mine[p] > 0 ? 1 : 0);
        r.opp[p] = opp[p] - (bal > 0 && opp[p] > 0 ? 1 : 0);
    }
    computeOwners(r.mine, r.opp, r.owner);
}

// ------------------------------------------------------------------ evaluation
struct Item { int cost; double value; };

// Greedy knapsack over items (best value per unit first) plus at most one spread.
double bestGain(vector<Item>& items, vector<Item>& spreads, int budget = UNITS_PER_TURN) {
    sort(items.begin(), items.end(), [](const Item& a, const Item& b) {
        return a.value / a.cost > b.value / b.cost;
    });
    auto fill = [&](int left) {
        double total = 0;
        for (const Item& it : items) {
            if (it.cost <= left) {
                left -= it.cost;
                total += it.value;
                if (left == 0) break;
            }
        }
        return total;
    };
    double best = fill(budget);
    sort(spreads.begin(), spreads.end(), [](const Item& a, const Item& b) { return a.value > b.value; });
    for (size_t i = 0; i < spreads.size() && i < 2; ++i)
        if (spreads[i].value > 0) best = max(best, spreads[i].value + fill(budget - spreads[i].cost));
    return best;
}

// Captures and spreads available next turn to the attacker `att` against `dfd`.
// `owner` is seen from the attacker's side (side == ME means attacker-owned).
double sideGain(const int* owner, const int* att, const int* attTol, const int* dfd) {
    static vector<Item> items, spreads;
    items.clear();
    spreads.clear();
    for (int p = 0; p < N; ++p) {
        if (attTol[p] <= 0) continue;
        bool near = att[p] > 0;
        if (!near)
            for (int q : adj[p]) if (owner[q] == ME) { near = true; break; }
        if (!near) continue;
        int diff = dfd[p] - att[p];
        double w = weight[p];
        if (diff == 0) items.push_back({1, w});
        else if (diff > 0) {
            items.push_back({diff + 1, 2 * w});
            items.push_back({diff, w});
        }
        if (att[p] + UNITS_PER_TURN >= SPREAD_COST) {
            int cost = max(0, SPREAD_COST - att[p]);
            double value = 0;
            for (int q : adj[p]) {
                int d = dfd[q] - att[q];
                if (d == 0 || d == 1) value += weight[q];
            }
            if (att[p] + cost - SPREAD_COST <= dfd[p]) value -= w;
            spreads.push_back({cost, value});
        }
    }
    return bestGain(items, spreads);
}

double evaluate(const View& v, const After& a) {
    int horizon = min(HORIZON, v.turnsLeft - 1);
    double score = 0;
    for (int p = 0; p < N; ++p) {
        int proj = a.owner[p];
        if (horizon > 0) {
            int bal = 0;
            for (int q : adj[p]) bal += a.owner[q];
            int m = a.mine[p], o = a.opp[p];
            if (bal < 0) m = max(0, m - horizon);
            else if (bal > 0) o = max(0, o - horizon);
            proj = ownerOf(m, o);
        }
        score += (a.owner[p] + PROJECTION_WEIGHT * proj) * weight[p]
                 + UNIT_VALUE * (a.mine[p] - a.opp[p]) + TOLERANCE_VALUE * a.myTol[p];
    }
    if (v.turnsLeft > 1) {
        int negOwner[MAXP];
        for (int p = 0; p < N; ++p) negOwner[p] = -a.owner[p];
        score -= THREAT_FACTOR * sideGain(negOwner, a.opp, a.oppTol, a.mine);
        score += OPPORTUNITY_FACTOR * sideGain(a.owner, a.mine, a.myTol, a.opp);
    }
    return score;
}

double planScore(const View& v, const Action& act, const Action* oppPred) {
    After a;
    simulate(v, act, nullptr, a);
    double passive = evaluate(v, a);
    if (!oppPred) return passive;
    simulate(v, act, oppPred, a);
    return PREDICTION_MIX * evaluate(v, a) + (1 - PREDICTION_MIX) * passive;
}

// -------------------------------------------------------------------- planning
double elapsed(Clock::time_point start) {
    return chrono::duration<double>(Clock::now() - start).count();
}

double quickPriority(const View& v, int p) {
    double w = weight[p];
    int diff = v.mine[p] - v.opp[p];
    if (diff > UNITS_PER_TURN) return 0.1 * w;
    if (diff >= 0) return w * (diff <= 1 ? 3.0 : 1.5);
    return w * (-diff < UNITS_PER_TURN ? 2.5 : 0.3);
}

Action greedyAssign(const View& v, const vector<int>& cands, Action act, const Action* oppPred,
                    Clock::time_point start, double deadline) {
    int placed = act.placed();
    while (placed < UNITS_PER_TURN) {
        int bestP = -1;
        double bestS = 0;
        for (int p : cands) {
            if (bestP >= 0 && elapsed(start) > deadline) break;
            act.assign[p]++;
            double s = planScore(v, act, oppPred);
            act.assign[p]--;
            if (bestP < 0 || s > bestS) { bestP = p; bestS = s; }
        }
        if (bestP < 0) break;
        act.assign[bestP]++;
        placed++;
    }
    return act;
}

Action plan(const View& v, const Action* oppPred, Clock::time_point start, double deadline) {
    vector<int> targets;
    for (int p = 0; p < N; ++p) if (v.can[p]) targets.push_back(p);
    if (targets.empty()) return Action();
    stable_sort(targets.begin(), targets.end(),
                [&](int a, int b) { return quickPriority(v, a) > quickPriority(v, b); });
    if ((int)targets.size() > CANDIDATE_COUNT) targets.resize(CANDIDATE_COUNT);

    Action base = greedyAssign(v, targets, Action(), oppPred, start, deadline);
    Action best = base;
    double bestScore = planScore(v, base, oppPred);

    vector<int> sources;
    for (int p = 0; p < N; ++p)
        if (v.mine[p] + (v.can[p] ? UNITS_PER_TURN : 0) >= SPREAD_COST) sources.push_back(p);
    auto srcKey = [&](int p) {
        int notMine = 0;
        for (int q : adj[p]) if (v.owner[q] != ME) notMine++;
        return notMine - 0.1 * v.mine[p];
    };
    stable_sort(sources.begin(), sources.end(), [&](int a, int b) { return srcKey(a) > srcKey(b); });
    for (size_t i = 0; i < sources.size() && (int)i < SPREAD_SOURCES; ++i) {
        if (elapsed(start) > deadline) break;
        int s = sources[i];
        if (v.mine[s] + base.assign[s] >= SPREAD_COST) {
            Action a = base;
            a.spread = s;
            double sc = planScore(v, a, oppPred);
            if (sc > bestScore) { bestScore = sc; best = a; }
        }
        int need = max(0, SPREAD_COST - v.mine[s]);
        if (need && v.can[s]) {
            Action seed;
            seed.assign[s] = need;
            seed.spread = s;
            Action a = greedyAssign(v, targets, seed, oppPred, start, deadline);
            double sc = planScore(v, a, oppPred);
            if (sc > bestScore) { bestScore = sc; best = a; }
        }
    }
    return best;
}

Action chooseAction(const View& v, Clock::time_point start, double budget) {
    View sw = swapped(v);
    Action oppPred = plan(sw, nullptr, start, OPP_SHARE * budget);
    return plan(v, &oppPred, start, budget);
}

// ------------------------------------------------------------------- main loop
int main() {
    ios::sync_with_stdio(false);
    int edgeCount;
    if (!(cin >> N >> edgeCount)) return 0;
    for (int i = 0; i < edgeCount; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    for (int p = 0; p < N; ++p) weight[p] = 1.0 + DEGREE_WEIGHT * adj[p].size();

    for (int turn = 1;; ++turn) {
        int mine[MAXP], myTol[MAXP], opp[MAXP], oppTol[MAXP], can[MAXP];
        for (int p = 0; p < N; ++p)
            if (!(cin >> mine[p] >> myTol[p] >> opp[p] >> oppTol[p] >> can[p])) return 0;
        Clock::time_point start = Clock::now();
        View v = makeView(mine, myTol, opp, oppTol, N - turn + 1);
        for (int p = 0; p < N; ++p) v.can[p] = can[p] != 0;   // trust the referee for our reach
        double budget = turn == 1 ? FIRST_TURN_BUDGET : TIME_BUDGET;
        Action act = chooseAction(v, start, budget);

        vector<int> ids;
        for (int p = 0; p < N; ++p)
            for (int k = 0; k < act.assign[p]; ++k) ids.push_back(p);
        int fallback = 0;
        for (int p = 0; p < N; ++p) if (can[p]) { fallback = p; break; }
        while ((int)ids.size() < UNITS_PER_TURN) ids.push_back(ids.empty() ? fallback : ids[0]);
        string out;
        for (int i = 0; i < UNITS_PER_TURN; ++i) out += to_string(ids[i]) + "\n";
        out += act.spread < 0 ? "NONE" : to_string(act.spread);
        cout << out << endl;
        cerr << "t" << turn << " " << elapsed(start) * 1000 << "ms" << endl;
    }
}
