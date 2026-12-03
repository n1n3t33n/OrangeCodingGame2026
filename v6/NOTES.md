# v6 — Réglage des constantes par auto-jeu

But : garder l'algorithme existant et ne changer que ses constantes nommées, choisies par une
recherche systématique dans l'arène locale (`tools/referee.py`, cartes aléatoires à symétrie
centrale, chaque carte jouée deux fois en échangeant les sièges).

## Outil : `tune.py`
- Chaque jeu de paramètres est obtenu en remplaçant les `constexpr` du fichier de base, compilé
  (g++ -O2) dans `v6/.tune/` (cache par empreinte du source), puis joué avec
  `tools/arena.py` (`play_game`) dans un pool de processus.
- Commandes : `spsa` (SPSA, duel θ+ contre θ− sur les mêmes cartes), `vs` (candidats contre une
  référence, les deux sièges), `race` (élimination successive), `timing` (temps par tour sur des
  cartes de 90 planètes), `emit` (écrit le `.cpp` final, valeurs en `constexpr`).
- `TUNE_BASE=v4|v5` choisit le bot de base ; `TUNE_BUDGET` réduit le budget par tour pendant
  le réglage (le fichier émis garde le budget d'origine).
- Score d'un match : victoires/défaites + 0,5 × écart moyen de planètes / N (départage moins bruité).

## Phase 1 — base v4 (`v4/bot.cpp`)
- Espace : CANDIDATE_COUNT, SPREAD_SOURCES, PREDICTION_MIX, THREAT_FACTOR, OPPORTUNITY_FACTOR,
  TOLERANCE_VALUE, DEGREE_WEIGHT, UNIT_VALUE, HORIZON, PROJECTION_WEIGHT.
- Deux SPSA (≈ 45 itérations × 32 parties) : la largeur de recherche domine.
- Point de contrôle `bot_checkpoint.cpp` : CANDIDATE_COUNT 12→24, SPREAD_SOURCES 4→8, poids
  inchangés : **73 % contre v4** en local (40 cartes × 2 sièges, +24/−1 cartes), 14 ms max par
  tour sur 90 planètes.
- En ligne (25 parties contre le top 5, mesurées par l'équipe) : 0/25, écart −15,2 (v4 : −16,7) ;
  le bot de recherche v5 faisait 5/25, −11,2 → la suite du réglage porte sur v5.
- Note : les poids d'évaluation trouvés par SPSA sur v4 (menace 0,34, horizon 2…) ne se
  transfèrent pas à v5 (37,5 % contre v5).

## Phase 2 — base v5 (`v5/bot_checkpoint.cpp`, copié dans `v5_base.cpp`)
Version de base : le point de contrôle v5 tel que soumis (TURN_BUDGET 0,028 s,
RESPONSE_START_LIMIT 0,7). Référence de tous les matchs : ce fichier non modifié.

Espace : THREAT_FACTOR, OPPORTUNITY_FACTOR, TOLERANCE_VALUE, DEGREE_WEIGHT, UNIT_VALUE, HORIZON,
PROJECTION_WEIGHT, CUT_VERTEX_BONUS, NAIVE_MIX, PASSIVE_WEIGHT, PREDICTION_WEIGHT,
RESPONSE_WEIGHT, WORST_CASE_WEIGHT (les paramètres de temps/largeur ne sont pas réglés).

1. **Budget réduit (10 ms/tour)** pour aller vite : SPSA puis criblage « un paramètre à la
   fois » (2 valeurs par paramètre, 60 cartes × 2 sièges). Un mélange (DEGREE 0,12, HORIZON 3,
   NAIVE_MIX 0,8) donnait 65 % sur 100 cartes… mais **45 % au budget réel** : le réglage à
   budget réduit ne se transfère pas (la recherche v5 dépend du temps). Abandonné.
2. **Budget réel (28 ms)** — c'est rapide (≈ 4 parties/s avec 6 processus) :
   - contrôle v5 contre lui-même : 51,7 % (bruit ≈ ±5 % sur 120 parties) ;
   - criblage (60 cartes) : rien de net ; meilleurs écarts RESPONSE_WEIGHT 0,1 (57,5 %),
     DEGREE_WEIGHT 0,12 (56,7 %), WORST_CASE_WEIGHT 0,45 (56,7 %), PROJECTION_WEIGHT 1,0 (55,4 %),
     THREAT_FACTOR 1,1 (55 %) ; nettement pires : TOLERANCE_VALUE 0 (40 %), HORIZON 7 (45 %),
     UNIT_VALUE 0,05 (46 %), THREAT_FACTOR 0,5 (47 %). CUT_VERTEX_BONUS 0,1–0,3 : 48–52 % (neutre).
   - combinaisons sur 100 nouvelles cartes : toutes entre 49 % et 52,5 %.
   - validation de la meilleure combinaison (c3) : 52,0 % (100 cartes) et 52,7 % (150 cartes),
     mais avec `tools/arena.py` sur les cartes 1–80 : 38 %, 49 %, 43 % (même graines, résultats
     très différents : la recherche limitée par le temps rend chaque partie quasi aléatoire
     entre deux bots de force égale). **Total ≈ 50 % sur 820 parties.**

Conclusion : autour des valeurs v5 le paysage est plat ; l'arène locale ne distingue aucun
réglage de v5 (aucun ≥ 58 %, pas de point de contrôle v6b). L'auto-jeu favorise aussi les
poids identiques à ceux du modèle adverse interne de v5 (chaque bot prédit l'autre avec ses
propres poids), ce qui biaise vers les valeurs d'origine.

## Fichier final `bot.cpp`
Algorithme v5 (point de contrôle), budget d'origine (28 ms, 0,7 s au premier tour), valeurs :

| Constante | v5 | v6 |
|---|---|---|
| THREAT_FACTOR | 0,8 | 1,1 |
| DEGREE_WEIGHT | 0,05 | 0,12 |
| PROJECTION_WEIGHT | 0,7 | 1,0 |
| RESPONSE_WEIGHT | 0,25 | 0,1 |

- Compilation `-std=c++17 -O2 -Wall` : aucun avertissement.
- Temps sur cartes de 90 planètes (local) : 28,4 ms max par tour, moyenne 18 ms.
- Arène (`arena.py`, 40 cartes × 2) : **93 % contre v4** (70V 9N 1D) ; contre le point de
  contrôle v5 : ≈ 50 % (voir ci-dessus) → **pas d'amélioration démontrée** ; garder v5 soumis
  tant qu'un banc en ligne ne montre pas mieux que −11,2.
- Banc en ligne : non lancé ici (géré par le responsable de l'équipe).
