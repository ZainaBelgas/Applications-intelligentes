# ADR 009 : choisir le seuil d'alerte par le coût

Date : 24/12/2026 · Auteurs : Amira Zahr

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Le seuil actuel, 0,3, a été choisi à l'œil (ADR 004).
Une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH : une panne ratée coûte environ 6,7 fois plus cher.

## Options étudiées
Mesures sur le jeu de test (1 000 relevés, dont 136 pannes), avec `python -m maintai.evaluation`.

| Option | Seuil | Alertes | Fausses alertes | Pannes ratées | Rappel | Précision | F1 | Coût (DH) |
|---|---|---|---|---|---|---|---|---|
| Seuil actuel | 0,30 | 164 | 62 | 34 | 0,750 | 0,622 | 0,680 | 433 000 |
| Meilleur F1 | 0,35 | 151 | 53 | 38 | 0,721 | 0,649 | 0,683 | 459 500 |
| Le moins cher | 0,15 | 238 | 119 | 17 | 0,875 | 0,500 | 0,636 | 348 500 |

1. Garder 0,3 : rien à changer, mais une panne sur quatre est ratée.
2. Meilleur F1 (0,35) : le meilleur équilibre entre rappel et précision, mais il compte les deux erreurs
   comme si elles coûtaient pareil. C'est la plus chère des trois options.
3. Le moins cher (0,15) : deux fois moins de pannes ratées, mais une alerte sur deux est fausse.

## Décision
Seuil par défaut : 0,15, parce que c'est le moins cher avec les coûts de l'atelier. Il est proche du seuil
théorique, 1 500 / (1 500 + 10 000) = 0,13.

## Conséquences
- Pour 1 000 relevés, 17 pannes ratées au lieu de 34, et 84 500 DH économisés par rapport au seuil 0,3.
- L'atelier reçoit 238 alertes au lieu de 164, dont 119 fausses : il faut prévoir le temps de les vérifier,
  sinon les équipes risquent de ne plus les regarder.
- Entre 0,10 et 0,20 le coût varie peu (348 500 à 364 000 DH) : le choix exact dans cette zone est peu critique.
- Le seuil a été choisi et mesuré sur le même jeu de test : le coût réel peut être un peu plus élevé.
- À recalculer si l'un des deux coûts change ou si le modèle est réentraîné sur d'autres données.
