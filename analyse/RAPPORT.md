# Rapport d'analyse — pourquoi on ne gagne pas (3 décembre 2026, 12:15 UTC)

## Données analysées
- **185 combats d'arène** de 4 soumissions de l'équipe : v5d (41894914, 52 combats) et trois bots
  C++ d'un coéquipier (41895282, 41894638, 41893453). Outil : `tools/battles.py`.
- **10 pires défaites rejouées tour par tour** : la carte est reconstruite à partir de la graine
  du combat, puis les coups des deux joueurs sont rejoués dans `tools/referee.py`, qui a été
  vérifié sur de vraies parties sans aucun écart.
- **Bancs d'essai en ligne appairés** : chaque bot joue au même moment contre les mêmes adversaires,
  sur les mêmes graines.

## Constat 1 : on perd les grandes cartes, même contre des joueurs faibles
| Taille de carte | v5d en arène | Coéquipier (41895282) en arène |
|---|---|---|
| 16–29 planètes | 8/10 victoires, +10,1 | 14/20, +11,4 |
| 30–49 planètes | 20/36, +4,3 | 32/49, +5,3 |
| 70–90 planètes | **0/4, −41,5** | 2/3, +27,0 |

Sur la carte de 84 planètes du banc d'essai (graine 922626866), la v5d perd **−54, −22, −54, −28, −38**
contre les joueurs classés n°1 à n°100, et **−2 contre le n°150**.
Ce ne sont pas des dépassements de temps : les 84 tours sont bien joués.

## Constat 2 : le mécanisme est l'enfermement
On compte, pour chaque camp, les planètes neutres situées juste à côté de son territoire.

| Défaite | Taille | Tour 5 (nous / lui) | Tour 10 (nous / lui) | Score final |
|---|---|---|---|---|
| v5d | 84 | 4 / 3 | **1 / 1** | 14–70 |
| v5d | 84 | 4 / 6 | **0 / 13** | 14–70 |
| v5d | 84 | 4 / 3 | **0 / 6** | 24–60 |
| coéquipier | 59 | 1 / 6 | **0 / 7** | 6–52 |
| coéquipier | 61 | 1 / 5 | **0 / 10** | 14–47 |
| coéquipier | 63 | 0 / 2 | **1 / 11** | 17–46 |
| coéquipier | 45 | 1 / 4 | **1 / 9** | 10–35 |

**Dans 7 des 10 pires défaites, au tour 10, il ne nous reste plus que 0 ou 1 planète libre à
prendre, contre 6 à 13 pour l'adversaire.** Il prend alors 3 à 5 planètes neutres par tour,
pendant que nous nous usons contre lui sur le front.

Partie de 84 planètes perdue 14–70 :
- **Unités perdues par usure au tour 19 :** 49 pour nous, 20 pour lui.
- **Planètes de l'adversaire :** il passe de 28 au tour 13 à 64 au tour 31. Nous restons bloqués
  entre 16 et 20 planètes.

Les 3 autres défaites ont lieu sur des cartes de 36 et 40 planètes. Là, l'espace est partagé, mais
**notre front s'effondre ensuite** : par exemple de 17–21 à 7–32 entre les tours 10 et 20.

## Constat 3 : le n°1 consolide au lieu de s'étendre (graine 11, 40 planètes)
| | Nous | n°1 |
|---|---|---|
| Prises de planètes neutres | 36 | 16 |
| Renforts de ses propres planètes | 18 | 35 |
| Propagations | 11 | 26 |
| Planètes non possédées autour de la source de propagation | 3,6 | 1,3 |
| Unités en fin de partie | 76 | 168 |

Le n°1 propage depuis l'intérieur de son territoire : cela renforce +1 sur ses planètes sans
coûter de tolérance. Nous menions 20–15 au tour 7, puis notre territoire, trop mince, s'est
effondré.

## Constat 4 : la carte 55 (23 planètes, une seule sortie) est perdue d'une unité au tour 3
Au tour 2, la v5d rend la sortie neutre (6–6). Au tour 3, elle met 4 unités dessus au lieu de 5
et perd la sortie d'une unité. L'adversaire prend ensuite la planète derrière, la tolérance de la
sortie s'épuise, et nous restons enfermés jusqu'à la fin.

