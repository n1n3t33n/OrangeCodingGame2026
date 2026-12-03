# ODC Champions 2026 — Qualifications (CodinGame)

Bot Python 3 pour le concours [ODC Champions 2026 Qualifications](https://www.codingame.com/contests/odc-2026-qualifications-moj684).

## Le jeu
Graphe de planètes : chaque tour, placer 5 unités sur des planètes accessibles, et éventuellement
« propager » (sacrifier 5 unités d'une planète pour en donner 1 à chaque voisine).
Le joueur qui contrôle le plus de planètes après N tours gagne.

## Fichiers
- `bot.py` — le bot soumis (un seul fichier, exigence de CodinGame).

## Stratégie (v1)
Recherche gloutonne : pour chaque plan candidat (placements + propagation éventuelle), le tour est
simulé (placement → propagation → attrition), puis évalué (planètes contrôlées, planètes exposées,
tolérance restante). Budget de temps < 40 ms par tour.
