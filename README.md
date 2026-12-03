# ODC Champions 2026 — Qualifications (CodinGame)

Bot Python 3 pour le concours [ODC Champions 2026 Qualifications](https://www.codingame.com/contests/odc-2026-qualifications-moj684).

## Le jeu
Graphe de planètes : chaque tour, placer 5 unités sur des planètes accessibles, et éventuellement
« propager » (sacrifier 5 unités d'une planète pour en donner 1 à chaque voisine).
Le joueur qui contrôle le plus de planètes après N tours gagne.

## Organisation
Chaque étape vit dans son propre dossier, avec son bot (un seul fichier, exigence de CodinGame)
et un `NOTES.md` (stratégie, tests, résultats) :

| Étape | Dossier | Résumé |
|---|---|---|
| v1 | [`v1/`](v1/) | Recherche gloutonne avec simulation du tour |
| v2 | [`v2/`](v2/) | Règle d'égalité corrigée, menace réaliste (5 unités adverses) |
| v3 | [`v3/`](v3/) | Prédiction du coup adverse, menaces de propagation |
| v4 | [`v4/`](v4/) | Projection de l'attrition (territoire compact) |
| v5 | [`v5/`](v5/) | Recherche robuste (C++), anticipation à 2 tours au premier tour |
| v6 | [`v6/`](v6/) | Réglage automatique des coefficients (aucun gain) |
| v10 | [`v10/`](v10/) | Fin des attaques ratées qui saignent nos unités (soumise à 12:28, remplacée à 12:40 sur une comparaison de rangs faussée par la hausse du niveau, voir le rapport) |
| v13 | [`v13/`](v13/) | Bot de la squad + discipline d'attaque de la v10 (v13a, +7,7 ± 2,6 planètes par partie, 224e à 235e sur 566), puis 40 ms par tour et 10 ms au dernier tour (v13h, +4,5 ± 1,9). v13h soumise à 14:31, 242e à 246e sur 567. **v13i (+ 18 candidats) soumise à 14:42 (finale)** |

Outils (simulateur, arène, banc d'essai en ligne, analyse de partie et des combats d'arène) : [`tools/`](tools/).

**Rapport d'analyse des défaites et solution proposée : [`analyse/RAPPORT.md`](analyse/RAPPORT.md).**