## Pourquoi la structure du bot produit ça
Les bots de l'équipe (v5d et ceux du coéquipier, eux aussi dérivés de la v5) partagent tous la
même évaluation :
1. **Elle ne voit qu'un tour plus loin** : possession actuelle, usure projetée et menace du tour
   suivant. Elle ne mesure jamais l'espace qu'on pourra encore atteindre. Fermer l'accès à une
   région vide ne vaut rien à ses yeux, se le faire fermer ne coûte rien.
2. **La recherche se limite aux cibles proches et disputées** : `quickPriority` favorise les
   planètes à égalité ou presque. Le bot se bat donc là où l'adversaire est déjà présent.
3. **Les unités valent la même chose où qu'elles soient** : la valeur d'une unité est linéaire
   et uniforme. Rien n'encourage à consolider un territoire fragile.
4. **On a réglé les coefficients en jouant contre nous-mêmes** (820 parties). Les gains obtenus
   ne se retrouvent pas contre les vrais joueurs, parce que le bot prédit l'adversaire avec ses
   propres coefficients.

## Ce qui a été essayé sans gain mesurable en ligne
- Valeur des unités après usure (v7).
- Menaces « l'adversaire mise tout » sur les sorties (v8).
- Valeur de sécurité plafonnée (v9).
- Réglage automatique des coefficients (v6).
- Réécriture externe de la v5 (mêmes réglages défensifs que la v5c).
- Terme de Voronoï de poids 0,5 (v11b) : 9/36, −17,4, contre 8/36, −13,9 pour la v5d au même
  moment.

## Conclusion et solution proposée
La défaite se décide **entre le tour 3 et le tour 10, à l'échelle de la carte**, alors que notre
bot décide **à l'échelle d'un tour et des planètes voisines**. Un terme ajouté à l'évaluation ne
suffit pas, comme le montre l'essai Voronoï à 0,5. Le bot a besoin d'un **plan d'ouverture
stratégique**, qui guide la recherche tour par tour :

1. **Au premier tour (1 s disponible), calculer un plan de conquête.**
   - Par un parcours en largeur depuis les deux points de départ, trouver les planètes
     « portes » : les points d'articulation et les planètes à égale distance des deux camps, qui
     donnent accès aux grandes régions vides.
   - Les trier selon la taille de la région qu'elles ouvrent et leur distance.
2. **Pendant les 10 à 15 premiers tours, viser ces portes en priorité.**
   - Les intégrer aux cibles de la recherche, ce qui corrige le point 2.
   - Leur donner un gros bonus tant que la région derrière est vide.
3. **Région déjà acquise (Voronoï positif, aucun ennemi à côté) :** ne plus la défendre. Remplir
   avec une unité par planète et passer à la suivante.
4. **Ensuite, consolider** : propager depuis l'intérieur, comme le n°1, quand le front est
   menacé.
5. **Juger uniquement en ligne**, avec des bancs d'essai appairés sur tout le classement
   (`online.py --ranks 1 10 30 60 100 150`), en incluant au moins une grande carte.

## Décision de soumission
Les deux sources de mesure se contredisent :
- **Banc d'essai appairé, rangs 1 à 150 :** la v5d fait mieux (8/36, −13,9) que le dernier bot
  du coéquipier (2/36, −19,3).
- **Arène réelle :** le bot du coéquipier (41895282) gagne **82 %** de ses combats contre les
  joueurs classés au-delà du 400e rang, la v5d seulement **52 %**. Ces joueurs sont les plus
  nombreux. Il est **114e sur 524**.

Le bot du coéquipier **reste donc soumis**. Le banc d'essai doit aussi inclure des adversaires
classés au-delà du 200e rang, parce que c'est contre eux que se joue la majorité des matchs du
classement.

## Mise à jour, 12:40 UTC : la v10e ne tient pas en arène
- **Ce que disait le banc d'essai** (rangs 1 à 400, un seul adversaire par palier) :
  v10e **13/32, −5,6** ; bot du coéquipier **8/32, −12,9**. La v10e a été soumise à 12:28.
- **Ce que dit l'arène réelle** (67 combats) : la v10e est **244e sur 552**, contre **114e** pour
  le bot du coéquipier (41895282).
  - Rangs 201 à 400 : 49 % de victoires pour la v10e, contre 89 % pour le bot du coéquipier.
  - Cartes de 70 à 90 planètes : 0/6 pour la v10e, contre 2/3.
