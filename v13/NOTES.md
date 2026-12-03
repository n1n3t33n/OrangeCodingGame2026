# v13 — Bot de la squad + discipline d'attaque + gestion du temps

**Base :** le bot C++ de la squad (soumission 41895282, « squad2 »).

**Code :** [`bot.cpp`](bot.cpp) est la v13i, la dernière version soumise depuis ce dépôt. Les
autres variantes s'en déduisent :
- **v13h** : `GREEDY_CANDIDATES = 12`.
- **v13a** : en plus, `TURN_BUDGET = 0.033` et pas de `LAST_TURN_BUDGET`.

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
- **Résultat : pire que la v13h.**
  - Elle a été disqualifiée **3 fois dans ses 20 premiers combats d'arène**, aux tours 5, 6 et 9.
    Ces dépassements ont lieu en cours de partie : les 18 candidats ajoutent du calcul que le
    minuteur ne coupe pas, et sur les serveurs de CodinGame cela dépasse 50 ms. Localement, le
    maximum était de 40,5 ms.
  - En test appairé, elle fait **2,1 ± 1,8 planètes de moins par partie** que la v13h, sur 37
    parties (mieux 10 fois, moins bien 16 fois).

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
| v13i (18 candidats) contre v13h | 37 | −2,1 ± 1,8 | 10 / 16 |

- **v13a :** soumise à 13:55 (41901073). Classement final entre 224e et 235e sur 566, après 76
  combats et aucune disqualification.
- **v13h :** soumise à 14:31:18 (41902540), avec l'accord de l'utilisateur. Elle gagne 28–14
  contre le n° 230 en test.
  - **Classement terminé à 14:39 : 242e sur 567** (score 24,56), puis 246e à 14:41. 2
    disqualifications au dernier tour sur 72 combats, causées par le moteur de jeu.
  - Taux de victoires en arène : 60 % (43 sur 72), contre 57 % (43 sur 75) pour la v13a.
  - L'écart de rang avec la v13a reste dans le bruit du classement, qui repose sur 60 à 75
    combats seulement.
- **v13i :** soumise à 14:42:32 (41903026), sur demande directe de l'utilisateur. Le retour à la
  v13h, proposé dès que les disqualifications sont apparues, n'a pas été fait.

## Fin du concours, 15:00 UTC
- **Soumission finale de la squad :** 41903615, à 14:56:35, faite par un coéquipier. C'est la v13i
  avec un moteur accéléré : options d'optimisation du compilateur, voisinages stockés à plat,
  équilibres mis à jour pas à pas.
- **Classement final : 257e sur 570**, score 28,68.
- Meilleur classement de la journée : **squad2 (41895282), 114e à 121e**, à 11:30, sur un plateau
  plus faible qu'en fin de journée.
