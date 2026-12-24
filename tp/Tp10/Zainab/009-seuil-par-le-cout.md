# ADR 009 : le seuil d'alerte choisi par le coût

Date : 24/12/2026 · Auteurs : Zainab BELGAS, Chaimaa EZZERAG

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Jusqu'ici, MaintAI alertait à partir d'une
probabilité de 0,3, un seuil choisi « à l'œil » dans MLflow (ADR 004). Or les deux erreurs du modèle n'ont
pas le même prix : une panne ratée coûte 10 000 DH (arrêt de la ligne, réparation en urgence), une fausse
alerte coûte 1 500 DH (une inspection pour rien). Il faut un seuil qui tienne compte de ces deux coûts.

## Options étudiées
Mesures de `python -m maintai.evaluation` sur le jeu de test : 1 000 relevés, dont 136 pannes.
Coût = pannes ratées × 10 000 DH + fausses alertes × 1 500 DH.

| Option | Seuil | Alertes | dont fausses | Pannes ratées | Rappel | Précision | F1 | Coût (DH) |
|---|---|---|---|---|---|---|---|---|
| 1. Le seuil actuel | 0,30 | 164 | 62 | 34 | 0,750 | 0,622 | 0,680 | 433 000 |
| 2. Le meilleur F1 | 0,35 | 151 | 53 | 38 | 0,721 | 0,649 | 0,683 | 459 500 |
| 3. Le moins cher | 0,15 | 238 | 119 | 17 | 0,875 | 0,500 | 0,636 | 348 500 |

1. Seuil 0,30 : rien à changer et peu d'alertes, mais une panne sur quatre passe encore (34 sur 136).
2. Seuil 0,35, le meilleur F1 : le meilleur équilibre entre rappel et précision, mais c'est l'option la plus
   chère des trois. Le F1 compte une panne ratée comme une fausse alerte, alors qu'elle coûte 6,7 fois plus.
3. Seuil 0,15, le moins cher : deux fois moins de pannes ratées (17 au lieu de 34), au prix de 74 alertes
   de plus pour 1 000 relevés, dont une sur deux est fausse.

Le seuil théorique, coût d'une fausse alerte / (coût d'une fausse alerte + coût d'une panne ratée)
= 1 500 / 11 500 = 0,130, confirme la mesure : 0,15 est le point le plus proche sur la grille de 0,05 en 0,05.

## Décision
Seuil d'alerte à 0,15 (option 3), mis par défaut dans `maintai/config.py` (`MAINTAI_THRESHOLD`).
C'est le seuil le moins cher avec les coûts de l'atelier : 348 500 DH pour 1 000 relevés, soit 84 500 DH
de moins (−19,5 %) que le seuil 0,30 et 111 000 DH de moins que le seuil du meilleur F1.

## Conséquences
- Pour l'atelier : 238 alertes pour 1 000 relevés au lieu de 164 (+45 %), donc plus d'inspections, et une
  alerte sur deux est fausse (précision 0,500). En échange, 17 pannes ratées au lieu de 34 (rappel 0,875).
- Il reste 17 pannes non signalées pour 1 000 relevés : le modèle ne remplace pas la maintenance planifiée.
- L'exactitude tombe à 0,864, autant que la méthode « jamais de panne » : ce n'est pas la mesure qui
  compte ici. Sans aucune alerte, les 136 pannes coûteraient 1 360 000 DH.
- La CI vérifie désormais ce niveau (`tests/test_comportement.py` : rappel ≥ 0,85 et précision ≥ 0,45).
- À surveiller : si trop de fausses alertes font que les techniciens n'y croient plus, ou si les coûts
  changent, relancer `python -m maintai.evaluation --cout-panne … --cout-alerte …` et réviser cet ADR.
  Le seuil ne vaut que pour ces deux coûts, estimés, et pour ce jeu de test.
