# v10 — Diagnostic des écrasements (0–40) et contre-stratégie

## Données
v5d (version qui écrit `G`/`S` sur stderr) contre #1 Insomniacc, Ronhy, dembouz11, graines 11
(40 planètes) et 33 (38 planètes), rejouées avec `tools/referee.py` (6 parties).

| Adversaire | g11 | g33 |
|---|---|---|
| Insomniacc | 13–26 | 7–28 |
| Ronhy | **0–40** | 3–34 |
| dembouz11 | **0–40** | 1–36 |

## Mécanisme : on perd la guerre des unités (attrition), pas la course aux planètes
1. **Score serré jusqu'au tour 5–10** (Ronhy g11 : 16–15 au tour 5, 13–18 au tour 10), mais le
   stock d'unités décroche : 26–28 (t5), 29–47 (t10), 30–86 (t20), 15–132 (t30). Même revenu
   (5/tour), mais notre stock stagne.
2. **Attrition subie : 132–183 unités par partie pour nous, 31–66 pour eux** (≈ tout notre revenu).
3. **Où meurent nos unités** (pertes par attrition selon la planète) :
   planètes **adverses** où nous avons laissé des unités 52–81 (eux 1–19), neutres 17–29
   (eux 4–10), nos planètes encerclées 43–84 (eux 21–44).
   ⇒ 45–60 % de nos pertes = unités garées sur des planètes que nous ne tenons pas.
4. **Attaques** (assignation ou propagation touchant une planète adverse), 6 parties :
   - nous : 341 attaques, **20 % de prises**, 35 % seulement dans un voisinage où nous ne sommes
     pas minoritaires, 153 viennent de propagations « frontière » qui arrosent l'ennemi d'une unité ;
   - eux : 253 attaques, **57 % de prises**, 68 % dans un voisinage favorable (bal ≥ 0),
     souvent 2–3 unités sur nos planètes à 1 unité d'avance.
   - Nos échecs : surtout « trop court » (jamais majoritaires ce tour, 10–23 par partie = sièges
     sur plusieurs tours) et « pris puis reperdu par l'attrition » (3–15) ; la défense adverse
     simultanée n'explique que 3–14 échecs.
5. **Pourquoi la v5 fait ça** : la projection d'attrition sur 5 tours compte comme « à nous »
   une planète adverse dont nous dominons le voisinage (l'adversaire est censé fondre), et
   l'opportunité du tour suivant récompense le fait de « s'approcher » d'une prise. Les bons
   joueurs ne laissent pas fondre : ils retournent le voisinage, et nos unités de siège fondent.
6. **Propagations** : eux depuis l'intérieur (1,5–1,9 voisins non possédés), nous depuis la
   frontière (3,0–4,2) ; leurs unités atterrissent sur leurs planètes (renfort, hors attrition).
7. **Tolérance : pas en cause** (mi-partie : 3,0–4,0 en moyenne sur nos planètes contre
   3,0–3,8 chez eux ; ≤ 1 de nos planètes à 0).
8. (Coordination) Encerclement / manque de neutrales libres : traité par la v11 (Voronoï).

## Contre-stratégie v10 (dans `evaluate`, recherche inchangée)
- `PESSIMISTIC_PROJECTION` : la projection d'attrition ne peut qu'aggraver le bilan
  (`proj = min(proj, possesseur après le tour)`) : plus de crédit pour les sièges ; l'érosion
  de nos planètes reste comptée.
- `STRANDED_VALUE = 0,25` : pénalité par unité (jusqu'à l'horizon) laissée sur une planète que
  nous ne tenons pas et dont le voisinage est dominé par l'adversaire.
- `SAFE_UNIT_VALUE = 0,08` : valeur des unités hors de portée de l'attrition (les nôtres où
  bal ≥ 0, et symétriquement les siennes) → propagations intérieures, stock d'unités.
