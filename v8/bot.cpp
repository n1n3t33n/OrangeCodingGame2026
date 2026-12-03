// ODC Champions 2026 - planet control bot, v8.
//
// Single file because CodinGame accepts one source file.
// Builds on the v4 evaluation (ownership + attrition projection + next-turn threat/opportunity)
// and replaces the single greedy plan by a robust search:
// 1. opponent models: passive, naive greedy prediction, and iterated best responses to our plan;
// 2. our candidates: several greedy seeds (incl. spread plans), improved by hill climbing
//    (move one unit / change the spread) over every useful reachable planet;
// 3. each candidate is scored against every opponent model and aggregated robustly
//    (weighted mean blended with the worst case), which exposes "tie then spread" traps.
// Graph structure: cut vertices (Tarjan) get a weight bonus, frontier planets are favoured
// as candidates.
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
constexpr int ME = 1, OPP = -1, NOBODY = 0;

// time (seconds)
constexpr double TURN_BUDGET = 0.018;
constexpr double FIRST_TURN_BUDGET = 0.7;
constexpr double PREDICTION_SHARE = 0.15;   // share of the budget for the naive opponent model

// evaluation (v4 values)
constexpr double THREAT_FACTOR = 0.8;
constexpr double OPPORTUNITY_FACTOR = 0.35;
constexpr double NEUTRAL_THREAT_SCALE = 1.0;  // opponent taking an empty neutral planet
constexpr double TOLERANCE_VALUE = 0.03;
constexpr double DEGREE_WEIGHT = 0.05;
constexpr double CUT_VERTEX_BONUS = 0.0;
constexpr double UNIT_VALUE = 0.02;
constexpr int HORIZON = 5;
constexpr double PROJECTION_WEIGHT = 0.7;

// planners
constexpr int GREEDY_CANDIDATES = 12;       // opponent model / seeds (v4 setting)
constexpr int SEARCH_CANDIDATES = MAXP;       // our hill-climbing neighbourhood
constexpr int SPREAD_SOURCES = 4;
constexpr double NAIVE_MIX = 0.6;           // seed planner: "opponent plays prediction" weight
constexpr double RESPONSE_MIX = 1.0;        // best-response planner trusts our plan fully

// robust aggregation over opponent models
constexpr double PASSIVE_WEIGHT = 0.3;
constexpr double PREDICTION_WEIGHT = 0.45;
constexpr double RESPONSE_WEIGHT = 0.25;    // shared by all best responses
constexpr int ALL_IN_PLANETS = 2;            // v8: opponent 'all 5 units here' threats modelled
constexpr double ALL_IN_WEIGHT = 0.1;        // each; mostly felt through the worst case
constexpr double WORST_CASE_WEIGHT = 0.25;
constexpr int MAX_RESPONSES = 3;
constexpr bool RESPONSE_CLIMB = false;        // refine best responses by hill climbing
constexpr double RESPONSE_CLIMB_SHARE = 0.1;
constexpr double RESPONSE_START_LIMIT = 0.5;  // no new best response after this budget share

// opening lookahead (turn 1 only, big time budget): depth-2 matrix games
constexpr bool OPENING_LOOKAHEAD = true;
constexpr int OPENING_CANDIDATES = 8;       // our turn-1 candidates examined in depth
constexpr int OPENING_REPLIES = 3;          // opponent turn-1 moves per candidate
constexpr int OPENING_MOVES = 10;           // actions per side in each turn-2 matrix
constexpr double OPENING_SHARE = 0.85;      // budget share before the depth-2 pass stops

// local search
constexpr int CLIMB_STARTS = 3;
constexpr double IMPROVEMENT_EPS = 1e-9;


using Clock = chrono::steady_clock;

// ---------------------------------------------------------------------- graph
int N;
vector<int> adj[MAXP];
double weight[MAXP];
bool cutVertex[MAXP];

