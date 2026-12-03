// ODC Champions 2026 - planet control bot, v1 (C++ port of v1/bot.py).
//
// Single file because CodinGame accepts one source file.
// Same algorithm as the Python v1 (historical stage, kept as is):
// - control persists until someone strictly outnumbers the other (tie keeps the owner);
// - greedy placement of the 5 units + a few spread plans, each scored by simulating the
//   turn (our assignment + spread, opponent passive, attrition) and evaluating the result;
// - evaluation = controlled planets, exposed planets, remaining tolerance.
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
constexpr int CANDIDATE_COUNT = 12;         // planets examined by the greedy unit placement
constexpr int SPREAD_SOURCES = 4;
constexpr double RISK_FACTOR = 0.45;        // penalty for an owned planet the opponent can flip
constexpr double OPPORTUNITY_FACTOR = 0.25; // bonus for an enemy planet we can flip next turn
constexpr double TOLERANCE_VALUE = 0.04;    // value of keeping one point of tolerance
constexpr double DEGREE_WEIGHT = 0.06;
constexpr double UNIT_VALUE = 0.01;         // tie-break: more units is slightly better
constexpr int ME = 1, OPP = -1, NOBODY = 0;

using Clock = chrono::steady_clock;

// ---------------------------------------------------------------------- graph
int N;
vector<int> adj[MAXP];
double weight[MAXP];

