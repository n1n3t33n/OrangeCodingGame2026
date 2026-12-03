# v9 — Valeur plafonnée de l'avance (non retenue)

**Idée :** une avance de quelques unités protège une planète, parce qu'elle sert d'appui à la
propagation. Au-delà, c'est du gaspillage.

**Changement par rapport à la v5 :** chaque unité d'avance vaut `MARGIN_VALUE`, jusqu'à
`MARGIN_CAP` unités.

## Résultats
Contre le top 4, sur les graines 11, 22, 33, 44 et 55 :

| Variante | `MARGIN_VALUE` | `MARGIN_CAP` | Victoires | Écart moyen |
|---|---|---|---|---|
| **v9a (ce fichier)** | 0,12 | 3 | 3/20 | −15,5 |
| v9b | 0,25 | 3 | 2/20 | −23,4 |
| v9c | 0,12 | 5 | 2/20 | −19,4 |

Plus l'avance vaut cher, plus le résultat se dégrade : le bot entasse des unités au lieu de
conquérir. La version n'a pas été soumise.