- **Décision :** le bot du coéquipier est resoumis tel quel à 12:40 (41898303).
- **Leçon :** le classement se joue surtout contre le milieu du tableau, autour des rangs 200
  à 400. Un banc d'essai doit donc compter **plusieurs adversaires de ces rangs** et au moins
  une grande carte. Il doit aussi comparer le candidat au bot soumis, au même moment.

## Mise à jour, 14:20 UTC : la v13a et ce que le classement mesure vraiment
### Correction : le plateau a monté pendant la journée
Comparer des rangs obtenus à des heures différentes est trompeur :

| Bot | Heure du classement | Rang final |
|---|---|---|
| squad2 | 11:30 | 114e / 524 |
| v10e | 12:40 | 244e / 552 |
| v8 du coéquipier | 13:49 | 265e à 272e / 560 |
| **v13a** | **14:07** | **232e à 235e / 562** |

Or la v13a bat squad2 de **+7,7 ± 2,6 planètes par partie**, sur 56 parties appairées, rejouées au
même moment contre les mêmes adversaires. Le 114e rang de squad2 reflétait donc un plateau plus
faible à 11:30. Il ne prouvait pas que squad2 était meilleur. La conclusion de 12:40 sur la v10e
mélangeait les deux effets.

**Règle retenue :** seule une comparaison appairée, faite au même moment, départage deux bots.

### v13a = bot squad2 + 6 lignes de la v10 dans `evaluate`, soumise à 13:55
- `PESSIMISTIC_PROJECTION` : la projection d'usure ne peut que dégrader une planète.
- `STRANDED_VALUE = 0.25` : pénalité par unité laissée sur une planète qu'on ne tient pas et que
  l'adversaire domine.
- `SHORT_VALUE = 0.2` : pénalité par unité laissée sur une planète disputée qu'on ne prend pas.
- `SAFE_UNIT_VALUE = 0.08` : valeur des unités hors de portée de l'usure.

Pourquoi la v8 du coéquipier recule : son `ATTRITION_PRESSURE` **récompense** les planètes qui
« basculeront par usure », donc les sièges. C'est l'inverse de cette correction.

### Variantes testées contre la v13a (parties appairées, rangs 50 à 430)
| Variante | Gain par partie | Verdict |
|---|---|---|
| v13c : + territoire de Voronoï (0,3) | −1,5 ± 2,7 | rejetée |
| v13d : discipline renforcée (0,35 / 0,3) | −2,6 ± 3,1 | rejetée |
| v13e : 10 sources de propagation | −1,8 ± 3,3 | rejetée |
| v13f : anticipation à 2 tours à chaque tour sur les cartes de 30 planètes ou moins | −1,7 ± 1,7 (16 parties) | non concluante |

Les réglages ne font plus bouger le résultat.

### Où la v13a perd en arène (75 combats)
- Cartes de 16 à 29 planètes : **73 %** de victoires.
- Cartes de 30 à 49 planètes : **53 %** de victoires. C'est là que se trouvent **19 de ses 27
  défaites**.
- Ces défaites sont des écrasements (4–43, 5–34, 7–28), souvent contre des équipes.

Les 6 pires défaites, rejouées dans le simulateur :

| Partie | Tour 6 : planètes, unités, cases libres | Tour 10 : planètes, unités, cases libres | Attaques réussies (nous / eux) |
|---|---|---|---|
| 47 planètes, 4–43 | 13–13, 28–28, 3–7 | 16–20, 33–45, **0–8** | 11/21, 16/39 |
| 40 planètes, 5–34 | 22–16, 30–31, 0–2 | 18–19, 34–46, 3–3 | 16/42, 23/42 |
| 51 planètes, 14–37 | 15–19, 28–24, **2–11** | 16–25, 35–40, 2–9 | 9/22, 8/20 |
| 36 planètes, 7–28 | 17–13, 23–25, 2–5 | 14–16, 28–41, 2–6 | 6/29, 16/30 |
| 41 planètes, 10–31 | 11–11, 20–30, 0–6 | 11–17, **26–51**, 1–8 | 3/11, 3/15 |
| 38 planètes, 9–27 | 19–14, 27–25, 2–3 | 18–19, 34–39, 0–1 | 15/23, 22/51 |

- **Les attaques ne sont plus le problème.** 41 % des nôtres réussissent, contre 45 % pour
  l'adversaire. La v5d n'en réussissait que 20 %.