// ---------------------------------------------------------------------- state
struct Game {
    int mine[MAXP], opp[MAXP], myTol[MAXP], oppTol[MAXP], owner[MAXP];
    bool can[MAXP];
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

// Control persists until someone strictly outnumbers the other.
inline int keepOwner(int m, int o, int previous) { return m > o ? ME : (o > m ? OPP : previous); }

void updateOwners(int* owner, const int* mine, const int* opp) {
    for (int p = 0; p < N; ++p) owner[p] = keepOwner(mine[p], opp[p], owner[p]);
}

// ------------------------------------------------------------- turn simulation
struct After {
    int mine[MAXP], opp[MAXP], owner[MAXP], myTol[MAXP];
};

// Our assignment + spread (opponent passive), then attrition.
void simulate(const Game& g, const Action& act, After& r) {
    int mine[MAXP], owner[MAXP];
    copy(g.mine, g.mine + N, mine);
    copy(g.owner, g.owner + N, owner);
    copy(g.myTol, g.myTol + N, r.myTol);
    const int* opp = g.opp;
    for (int p = 0; p < N; ++p) {
        if (!act.assign[p]) continue;
        mine[p] += act.assign[p];
        r.myTol[p]--;
        if (mine[p] > opp[p]) owner[p] = ME;
    }
    int s = act.spread;
    if (s >= 0 && mine[s] >= SPREAD_COST) {
        mine[s] -= SPREAD_COST;
        owner[s] = keepOwner(mine[s], opp[s], owner[s]);
        for (int q : adj[s]) {
            mine[q]++;
            owner[q] = keepOwner(mine[q], opp[q], owner[q]);
        }
    }
    for (int p = 0; p < N; ++p) {
        int mc = 0, oc = 0;
        for (int q : adj[p]) {
            if (owner[q] == ME) mc++;
            else if (owner[q] == OPP) oc++;
        }
        r.mine[p] = mine[p];
        r.opp[p] = opp[p];
        if (oc > mc && mine[p] > 0) r.mine[p]--;
        else if (mc > oc && opp[p] > 0) r.opp[p]--;
    }
    copy(owner, owner + N, r.owner);
    updateOwners(r.owner, r.mine, r.opp);
}

// ------------------------------------------------------------------ evaluation
double evaluate(const Game& g, const After& a) {
    bool lastTurn = g.turnsLeft <= 1;
    double score = 0;
    for (int p = 0; p < N; ++p) {
        double w = weight[p];
        int own = a.owner[p];
        if (own == ME) {
            score += w;
            if (!lastTurn && g.oppTol[p] > 0) {
                bool oppReach = a.opp[p] > 0;
                if (!oppReach)
                    for (int q : adj[p]) if (a.owner[q] == OPP) { oppReach = true; break; }
                if (oppReach && a.mine[p] - a.opp[p] <= UNITS_PER_TURN) score -= RISK_FACTOR * w;
            }
        } else if (own == OPP) {
            score -= w;
            if (!lastTurn && a.myTol[p] > 0) {
                bool myReach = a.mine[p] > 0;
                if (!myReach)
                    for (int q : adj[p]) if (a.owner[q] == ME) { myReach = true; break; }
                if (myReach && a.opp[p] - a.mine[p] < UNITS_PER_TURN) score += OPPORTUNITY_FACTOR * w;
            }
        }
        score += UNIT_VALUE * (a.mine[p] - a.opp[p]);
        score += TOLERANCE_VALUE * a.myTol[p];
    }
    return score;
}

double planScore(const Game& g, const Action& act) {
    After a;
    simulate(g, act, a);
    return evaluate(g, a);
}

// -------------------------------------------------------------------- planning
double elapsed(Clock::time_point start) {
    return chrono::duration<double>(Clock::now() - start).count();
}

double quickPriority(const Game& g, int p) {
    double w = weight[p];
    if (g.owner[p] == ME) return w * (g.mine[p] - g.opp[p] <= UNITS_PER_TURN ? 2.0 : 0.2);
    if (g.opp[p] - g.mine[p] < UNITS_PER_TURN) return w * 3.0;
    return w * 0.5;
}

Action greedyAssign(const Game& g, const vector<int>& cands, Action act,
                    Clock::time_point start, double deadline) {
    int placed = act.placed();
    while (placed < UNITS_PER_TURN && elapsed(start) < deadline) {
        int bestP = -1;
        double bestS = 0;
        for (int p : cands) {
            if (bestP >= 0 && elapsed(start) > deadline) break;
            act.assign[p]++;
            double s = planScore(g, act);
            act.assign[p]--;
            if (bestP < 0 || s > bestS) { bestP = p; bestS = s; }
        }
        if (bestP < 0) break;
        act.assign[bestP]++;
        placed++;
    }
    return act;
}

Action chooseAction(const Game& g, Clock::time_point start, double deadline) {
    vector<int> targets;
    for (int p = 0; p < N; ++p) if (g.can[p]) targets.push_back(p);
    if (targets.empty()) return Action();
    stable_sort(targets.begin(), targets.end(),
                [&](int a, int b) { return quickPriority(g, a) > quickPriority(g, b); });
    if ((int)targets.size() > CANDIDATE_COUNT) targets.resize(CANDIDATE_COUNT);

    // Plan A: no spread, greedy placement. Ties keep the earliest plan.
    Action base = greedyAssign(g, targets, Action(), start, deadline);
    Action best = base;
    double bestScore = planScore(g, base);

    // Plan B: spread from planets that would reach 5 units, filling them first.
    vector<int> sources;
    for (int p = 0; p < N; ++p)
        if (g.mine[p] + (g.can[p] ? UNITS_PER_TURN : 0) >= SPREAD_COST && adj[p].size() >= 2)
            sources.push_back(p);
    auto srcKey = [&](int p) {
        int notMine = 0;
        for (int q : adj[p]) if (g.owner[q] != ME) notMine++;
        return notMine;
    };
    stable_sort(sources.begin(), sources.end(), [&](int a, int b) { return srcKey(a) > srcKey(b); });
    for (size_t i = 0; i < sources.size() && (int)i < SPREAD_SOURCES; ++i) {
        if (elapsed(start) > deadline) break;
        int s = sources[i];
        Action seed;
        seed.assign[s] = max(0, SPREAD_COST - g.mine[s]);
        seed.spread = s;
        Action a = greedyAssign(g, targets, seed, start, deadline);
        double sc = planScore(g, a);
        if (sc > bestScore) { bestScore = sc; best = a; }
        // Also consider spreading after plan A's placement.
        if (g.mine[s] + base.assign[s] >= SPREAD_COST && elapsed(start) < deadline) {
            Action b = base;
            b.spread = s;
            double sb = planScore(g, b);
            if (sb > bestScore) { bestScore = sb; best = b; }
        }
    }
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
    for (int p = 0; p < N; ++p) weight[p] = 1.0 + DEGREE_WEIGHT * adj[p].size();
    int owner[MAXP];
    fill(owner, owner + MAXP, NOBODY);

    for (int turn = 1;; ++turn) {
        Game g;
        int can[MAXP];
        for (int p = 0; p < N; ++p)
            if (!(cin >> g.mine[p] >> g.myTol[p] >> g.opp[p] >> g.oppTol[p] >> can[p])) return 0;
        Clock::time_point start = Clock::now();
        updateOwners(owner, g.mine, g.opp);
        copy(owner, owner + N, g.owner);
        for (int p = 0; p < N; ++p) g.can[p] = can[p] != 0;
        g.turnsLeft = N - turn + 1;
        double budget = turn == 1 ? FIRST_TURN_BUDGET : TIME_BUDGET;
        Action act = chooseAction(g, start, budget);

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
