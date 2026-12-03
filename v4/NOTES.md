# v4 — Projection de l'attrition

- Diagnostic (tools/analyze.py, v3 vs n°2, graine 22) : on perdait 4 à 7 unités par tour par
  attrition contre ~1 pour l'adversaire → territoire trop éclaté.
- L'évaluation projette chaque planète HORIZON=5 tours en avant avec l'équilibre de voisinage
  actuel (une planète encerclée perd 1 unité/tour) ; poids 0,7 en plus de la possession actuelle.
  Effet : territoire compact, encerclement des planètes ennemies.

## Résultats
- En ligne contre le top 3 (graines 11/22/33) : 0/9, écart moyen **−13,2** (v3 : −20,0).
- Variante HORIZON=8 / poids 1,5 : 1/9 mais écart −19,7 → non retenue.
- Temps sur le serveur CodinGame : 12 ms max par tour (limite 50 ms).
- **Soumise** le 2026-12-03 à 09:23 UTC (submission 41889686), remplacée à 09:27 par un bot C++ de l’équipe.

## Port C++ (`bot.cpp`)
- Même algorithme et mêmes constantes que `bot.py`.
- Test CodinGame : 25–15 contre le bot par défaut (graine 11), **4,8 ms max par tour** (Python : 12 ms).
- Arène locale C++ vs Python : 53 % (3V 11N 2D) une partie à la fois → port fidèle ; 71 % avec 4 parties en parallèle, car le Python manque alors de temps et coupe sa recherche.
