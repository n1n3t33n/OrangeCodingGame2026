# v7 — Économie d'unités (non retenue)

**Idée :** donner plus de valeur aux unités qu'on garde, pour arrêter de les perdre dans des
attaques ratées.

**Changement par rapport à la v5 :** `UNIT_VALUE`, la valeur de chaque unité dans l'évaluation,
passe de 0,02 à 0,15.

## Résultats
Banc en ligne contre le top 4, sur les graines 11, 22, 33, 44 et 55.

| `UNIT_VALUE` | Victoires | Écart moyen |
|---|---|---|
| 0,3 | 2/20 | −12,4 |
| **0,15 (ce fichier)** | 3/20 | −13,0 |

Aucun gain net mesurable, sur un banc trop bruité et limité au haut du classement. La version n'a
pas été soumise.

La vraie correction est venue avec la v10 : des pénalités ciblées sur les unités perdues d'avance,
plutôt qu'une valeur plus forte pour toutes les unités.