- **Le décrochage se joue entre les tours 6 et 10.**
  - On perd encore **10 à 14 unités par usure** en 4 tours, alors que les unités étaient à égalité
    au tour 6.
  - L'adversaire garde **6 à 9 planètes libres** à prendre devant lui, contre 0 à 2 pour nous.

C'est exactement ce que voit une recherche sur 3 à 5 tours, et ce que la nôtre, limitée à un tour,
ne voit pas.

### Ce qu'il faudrait pour viser le top 50, puis le podium
Le classement ne bougera plus par des réglages. Il faut changer la façon de décider :
1. **Une recherche sur plusieurs tours à chaque tour.** Par exemple un MCTS découplé à coups
   simultanés, qui simule 3 à 5 tours dans les 50 ms, avec l'évaluation v13a aux feuilles. C'est
   la piste la plus prometteuse : nos défaites se décident sur des séquences de 3 à 10 tours,
   que la recherche actuelle, limitée à un tour, ne voit pas.
2. **Un plan d'ouverture pour toute la carte** : prendre les « portes » des régions vides
   avant le tour 10.
3. **Un modèle d'adversaire appris pendant la partie.** La reconstruction de son coup existe déjà ;
   il reste à s'en servir pour prédire sa prochaine attaque, pas seulement pour pondérer les
   scénarios.
4. **Un banc d'essai automatique appairé, qui tourne en continu**, contre 10 adversaires ou plus
   du milieu de tableau. Chaque idée y est validée en une dizaine de minutes, avant toute
   soumission.

### Mise à jour, 14:31 UTC : v13h soumise
**Découverte : toutes les disqualifications tombent au dernier tour.**
- Dans les 465 combats d'arène téléchargés, on compte 15 dépassements de temps, tous joueurs
  confondus. Les 15 ont lieu au **dernier tour**, aucun plus tôt.
- La v8 du coéquipier a perdu ainsi 3 parties à −1.
- En test, la v13a a été disqualifiée 2 fois en 27 parties.
- Localement, le dernier tour prend 33 ms comme les autres : notre code ne ralentit pas.
  C'est le temps réellement disponible qui diminue à ce tour-là.

**Parade :** au dernier tour, ne réfléchir que 10 ms (`LAST_TURN_BUDGET`). Le dernier coup se
calcule vite, alors qu'une disqualification coûte la partie entière.

**Plus de temps de réflexion :** 40 ms par tour au lieu de 33 (v13g).
- Gain mesuré : **+5,3 ± 2,7 planètes par partie** contre la v13a.
- Mesure : 27 parties appairées sur des cartes de 30 à 42 planètes, contre les rangs 70 à 380.
- La v13g fait mieux 17 fois et moins bien 8 fois. Elle n'a jamais été disqualifiée.
- Aucun dépassement de temps n'a été observé avant le dernier tour dans les combats d'arène, ce
  qui rend ce budget sûr.

**v13h = v13a + ces deux corrections** (3 lignes). Elle gagne 28–14 contre le n° 230 en test.
Soumise à 14:31:18 (41902540), avec l'accord de l'utilisateur.

### Mise à jour, 14:42 UTC : correction sur les disqualifications, puis v13i
**Correction : la parade du dernier tour ne marche pas.**
- La v13h a quand même été disqualifiée **2 fois sur 72 combats**, chaque fois au dernier tour,
  alors qu'elle n'y réfléchit que 10 ms.
- Sur les 547 combats en cache, on compte 17 disqualifications, soit 1,6 % des participations.
  Toutes tombent au dernier tour. Elles se répartissent entre la première place (9) et la seconde
  (8).
- Elles viennent donc du moteur de jeu, pas du temps de réponse des bots : on ne peut pas les
  éviter de notre côté.

**Classement final de la v13h :** 242e à 246e sur 567 (score 24,56 à 24,79). La v13a était entre
224e et 235e. Taux de victoires en arène : 60 % pour la v13h (43 sur 72), contre 57 % pour la v13a (43 sur 75). Le test appairé, lui, donne
la v13g devant de **+4,5 ± 1,9 planètes par partie** sur 40 parties.

**v13i = v13h + 18 candidats au lieu de 12** (`GREEDY_CANDIDATES`).
- C'est le meilleur signal du bilan du coéquipier : 10 victoires contre 6 sur 23 confrontations
  autour des rangs 45 à 55.
