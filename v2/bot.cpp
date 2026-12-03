// ODC Champions 2026 - planet control bot, v2 (C++ port of v2/bot.py).
//
// Single file because CodinGame accepts one source file.
// Same algorithm as the Python v2:
// - a tie (including 0-0) makes a planet neutral;
// - greedy placement of the 5 units + a few spread plans, each scored by simulating the
//   turn (our assignment + spread, opponent passive, attrition) and evaluating the result;
// - evaluation = ownership after the turn
//   - what the opponent can really take next turn with its 5 units (greedy knapsack)
//   + our own cheap captures next turn.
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
constexpr int CANDIDATE_COUNT = 14;         // planets examined by the greedy unit placement
constexpr int SPREAD_SOURCES = 5;
constexpr double THREAT_FACTOR = 0.8;       // share of the opponent's best next-turn gain
constexpr double OPPORTUNITY_FACTOR = 0.35; // share of our best next-turn gain
constexpr double TOLERANCE_VALUE = 0.03;
constexpr double DEGREE_WEIGHT = 0.05;
constexpr double UNIT_VALUE = 0.02;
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

inline int ownerOf(int m, int o) { return m > o ? ME : (o > m ? OPP : NOBODY); }

void computeOwners(const int* mine, const int* opp, int* owner) {
    for (int p = 0; p < N; ++p) owner[p] = ownerOf(mine[p], opp[p]);
}

// ------------------------------------------------------------- turn simulation
struct After {
    int mine[MAXP], opp[MAXP], owner[MAXP], myTol[MAXP];
};

// Our assignment + spread (opponent passive), then attrition.
void simulate(const Game& g, const Action& act, After& r) {
    int mine[MAXP], owner[MAXP];
    copy(g.mine, g.mine + N, mine);
    copy(g.myTol, g.myTol + N, r.myTol);
    for (int p = 0; p < N; ++p)
        if (act.assign[p]) { mine[p] += act.assign[p]; r.myTol[p]--; }
    if (act.spread >= 0 && mine[act.spread] >= SPREAD_COST) {
        mine[act.spread] -= SPREAD_COST;
        for (int q : adj[act.spread]) mine[q]++;
    }
    computeOwners(mine, g.opp, owner);
    for (int p = 0; p < N; ++p) {
        int bal = 0;
        for (int q : adj[p]) bal += owner[q];
        r.mine[p] = mine[p] - (bal < 0 && mine[p] > 0 ? 1 : 0);
        r.opp[p] = g.opp[p] - (bal > 0 && g.opp[p] > 0 ? 1 : 0);
    }
    computeOwners(r.mine, r.opp, r.owner);
}

// ------------------------------------------------------------------ evaluation
struct Item { int cost; double value; };

// Greedy knapsack: best value per unit first.
double bestGain(vector<Item>& items, int budget = UNITS_PER_TURN) {
    stable_sort(items.begin(), items.end(), [](const Item& a, const Item& b) {
        return a.value / a.cost > b.value / b.cost;
    });
    double total = 0;
    for (const Item& it : items) {
        if (it.cost <= budget) {
            budget -= it.cost;
            total += it.value;
            if (budget == 0) break;
        }
    }
    return total;
}

double evaluate(const Game& g, const After& a) {
    static vector<Item> oppItems, myItems;
    oppItems.clear();
    myItems.clear();
    bool lastTurn = g.turnsLeft <= 1;
    double score = 0;
    for (int p = 0; p < N; ++p) {
        double w = weight[p];
        score += a.owner[p] * w + UNIT_VALUE * (a.mine[p] - a.opp[p]) + TOLERANCE_VALUE * a.myTol[p];
        if (lastTurn) continue;
        int diff = a.mine[p] - a.opp[p];
        bool nbMe = false, nbOpp = false;
        for (int q : adj[p]) {
            if (a.owner[q] == ME) nbMe = true;
            else if (a.owner[q] == OPP) nbOpp = true;
        }
        // What the opponent can take next turn.
        if (g.oppTol[p] > 0 && (a.opp[p] > 0 || nbOpp) && diff >= 0) {
            if (diff == 0) oppItems.push_back({1, w});           // neutral -> theirs
            else {
                oppItems.push_back({diff + 1, 2 * w});            // ours -> theirs
                oppItems.push_back({diff, w});                    // ours -> neutral
            }
        }
        // What we can take next turn.
        if (a.myTol[p] > 0 && (a.mine[p] > 0 || nbMe) && diff <= 0) {
            if (diff == 0) myItems.push_back({1, w});
            else myItems.push_back({1 - diff, 2 * w});
        }
    }
    if (!lastTurn) {
        score -= THREAT_FACTOR * bestGain(oppItems);
        score += OPPORTUNITY_FACTOR * bestGain(myItems);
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
    int diff = g.mine[p] - g.opp[p];
    if (diff > UNITS_PER_TURN) return 0.1 * w;
    if (diff >= 0) return w * (diff <= 1 ? 3.0 : 1.5);
    return w * (-diff < UNITS_PER_TURN ? 2.5 : 0.3);
}

Action greedyAssign(const Game& g, const vector<int>& cands, Action act,
                    Clock::time_point start, double deadline) {
    int placed = act.placed();
    while (placed < UNITS_PER_TURN) {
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

    Action base = greedyAssign(g, targets, Action(), start, deadline);
    Action best = base;
    double bestScore = planScore(g, base);

    vector<int> sources;
    for (int p = 0; p < N; ++p)
        if (g.mine[p] + (g.can[p] ? UNITS_PER_TURN : 0) >= SPREAD_COST) sources.push_back(p);
    auto srcKey = [&](int p) {
        int notMine = 0;
        for (int q : adj[p]) if (g.owner[q] != ME) notMine++;
        return notMine - 0.1 * g.mine[p];
    };
    stable_sort(sources.begin(), sources.end(), [&](int a, int b) { return srcKey(a) > srcKey(b); });
    for (size_t i = 0; i < sources.size() && (int)i < SPREAD_SOURCES; ++i) {
        if (elapsed(start) > deadline) break;
        int s = sources[i];
        if (g.mine[s] + base.assign[s] >= SPREAD_COST) {
            Action a = base;
            a.spread = s;
            double sc = planScore(g, a);
            if (sc > bestScore) { bestScore = sc; best = a; }
        }
        int need = max(0, SPREAD_COST - g.mine[s]);
        if (need && g.can[s]) {
            Action seed;
            seed.assign[s] = need;
            seed.spread = s;
            Action a = greedyAssign(g, targets, seed, start, deadline);
            double sc = planScore(g, a);
            if (sc > bestScore) { bestScore = sc; best = a; }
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

    for (int turn = 1;; ++turn) {
        Game g;
        int can[MAXP];
        for (int p = 0; p < N; ++p)
            if (!(cin >> g.mine[p] >> g.myTol[p] >> g.opp[p] >> g.oppTol[p] >> can[p])) return 0;
        Clock::time_point start = Clock::now();
        for (int p = 0; p < N; ++p) g.can[p] = can[p] != 0;
        computeOwners(g.mine, g.opp, g.owner);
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
