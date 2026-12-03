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
| **v13g (40 ms) contre v13a** | **36** | **+3,9 ± 2,1** | **19 / 10** |

- **v13a :** soumise à 13:55 (41901073). Classement final entre 224e et 235e sur 566, après 76
  combats et aucune disqualification.
- **v13h :** soumise à 14:31:18 (41902540), avec l'accord de l'utilisateur. Elle gagne 28–14
  contre le n° 230 en test.