- La soumission 41897394, qui utilisait ce réglage, a atteint le 154e rang.
- Temps vérifié localement sur 80 planètes : 344 ms au premier tour, 40,5 ms au plus ensuite.
- Soumise à 14:42:32 (41903026), sur demande directe de l'utilisateur.

### Plan détaillé de la recherche sur plusieurs tours (point 1)
**En termes simples :** aujourd'hui, le bot choisit le meilleur coup *pour ce tour*, en imaginant
quelques réponses de l'adversaire. La nouvelle version jouerait mentalement plusieurs tours de la
partie à l'avance, des milliers de fois, en essayant à chaque fois des coups différents pour les
deux camps. Elle garderait le coup qui mène le plus souvent à une bonne situation 3 à 5 tours plus
tard.

C'est comme aux échecs : un joueur qui ne regarde que le coup suivant prend la pièce offerte. Un
joueur qui regarde trois coups plus loin voit le piège.

**En termes techniques :** un MCTS découplé pour coups simultanés (*decoupled UCT*).
- **Coups candidats.** À chaque nœud, chaque camp dispose de K coups, avec K = 8 à 12 à la
  racine et 4 à 6 plus bas. Ils viennent de ce que le bot sait déjà produire : `greedyPlan`, les
  graines de `hillClimb`, le coup adverse reconstruit et la réponse adverse calculée.
- **Sélection.** Chaque camp choisit son coup indépendamment, par UCB1 sur ses propres
  statistiques. Le coup joint est appliqué avec le `simulate` existant, déjà vérifié sans écart
  contre les vraies parties.
- **Feuilles.** Pas de partie aléatoire jouée jusqu'au bout : à 3 à 5 tours de profondeur, on
  note la position avec l'`evaluate` de la v13a, normalisé entre 0 et 1.
- **Décision.** On joue le coup de la racine le plus visité.
- **Budget.** `simulate` et `evaluate` coûtent quelques microsecondes. En 33 ms, cela fait de 5 000
  à 20 000 descentes, assez pour 3 tours sur les cartes moyennes.
- **Validation.** Banc appairé contre la v13a, au moins 60 parties sur les cartes de 30 à 49
  planètes, où se trouvent 19 de nos 27 défaites d'arène. Soumettre seulement si le gain dépasse
  deux erreurs types.

**Ordre de travail conseillé** pour un prochain concours du même type :
1. Banc appairé automatique (fait : `tools/online.py`, `tools/battles.py`).
2. MCTS découplé à 2 tours.
3. Passage à 3 à 5 tours.
4. Plan d'ouverture des « portes ».
5. Réglage des poids, en dernier.

## Résultat final, 15:00 UTC
- **Soumission finale de la squad :** 41903615, faite à 14:56:35 par un coéquipier. C'est la v13i
  avec un moteur accéléré. Elle termine **257e sur 570**, avec un score de 28,68.
- **v13i** (v13h + 18 candidats), soumise à 14:42:32 :
  - 3 disqualifications pour dépassement de temps dans ses 20 premiers combats, **en cours de
    partie** (tours 5, 6 et 9) ;
  - **−2,1 ± 1,8 planètes par partie** contre la v13h, en test appairé sur 37 parties.
  - Le retour à la v13h a été proposé, mais pas fait.
- **Hausse du niveau, confirmée par le bilan du coéquipier :** le même code squad2, resoumis à
  12:40 (41898303), termine 218e sur 553. Il était 114e à 11:30.

## Leçons pour un prochain concours
1. **Ne juger que par des parties appairées, jouées au même moment.** Les rangs d'arène obtenus à
   des heures différentes ne se comparent pas, et un même rang varie d'environ 25 places d'un
   classement à l'autre.
2. **Toute modification qui ajoute du calcul se teste sur les serveurs de CodinGame, au temps
   maximal.** Une mesure locale à 40 ms ne garantit rien sous 50 ms en arène.
3. **Garder une marge d'au moins 15 ms sous la limite**, et couper avec le minuteur toutes les
   boucles dont le coût dépend d'un paramètre, comme le nombre de candidats.
4. **Ne plus rien soumettre dans les 20 dernières minutes**, sauf une version déjà classée sans
   incident.
5. Les disqualifications au dernier tour, environ 1,6 % des parties pour tous les joueurs,
   viennent du moteur de jeu. On ne peut pas les éviter.
6. Pour progresser vraiment : la recherche sur plusieurs tours décrite plus haut (MCTS découplé),
   validée par le banc appairé automatique.

