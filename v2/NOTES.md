# v2 — Règle d'égalité corrigée + menace réaliste

- Égalité (y compris 0–0) → planète neutre (règle vérifiée sur les logs ; la v1 se trompait).
- Menace = ce que l'adversaire peut vraiment prendre au tour suivant avec 5 unités
  (sac à dos glouton : prises les moins chères d'abord), au lieu d'une pénalité partout.
- Bonus pour nos propres prises faciles au tour suivant.

## Résultats
- Arène locale : v2 vs v1 = 27V 14N 19D (57 %).
- En ligne contre le top 3 (graines 11/22/33) : 0/9, écart moyen −26,4 planètes (v1 : −30,7).
- Non soumise : progrès insuffisant face au haut du classement.

## Port C++ (`bot.cpp`)
- Même algorithme et mêmes constantes que `bot.py`. Compilation : `g++ -std=c++17 -O2 -Wall bot.cpp` (0 avertissement).
- Arène locale C++ vs Python : 3V 14N 3D (50 %). Sans limite de temps, décisions identiques au Python sur 194 tours.
