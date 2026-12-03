# v1 — Greedy turn simulation

- Soumise le 2026-12-03 (submission 41888679).
- Chaque tour : quelques plans candidats (placement glouton des 5 unités, propagation éventuelle),
  simulation du tour (placement → propagation → attrition) avec un adversaire passif, puis évaluation
  (planètes contrôlées, planètes exposées, tolérance restante).
- Tests : 17–3 et 39–0 contre le bot par défaut ; tour le plus lent 7,5 ms (limite 50 ms).
- Limite connue : l'adversaire est supposé passif pendant le tour simulé.

## Port C++ (`bot.cpp`)
- Même algorithme et mêmes constantes que `bot.py`. Compilation : `g++ -std=c++17 -O2 -Wall bot.cpp` (0 avertissement).
- Arène locale C++ vs Python : 5V 5N 10D (38 %) graines 1–10, puis 10V 0N 10D (50 %) graines 11–20. Sans limite de temps, décisions identiques au Python sur 220 tours ; les écarts viennent de la coupure de temps du Python.
