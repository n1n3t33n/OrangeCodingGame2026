# ODC Champions 2026 — Qualifications (CodinGame)

Bot pour le concours [ODC Champions 2026 Qualifications](https://www.codingame.com/contests/odc-2026-qualifications-moj684) : Python 3 jusqu'à la v4, puis C++.

**Résultat final (3 décembre 2026, 15:00 UTC) : 257e sur 570**, avec la squad Vanguard. Le meilleur
classement de la journée a été le 114e rang, à 11:30. Le détail est dans [`v13/NOTES.md`](v13/NOTES.md) et
[`analyse/RAPPORT.md`](analyse/RAPPORT.md).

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
| v7 | [`v7/`](v7/) | Économie d'unités (non retenue) |
| v8 | [`v8/`](v8/) | Menaces « tout sur une planète » dans le modèle adverse (non retenue) |
| v9 | [`v9/`](v9/) | Valeur plafonnée de l'avance sur une planète (non retenue) |
| v10 | [`v10/`](v10/) | Fin des attaques ratées qui saignent nos unités (soumise à 12:28, remplacée à 12:40 sur une comparaison de rangs faussée par la hausse du niveau, voir le rapport) |
| v11 | [`v11/`](v11/) | Territoire de Voronoï (non retenue) |
| v13 | [`v13/`](v13/) | Bot de la squad + discipline d'attaque de la v10 (v13a, +7,7 ± 2,6 planètes par partie, 224e à 235e sur 566), puis 40 ms par tour et 10 ms au dernier tour (v13h, +4,5 ± 1,9). v13h soumise à 14:31, 242e à 246e sur 567. v13i (+ 18 candidats) soumise à 14:42. Soumission finale de la squad (v13i accélérée) : **257e sur 570** |

Outils (simulateur, arène, banc d'essai en ligne, analyse de partie et des combats d'arène) : [`tools/`](tools/).

**Rapport d'analyse des défaites et solution proposée : [`analyse/RAPPORT.md`](analyse/RAPPORT.md).**
