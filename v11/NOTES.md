# v11 — Territoire de Voronoï (non retenue)

**Idée :** une planète neutre qu'on atteint avant l'adversaire, en nombre d'arêtes, compte comme un
futur territoire. Le but : pousser le bot à occuper les grandes régions vides au lieu de se battre
au front.

**Changement par rapport à la v5 :**
- `distanceFrom` : parcours en largeur depuis toutes nos planètes à la fois.
- `voronoiTerritory` : compte les planètes neutres plus proches de chaque camp.
- `VORONOI_VALUE` : 0,4 dans ce fichier.

## Résultats
Banc large : rangs 1, 10, 60, 100, 150 et 278, sur les graines 11, 22, 33, 44 et 55, plus une carte
de 84 planètes (graine 922626866).

| Bot | `VORONOI_VALUE` | Victoires | Écart moyen |
|---|---|---|---|
| v5d (référence) | — | 8/36 | −13,9 |
| v11b | 0,5 | 9/36 | −17,4 |
| v11c | 0,8 | 6/36 | −13,4 |

La valeur 0,4 de ce fichier n'a pas été mesurée seule. Le même terme ajouté à la v13a (v13c, 0,3)
fait perdre 1,5 ± 2,7 planètes par partie en test appairé. La version n'a pas été soumise.
