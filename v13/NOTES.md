# v13 — Bot de la squad + discipline d'attaque + gestion du temps

**Base :** le bot C++ de la squad (soumission 41895282, « squad2 »).

**Code :** non versionné ici, parce que la base est le travail d'un coéquipier. Une copie locale
de la version finale se trouve dans `v13/bot.cpp`, non suivie par git. À ajouter si la squad est
d'accord.

## Changements
### v13a : discipline d'attaque de la v10, ajoutée dans `evaluate`
```cpp
constexpr bool PESSIMISTIC_PROJECTION = true;   // l'usure projetée ne peut que dégrader une planète
constexpr double STRANDED_VALUE = 0.25;         // unités laissées sur une planète perdue d'avance
constexpr double SHORT_VALUE = 0.2;             // unités laissées sur une planète qu'on ne prend pas
constexpr double SAFE_UNIT_VALUE = 0.08;        // unités à l'abri de l'usure
```

### v13h : gestion du temps (3 lignes)
- `TURN_BUDGET = 0.040` au lieu de 0.033 : plus de recherche à chaque tour.
- `LAST_TURN_BUDGET = 0.010`. Les 15 dépassements de temps relevés dans 465 combats d'arène, tous
  joueurs confondus, ont tous eu lieu au dernier tour. Un bot disqualifié perd la partie (−1).
  - **Ça ne marche pas :** la v13h a quand même été disqualifiée 2 fois sur 72, au dernier tour,
    avec seulement 10 ms de réflexion.
  - Ces disqualifications (1,6 % des participations, tous joueurs) viennent du moteur de jeu. On
    ne peut pas les éviter de notre côté.

### v13i : 18 candidats au lieu de 12 (`GREEDY_CANDIDATES`)
- C'est le meilleur signal du bilan du coéquipier : 10 victoires contre 6 sur 23 confrontations.
- La soumission 41897394, avec ce réglage, avait atteint le 154e rang.

## Résultats
Toutes les mesures sont des **parties appairées** : même adversaire, même graine, jouées à la
suite par chaque bot.

| Comparaison | Parties | Gain par partie | Mieux / moins bien |
|---|---|---|---|
| v13a contre squad2 | 56 | +7,7 ± 2,6 | 34 / 19 |
| v13c (Voronoï 0,3) contre v13a | 29 | −1,5 ± 2,7 | 11 / 14 |
| v13d (discipline 0,35 / 0,3) contre v13a | 29 | −2,6 ± 3,1 | 13 / 14 |
| v13e (10 sources de propagation) contre v13a | 29 | −1,8 ± 3,3 | 14 / 13 |
| v13f (anticipation à 2 tours, petites cartes) contre v13a | 23 | −2,4 ± 1,4 | 7 / 9 |
| **v13g (40 ms) contre v13a** | **40** | **+4,5 ± 1,9** | **22 / 10** |

- **v13a :** soumise à 13:55 (41901073). Classement final entre 224e et 235e sur 566, après 76
  combats et aucune disqualification.
- **v13h :** soumise à 14:31:18 (41902540), avec l'accord de l'utilisateur. Elle gagne 28–14
  contre le n° 230 en test.
  - **Classement terminé à 14:39 : 242e sur 567** (score 24,56), puis 246e à 14:41. 2
    disqualifications au dernier tour sur 72 combats, causées par le moteur de jeu.
  - Taux de victoires en arène : 60 % (43 sur 72), contre 57 % (43 sur 75) pour la v13a.
  - L'écart de rang avec la v13a reste dans le bruit du classement, qui repose sur 60 à 75
    combats seulement.
- **v13i :** soumise à 14:42:32 (41903026), sur demande directe de l'utilisateur, pour la fin du
  concours à 15:00 UTC.
