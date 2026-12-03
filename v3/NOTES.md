# v3 — Prédiction du coup adverse + menaces de propagation

- Le coup adverse est prédit d'abord (même planificateur glouton, vu de son côté, 35 % du budget),
  puis notre coup est choisi contre ce coup prédit (mélange 60 % prédit / 40 % passif).
- Menaces et opportunités incluent les propagations (gratuites si la source a déjà 5 unités).

## Résultats
- Arène locale : v3 vs v2 = 42 % (les bots locaux se ressemblent trop pour départager).
- En ligne contre le top 3 (graines 11/22/33) : 0/9, écart moyen −20,0 (v2 : −26,4).

## Port C++ (`bot.cpp`)
- Même algorithme et mêmes constantes que `bot.py`. Compilation : `g++ -std=c++17 -O2 -Wall bot.cpp` (0 avertissement).
- Arène locale C++ vs Python : 9V 7N 4D (62 %). Sans limite de temps, décisions identiques au Python sur 194 tours ; le C++ explore plus dans les 30 ms.
