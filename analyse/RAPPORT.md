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