- `SHORT_VALUE = 0,2` : pénalité par unité (max 5) laissée sur une planète contestée que nous ne
  tenons pas après le tour (égalité ou minorité) → n'attaquer que si la prise est immédiate,
  plus de propagations qui arrosent l'ennemi d'unités isolées.
  (Versions : v10a = projection + pénalité 0,10 ; v10b = projection seule ; v10d = v10a avec
  0,25 + unités sûres ; **v10 = v10e = v10d + `SHORT_VALUE`**.)

## Résultats
- Local (arène, contre v5) : 20 cartes graine 1 (variante sans pénalité d'unités sûres) 49 % ;
  v10 : 30 cartes graine 500 **69 %**, 40 cartes graine 900 53 %.
- Temps : max 18,6 ms/tour, médiane 10,6 ms (cartes de 78–80 planètes, le max de l'arène ;
  la recherche est bornée par `TURN_BUDGET` = 18 ms, donc indépendante de la taille).
- Effet mesuré en ligne contre #1 (g11/g33) : attrition subie 150–166 → 111–114,
  stock au tour 30 : 38–48 → 57–70 unités. Mais toujours 131 attaques à 16 % de réussite :
  le défaut de ciblage n'est que partiellement corrigé.
- En ligne (top 4, graines 11/22/33/44/55, 20 parties ; adversaires qui resoumettent pendant les
  séries, bruit ≈ ±3 d'écart moyen) :
  - v10a (projection pessimiste + pénalité 0,10) : 0/20, −16,6 ; v5 témoin : 2/20, −18,6.
  - v10b (projection pessimiste seule) : 1/20, −17,2.
  - v10 (=v10d) : 1/20, −18,1 (la victoire = adversaire en erreur) ; v5 témoin : 2/20, −18,6.
  - v10d, série appariée (lancées en même temps, mêmes adversaires : Insomniacc, nb777,
    GAMINGZIYAD, ALLtheBEAST)** : v10 **1/20, −17,5** ; v5 **2/20, −16,9**.
    v10d par adversaire (écart cumulé sur 5 graines) : Insomniacc −86 vs −90, nb777 −84 vs −67,
    GAMINGZIYAD −52 vs −53, ALLtheBEAST −128 vs −127.
    → v10d : pas d'amélioration mesurable. Elle saigne moins (−25 % d'attrition contre #1),
    mais ne prend pas plus de planètes : il faut aussi des attaques qui prennent (d'où v10e).
  - **v10e (= v10 finale)** : voir « Série finale » ci-dessous.
- **Série finale v10 (= v10e) vs v5 témoin**, lancées à la suite, mêmes adversaires
  (Insomniacc, kukuna, M.Dyco, nb777) : v10 **2/20, −12,4** (une victoire = adversaire en
  erreur) ; v5 **0/20, −19,2**. Écart cumulé par adversaire : Insomniacc −55 vs −80, kukuna −72 vs
  −76, M.Dyco −63 vs −130, nb777 −58 vs −98 : mieux contre les quatre. Graine 55 toujours 4–19.
- Temps v10 : max 18,3 ms/tour, médiane 9,9 ms (cartes de 78–80 planètes, le maximum de l'arène) ;
  `-Wall -Wextra` sans avertissement.
- `SHORT_VALUE` (v10e) : 42 % contre v10d en local (30 cartes), mais 71 % contre v5 (20 cartes)
  et meilleur en ligne (ci-dessous) → retenu.
- La graine 55 (poche à une sortie) reste perdue 4–19 avec toutes les versions.

## Pistes
- Ciblage des attaques : n'attaquer que si la prise est immédiate ET le voisinage non hostile
  (filtre de coups plutôt que poids) ; interdire les propagations dont la moitié des unités
  tombe sur des planètes adverses non prises.
- Modèle adverse : les meilleurs renforcent (1,7× plus que nous) ; le glouton v4 ne le fait pas.

## Soumission
- **12:28 UTC : v10e soumise (41897873).** Banc d’essai sur tout le classement (rangs 1 à 400, graines 11/33/55/922626866) : **13/32, écart −5,6**. La graine 55 est gagnée 14–9 contre les rangs 10 à 250. La grande carte (84 planètes) reste perdue (−38 en moyenne), sauf contre le rang 400.
