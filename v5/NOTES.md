# v5 — Recherche robuste (C++)

`bot.cpp` = version courante = `bot_checkpoint.cpp` (checkpoint v5d).

## Approche
Même évaluation que la v4 (possession + projection d'attrition sur 5 tours + menace/opportunité
du tour suivant), mais le choix du coup devient une vraie recherche :

1. **Modèle adverse à plusieurs coups** : adversaire passif, coup glouton prédit (planificateur v4
   vu de son côté), puis jusqu'à 3 **meilleures réponses** successives à notre meilleur coup
   courant (jeu fictif sur un petit ensemble de coups).
2. **Score robuste** d'un coup : moyenne pondérée de ses scores contre chaque coup adverse,
   mélangée au pire cas (`WORST_CASE_WEIGHT`).
3. **Graines** : plans gloutons (contre la prédiction, contre un adversaire passif) et leurs
   variantes avec propagation.
4. **Recherche locale à voisinages variables** (amélioration au premier gain), depuis les
   3 meilleures graines distinctes, sur toutes les planètes atteignables :
   déplacer une unité → déplacer une pile entière → changer la planète de propagation
   (en y rapatriant les unités nécessaires, « macro-coup »).
5. **Ouverture (tour 1, budget 700 ms)** : anticipation à 2 tours. Pour les 8 meilleurs coups,
   plus tous les coups « 5 unités sur une planète » (avec ou sans propagation), et pour chaque coup
   adverse modélisé : jeu matriciel du tour 2 (10 × 10 coups par camp, avec les macros
   « charger puis propager »). Corrige le piège de la graine 55.
6. **Graphe** : points d'articulation (Tarjan) calculés ; bonus de poids laissé à 0 (neutre).

## Paramètres
| Constante | Valeur | Rôle |
|---|---|---|
| `TURN_BUDGET` | 18 ms | budget par tour (1er tour : 700 ms) |
| `RESPONSE_START_LIMIT` | 0,5 | pas de nouvelle meilleure réponse après 50 % du budget |
| `MAX_RESPONSES` | 3 | meilleures réponses adverses ajoutées au modèle |
| `CLIMB_STARTS` | 3 | départs de la recherche locale |
| `PASSIVE / PREDICTION / RESPONSE_WEIGHT` | 0,30 / 0,45 / 0,25 | poids des coups adverses |
| `WORST_CASE_WEIGHT` | 0,25 | part du pire cas |
| `RESPONSE_CLIMB` | false | affiner les meilleures réponses adverses (gagnant en local, perdant en ligne) |
| `NEUTRAL_THREAT_SCALE` | 1,0 | 0,3–0,75 testés : moins bons |

## Résultats locaux (arène, cartes symétriques, 2 parties par carte)
- Recherche robuste + 1 voisinage vs v4 : 88 % (marge +11,9).
- + voisinages variables + multi-départ (v5) vs v4 : **98 % (193V 6N 1D, marge +25,1)**.
- Budget 20 ms ≈ 34 ms (54 %, marge +0,06) ; 10 ms : −2,7.
- v5c (pire cas 0,5, passif 0,15, réponses affinées) : 65 % contre v5b en local…
- v5d vs v5b : 51 % (20 ms) / 46 % (18 ms), dans le bruit.
- Rejeu graine 55 (adversaire scripté comme le n°2) : v5b perd la planète 8 (5–6) ;
  v5d charge la planète 5 au tour 1 puis 8×5 + propagation 5 → égalité 6–6, piège évité.
- Temps : 18–25 ms par tour sur 90 planètes (une partie à la fois), 1er tour ≤ 150 ms.
  Pics isolés à 45–59 ms observés uniquement quand la machine était chargée (même carte : 18 ms
  aux autres essais).
- Non retenu : rollout de profondeur 2 sur tous les tours (49 % / 40 %).

## Résultats en ligne (top 5, graines 11/22/33/44/55, 25 parties, mesurés par le lead)
- v4 : 0/25, −16,7.
- v5b : **5/25, −11,2** (soumise).
- v5c : 3/25, −16,2 → réglages auto-joués trop défensifs, abandonnés.
- v5d : benchmark à faire par le lead.

## Limites connues
- Les gains en auto-jeu ne se transfèrent pas toujours contre le top (cf. v5c).
- L'évaluation reste celle de la v4 (heuristique, sans territoire de Voronoï).
- L'anticipation à 2 tours n'existe qu'au tour 1 (budget 50 ms ensuite).
- Le modèle adverse est un glouton de type v4.

## Soumissions
- 10:14 UTC : v5b (41892250), remplacée à 10:20 par un bot C++ de l’équipe ; resoumise à 10:37 (41893362).
- **10:39 UTC : v5d (41893420)**, soumise car meilleure que v5b sur les mêmes 4 adversaires et graines : 1/20, écart −15,2 (v5b : 2/20, −18,8). La graine 55 reste perdue contre les vrais joueurs (4–19) malgré le correctif rejoué hors ligne.
