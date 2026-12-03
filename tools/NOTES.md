# tools — simulateur local

- `referee.py` : réimplémentation des règles du jeu.
- `replay_check.py` : rejoue un vrai log CodinGame (bot qui écrit `G ...` / `S ...` sur stderr)
  et compare l'état prédit à l'état réel, case par case.
- `arena.py` : fait jouer deux bots en local sur des cartes symétriques aléatoires
  (`py -3 tools/arena.py v2/bot.py v1/bot.py --games 40`).

## Règles vérifiées sur les logs (0 écart sur 60 tours, 2 parties contre le top 2)
- Contrôle = majorité stricte d'unités ; **égalité (y compris 0–0) → planète neutre**.
- Les unités placées dans le tour comptent pour la propagation du même tour.
- Ordre : placements des deux joueurs → propagations → attrition (simultanée).
