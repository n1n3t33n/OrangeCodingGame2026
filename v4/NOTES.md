# v4 — Projection de l'attrition

- Diagnostic (tools/analyze.py, v3 vs n°2, graine 22) : on perdait 4 à 7 unités par tour par
  attrition contre ~1 pour l'adversaire → territoire trop éclaté.
- L'évaluation projette chaque planète HORIZON=5 tours en avant avec l'équilibre de voisinage
  actuel (une planète encerclée perd 1 unité/tour) ; poids 0,7 en plus de la possession actuelle.
  Effet : territoire compact, encerclement des planètes ennemies.

## Résultats
- En ligne contre le top 3 (graines 11/22/33) : 0/9, écart moyen **−13,2** (v3 : −20,0).
- Variante HORIZON=8 / poids 1,5 : 1/9 mais écart −19,7 → non retenue.
