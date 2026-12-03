# v8 — Menaces « tout sur une planète » (non retenue)

**Idée :** l'adversaire peut toujours mettre ses 5 unités sur une planète qu'il atteint, puis
propager depuis un voisin chargé. La propagation arrive après les affectations, donc c'est elle
qui décide. Le modèle d'adversaire ajoute cette réponse sur les 2 planètes disputées les plus
précieuses.

**Changement par rapport à la v5 :** `addAllInThreats`, avec `ALL_IN_PLANETS = 2` et
`ALL_IN_WEIGHT = 0.1`.

Cette v8 est la nôtre. Elle n'a rien à voir avec les soumissions « v8 » du coéquipier (41899198,
41900255).

## Résultats
Contre le top 4, sur les graines 11, 22, 33, 44 et 55 : **1/20, écart moyen −18,9**. C'est le moins
bon résultat de la série : le bot devient trop prudent. La version n'a pas été soumise.
