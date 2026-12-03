# v1 — Greedy turn simulation

- Soumise le 2026-12-03 (submission 41888679).
- Chaque tour : quelques plans candidats (placement glouton des 5 unités, propagation éventuelle),
  simulation du tour (placement → propagation → attrition) avec un adversaire passif, puis évaluation
  (planètes contrôlées, planètes exposées, tolérance restante).
- Tests : 17–3 et 39–0 contre le bot par défaut ; tour le plus lent 7,5 ms (limite 50 ms).
- Limite connue : l'adversaire est supposé passif pendant le tour simulé.