// Tarjan's low-link: marks articulation points of the (connected or not) graph.
void findCutVertices() {
    int disc[MAXP], low[MAXP], timer = 0;
    fill(disc, disc + N, -1);
    struct Frame { int v, parent; size_t next; int children; };
    for (int root = 0; root < N; ++root) {
        if (disc[root] >= 0) continue;
        vector<Frame> stack{{root, -1, 0, 0}};
        disc[root] = low[root] = timer++;
        while (!stack.empty()) {
            Frame& f = stack.back();
            if (f.next < adj[f.v].size()) {
                int u = adj[f.v][f.next++];
                if (u == f.parent) continue;
                if (disc[u] >= 0) { low[f.v] = min(low[f.v], disc[u]); continue; }
                disc[u] = low[u] = timer++;
                f.children++;
                stack.push_back({u, f.v, 0, 0});
                continue;
            }
            Frame done = f;
            stack.pop_back();
            if (stack.empty()) {
                if (done.children > 1) cutVertex[done.v] = true;
                break;
            }
            Frame& par = stack.back();
            low[par.v] = min(low[par.v], low[done.v]);
            if (par.parent >= 0 && low[done.v] >= disc[par.v]) cutVertex[par.v] = true;
        }
    }
}

void initGraph() {
    findCutVertices();
    for (int p = 0; p < N; ++p)
        weight[p] = 1.0 + DEGREE_WEIGHT * adj[p].size() + (cutVertex[p] ? CUT_VERTEX_BONUS : 0.0);
}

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
    bool operator==(const Action& o) const {
        if (spread != o.spread) return false;
        for (int p = 0; p < N; ++p) if (assign[p] != o.assign[p]) return false;
        return true;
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
// `neutralScale` discounts the capture of empty neutral planets.
double sideGain(const int* owner, const int* att, const int* attTol, const int* dfd,
                double neutralScale) {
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
        if (diff == 0) items.push_back({1, dfd[p] == 0 ? neutralScale * w : w});
        else if (diff > 0) {
            items.push_back({diff + 1, 2 * w});
            items.push_back({diff, w});
        }
        if (att[p] + UNITS_PER_TURN >= SPREAD_COST) {
            int cost = max(0, SPREAD_COST - att[p]);
            double value = 0;
            for (int q : adj[p]) {
                int d = dfd[q] - att[q];
                if (d == 1 || (d == 0 && dfd[q] > 0)) value += weight[q];
                else if (d == 0) value += neutralScale * weight[q];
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
        score -= THREAT_FACTOR * sideGain(negOwner, a.opp, a.oppTol, a.mine, NEUTRAL_THREAT_SCALE);
        score += OPPORTUNITY_FACTOR * sideGain(a.owner, a.mine, a.myTol, a.opp, 1.0);
    }
    return score;
}

double scoreAgainst(const View& v, const Action& act, const Action* op) {
    After a;
    simulate(v, act, op, a);
    return evaluate(v, a);
}

// ------------------------------------------------------------------- timing
double elapsed(Clock::time_point start) {
    return chrono::duration<double>(Clock::now() - start).count();
}

struct Timer {
    Clock::time_point start;
    double limit;
    bool over() const { return elapsed(start) > limit; }
};

// ----------------------------------------------- greedy planner (v4, used as a model)
// mix = weight of "opponent plays oppPred" against "opponent passive".
double mixedScore(const View& v, const Action& act, const Action* oppPred, double mix) {
    double passive = scoreAgainst(v, act, nullptr);
    if (!oppPred) return passive;
    return mix * scoreAgainst(v, act, oppPred) + (1 - mix) * passive;
}

double quickPriority(const View& v, int p) {
    double w = weight[p];
    int diff = v.mine[p] - v.opp[p];
    if (diff > UNITS_PER_TURN) return 0.1 * w;
    if (diff >= 0) return w * (diff <= 1 ? 3.0 : 1.5);
    return w * (-diff < UNITS_PER_TURN ? 2.5 : 0.3);
}

vector<int> topTargets(const View& v, int count) {
    vector<int> targets;
    for (int p = 0; p < N; ++p) if (v.can[p]) targets.push_back(p);
    stable_sort(targets.begin(), targets.end(),
                [&](int a, int b) { return quickPriority(v, a) > quickPriority(v, b); });
    if ((int)targets.size() > count) targets.resize(count);
    return targets;
}

Action greedyAssign(const View& v, const vector<int>& cands, Action act, const Action* oppPred,
                    double mix, const Timer& t) {
    int placed = act.placed();
    while (placed < UNITS_PER_TURN) {
        int bestP = -1;
        double bestS = 0;
        for (int p : cands) {
            if (bestP >= 0 && t.over()) break;
            act.assign[p]++;
            double s = mixedScore(v, act, oppPred, mix);
            act.assign[p]--;
            if (bestP < 0 || s > bestS) { bestP = p; bestS = s; }
        }
        if (bestP < 0) break;
        act.assign[bestP]++;
        placed++;
    }
    return act;
}

// Planets worth spreading from, most promising first.
vector<int> spreadSources(const View& v) {
    vector<int> sources;
    for (int p = 0; p < N; ++p)
        if (v.mine[p] + (v.can[p] ? UNITS_PER_TURN : 0) >= SPREAD_COST) sources.push_back(p);
    auto key = [&](int p) {
        int notMine = 0;
        for (int q : adj[p]) if (v.owner[q] != ME) notMine++;
        return notMine - 0.1 * v.mine[p];
    };
    stable_sort(sources.begin(), sources.end(), [&](int a, int b) { return key(a) > key(b); });
    return sources;
}

// Greedy plan plus spread variants; every plan built is appended to `out` (seeds).
Action greedyPlan(const View& v, const Action* oppPred, double mix, const Timer& t,
                  vector<Action>* out = nullptr) {
    vector<int> targets = topTargets(v, GREEDY_CANDIDATES);
    if (targets.empty()) return Action();
    Action base = greedyAssign(v, targets, Action(), oppPred, mix, t);
    Action best = base;
    double bestScore = mixedScore(v, base, oppPred, mix);
    if (out) out->push_back(base);
    vector<int> sources = spreadSources(v);
    for (size_t i = 0; i < sources.size() && (int)i < SPREAD_SOURCES; ++i) {
        if (t.over()) break;
        int s = sources[i];
        if (v.mine[s] + base.assign[s] >= SPREAD_COST) {
            Action a = base;
            a.spread = s;
            double sc = mixedScore(v, a, oppPred, mix);
            if (out) out->push_back(a);
            if (sc > bestScore) { bestScore = sc; best = a; }
        }
        int need = max(0, SPREAD_COST - v.mine[s]);
        if (need && v.can[s]) {
            Action seed;
            seed.assign[s] = need;
            seed.spread = s;
            Action a = greedyAssign(v, targets, seed, oppPred, mix, t);
            double sc = mixedScore(v, a, oppPred, mix);
            if (out) out->push_back(a);
            if (sc > bestScore) { bestScore = sc; best = a; }
        }
    }
    return best;
}

// --------------------------------------------------------- robust search
struct OpponentModel {
    vector<Action> moves;   // moves[0] = passive (empty action)
    vector<double> weights;
};

double robustScore(const View& v, const Action& act, const OpponentModel& m) {
    double sum = 0, wsum = 0, worst = 1e18;
    for (size_t k = 0; k < m.moves.size(); ++k) {
        double s = scoreAgainst(v, act, &m.moves[k]);
        sum += m.weights[k] * s;
        wsum += m.weights[k];
        worst = min(worst, s);
    }
    return (1 - WORST_CASE_WEIGHT) * sum / wsum + WORST_CASE_WEIGHT * worst;
}

// Search neighbourhood: reachable planets, the most relevant first.
vector<int> searchTargets(const View& v) { return topTargets(v, SEARCH_CANDIDATES); }

bool validSpread(const View& v, const Action& a, int s) {
    return v.mine[s] + (v.can[s] ? a.assign[s] : 0) >= SPREAD_COST;
}

// Macro move: shift units onto `s` (taken from the biggest other stacks) so it can spread.
bool loadForSpread(const View& v, Action& a, int s) {
    if (!v.can[s]) return false;
    int need = SPREAD_COST - v.mine[s] - a.assign[s];
    if (need > UNITS_PER_TURN - a.assign[s]) return false;
    for (; need > 0; --need) {
        int from = -1;
        for (int p = 0; p < N; ++p)
            if (p != s && a.assign[p] > 0 && (from < 0 || a.assign[p] > a.assign[from])) from = p;
        if (from < 0) a.assign[s]++;   // fewer than 5 units placed: add one
        else { a.assign[from]--; a.assign[s]++; }
        if (a.spread >= 0 && a.spread != s && !validSpread(v, a, a.spread)) a.spread = -1;
    }
    return true;
}

// Variable-neighbourhood hill climbing (first improvement):
// 1. move one unit, 2. move a whole stack, 3. change the spread (loading its source if needed).
void hillClimb(const View& v, const vector<int>& targets, const OpponentModel& m,
               Action& cur, double& curScore, const Timer& t) {
    auto accept = [&](const Action& nxt) {
        double s = robustScore(v, nxt, m);
        if (s <= curScore + IMPROVEMENT_EPS) return false;
        cur = nxt;
        curScore = s;
        return true;
    };
    auto moveUnits = [&](int units) {   // units == 0: the whole stack
        for (int a = 0; a < N; ++a) {
            int k = units ? units : cur.assign[a];
            if (!cur.assign[a] || (units == 0 && k < 2)) continue;
            for (int b : targets) {
                if (b == a) continue;
                if (t.over()) return false;
                Action nxt = cur;
                nxt.assign[a] -= k;
                nxt.assign[b] += k;
                if (nxt.spread >= 0 && !validSpread(v, nxt, nxt.spread)) nxt.spread = -1;
                if (accept(nxt)) return true;
            }
        }
        return false;
    };
    auto changeSpread = [&]() {
        for (int s = -1; s < N; ++s) {
            if (s == cur.spread) continue;
            if (t.over()) return false;
            Action nxt = cur;
            if (s >= 0 && !validSpread(v, cur, s) && !loadForSpread(v, nxt, s)) continue;
            nxt.spread = s;
            if (accept(nxt)) return true;
        }
        return false;
    };
    while (!t.over()) {
        if (moveUnits(1) || moveUnits(0) || changeSpread()) continue;
        break;
    }
}

// Distinct actions sorted by robust score (best first).
vector<pair<double, Action>> rankDistinct(const View& v, const vector<Action>& seeds,
                                          const OpponentModel& m) {
    vector<pair<double, Action>> ranked;
    for (const Action& s : seeds) {
        bool dup = false;
        for (const auto& r : ranked) if (r.second == s) { dup = true; break; }
        if (!dup) ranked.push_back({robustScore(v, s, m), s});
    }
    stable_sort(ranked.begin(), ranked.end(),
                [](const auto& a, const auto& b) { return a.first > b.first; });
    return ranked;
}

// ------------------------------------------------------ opening lookahead
// Turn-2 candidate moves of one side: greedy plans, their spread variants, and
// "load a planet then spread" macros on the most promising sources.
vector<Action> turnTwoMoves(const View& v, const Timer& t) {
    vector<Action> moves;
    greedyPlan(v, nullptr, NAIVE_MIX, t, &moves);
    vector<int> sources = spreadSources(v);
    for (int s : sources) {
        if ((int)moves.size() >= 2 * OPENING_MOVES) break;
        for (int k = 0; k < (int)moves.size() && k < 2; ++k) {
            Action a = moves[k];
            if (!validSpread(v, a, s) && !loadForSpread(v, a, s)) continue;
            a.spread = s;
            moves.push_back(a);
        }
    }
    vector<pair<double, Action>> ranked;
    for (const Action& a : moves) {
        bool dup = false;
        for (const auto& r : ranked) if (r.second == a) { dup = true; break; }
        if (!dup) ranked.push_back({scoreAgainst(v, a, nullptr), a});
    }
    stable_sort(ranked.begin(), ranked.end(),
                [](const auto& a, const auto& b) { return a.first > b.first; });
    vector<Action> out;
    for (size_t i = 0; i < ranked.size() && (int)i < OPENING_MOVES; ++i) out.push_back(ranked[i].second);
    if (out.empty()) out.push_back(Action());
    return out;
}

// Value of the position after turn 1 as a simultaneous turn-2 matrix game:
// our best move against a blend of the opponent's worst-case and average reply.
double matrixValue(const View& v, const Timer& t) {
    vector<Action> ours = turnTwoMoves(v, t);
    vector<Action> theirs = turnTwoMoves(swapped(v), t);
    theirs.push_back(Action());
    double best = -1e18;
    for (const Action& a : ours) {
        double sum = 0, worst = 1e18;
        for (const Action& o : theirs) {
            double s = scoreAgainst(v, a, &o);
            sum += s;
            worst = min(worst, s);
        }
        best = max(best, (1 - WORST_CASE_WEIGHT) * sum / theirs.size() + WORST_CASE_WEIGHT * worst);
    }
    return best;
}

// Re-ranks the best turn-1 candidates by the turn-2 matrix value against each opponent move.
Action openingLookahead(const View& v, const vector<Action>& seeds, const OpponentModel& m,
                        const Timer& t) {
    vector<pair<double, Action>> ranked = rankDistinct(v, seeds, m);
    if ((int)ranked.size() > OPENING_CANDIDATES) ranked.resize(OPENING_CANDIDATES);
    // Stacking candidates: all units on one planet (pre-loading it for a later spread),
    // with or without a spread from an already loaded planet.
    for (int p = 0; p < N; ++p) {
        if (!v.can[p]) continue;
        Action a;
        a.assign[p] = UNITS_PER_TURN;
        ranked.push_back({0.0, a});
        for (int s = 0; s < N; ++s)
            if (s != p && validSpread(v, a, s)) { Action b = a; b.spread = s; ranked.push_back({0.0, b}); }
    }
    Action best = ranked[0].second;
    double bestValue = -1e18;
    for (size_t i = 0; i < ranked.size(); ++i) {
        double sum = 0, wsum = 0, worst = 1e18;
        for (size_t k = 0; k < m.moves.size() && (int)k < OPENING_REPLIES + 1; ++k) {
            if (t.over()) return best;
            After a;
            simulate(v, ranked[i].second, &m.moves[k], a);
            View next = makeView(a.mine, a.myTol, a.opp, a.oppTol, v.turnsLeft - 1);
            double val = matrixValue(next, t);
            sum += m.weights[k] * val;
            wsum += m.weights[k];
            worst = min(worst, val);
        }
        double value = (1 - WORST_CASE_WEIGHT) * sum / wsum + WORST_CASE_WEIGHT * worst;
        if (value > bestValue) { bestValue = value; best = ranked[i].second; }
    }
    return best;
}

// v8: an opponent can always pour its 5 units on one planet it reaches, then spread from a
// loaded neighbour (the spread lands after the assignments, so it has the last word).
// Losing a contested frontier planet by a single unit can lock us out of the map, so the
// most valuable contested planets get that "all in" reply in the opponent model.
void addAllInThreats(const View& v, OpponentModel& model) {
    vector<pair<double, int>> contested;
    for (int p = 0; p < N; ++p) {
        if (!v.oppCan[p] || v.owner[p] == OPP) continue;
        int margin = v.mine[p] - v.opp[p];
        if (margin > UNITS_PER_TURN + 1) continue;          // out of reach of one all-in turn
        bool frontier = v.owner[p] == ME;
        for (int q : adj[p]) frontier = frontier || v.owner[q] == ME;
        if (!frontier) continue;
        contested.push_back({weight[p] * (cutVertex[p] ? 2.0 : 1.0), p});
    }
    sort(contested.rbegin(), contested.rend());
    for (size_t i = 0; i < contested.size() && (int)i < ALL_IN_PLANETS; ++i) {
        int p = contested[i].second;
        Action a;
        a.assign[p] = UNITS_PER_TURN;
        for (int q : adj[p])
            if (v.opp[q] >= SPREAD_COST) { a.spread = q; break; }
        bool known = false;
        for (const Action& mv : model.moves) if (mv == a) { known = true; break; }
        if (known) continue;
        model.moves.push_back(a);
        model.weights.push_back(ALL_IN_WEIGHT);
    }
}

Action chooseAction(const View& v, Clock::time_point start, double budget) {
    Timer full{start, budget};
    View sw = swapped(v);
    OpponentModel model;
    model.moves.push_back(Action());
    model.weights.push_back(PASSIVE_WEIGHT);
    Action prediction = greedyPlan(sw, nullptr, NAIVE_MIX, Timer{start, PREDICTION_SHARE * budget});
    model.moves.push_back(prediction);
    model.weights.push_back(PREDICTION_WEIGHT);
    addAllInThreats(v, model);
    const size_t firstResponse = model.moves.size();

    vector<Action> seeds;
    greedyPlan(v, &prediction, NAIVE_MIX, full, &seeds);
    greedyPlan(v, nullptr, NAIVE_MIX, full, &seeds);
    if (seeds.empty()) return Action();

    vector<int> targets = searchTargets(v);
    Action best = seeds[0];
    int responses = 0;
    while (true) {
        // Multi-start: climb from the best few distinct seeds under the current model.
        vector<pair<double, Action>> ranked = rankDistinct(v, seeds, model);
        double bestScore = -1e18;
        for (size_t i = 0; i < ranked.size() && (int)i < CLIMB_STARTS; ++i) {
            if (i > 0 && full.over()) break;
            Action a = ranked[i].second;
            double sc = ranked[i].first;
            hillClimb(v, targets, model, a, sc, full);
            seeds.push_back(a);
            if (sc > bestScore) { bestScore = sc; best = a; }
        }
        if (elapsed(start) > RESPONSE_START_LIMIT * budget || responses >= MAX_RESPONSES) break;
        // Opponent's best response to our current plan joins the model.
        Action reply = greedyPlan(sw, &best, RESPONSE_MIX, full);
        if (RESPONSE_CLIMB) {
            OpponentModel us;
            us.moves.push_back(best);
            us.weights.push_back(1.0);
            double replyScore = robustScore(sw, reply, us);
            Timer replyTimer{start, min(budget, elapsed(start) + RESPONSE_CLIMB_SHARE * budget)};
            hillClimb(sw, searchTargets(sw), us, reply, replyScore, replyTimer);
        }
        bool known = false;
        for (const Action& mv : model.moves) if (mv == reply) { known = true; break; }
        if (known) break;
        responses++;
        model.moves.push_back(reply);
        model.weights.push_back(RESPONSE_WEIGHT);
        double share = RESPONSE_WEIGHT / responses;
        for (size_t k = firstResponse; k < model.weights.size(); ++k) model.weights[k] = share;
    }
    if (OPENING_LOOKAHEAD && budget >= FIRST_TURN_BUDGET && v.turnsLeft > 2)
        return openingLookahead(v, seeds, model, Timer{start, OPENING_SHARE * budget});
    return best;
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
    initGraph();

    for (int turn = 1;; ++turn) {
        int mine[MAXP], myTol[MAXP], opp[MAXP], oppTol[MAXP], can[MAXP];
        for (int p = 0; p < N; ++p)
            if (!(cin >> mine[p] >> myTol[p] >> opp[p] >> oppTol[p] >> can[p])) return 0;
        Clock::time_point start = Clock::now();
        View v = makeView(mine, myTol, opp, oppTol, N - turn + 1);
        for (int p = 0; p < N; ++p) v.can[p] = can[p] != 0;   // trust the referee for our reach
        double budget = turn == 1 ? FIRST_TURN_BUDGET : TURN_BUDGET;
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
