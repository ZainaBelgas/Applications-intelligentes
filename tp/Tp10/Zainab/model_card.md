# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 24/12/2026 · Équipe : Zainab BELGAS, Chaimaa EZZERAG

## Ce que fait le modèle
Le modèle reçoit un relevé de quatre capteurs d'une machine et rend une probabilité de panne entre 0 et 1,
ainsi qu'une alerte quand cette probabilité atteint le seuil. C'est une régression logistique sur des
variables standardisées (scikit-learn 1.8.0 : `StandardScaler` puis `LogisticRegression`, C = 1,0).
Le modèle ne décide rien : c'est le chef d'équipe qui choisit d'inspecter ou non la machine signalée.

## Données
Données synthétiques, générées par `python -m maintai.dataset` (graine 42) : 5 000 relevés, aucune mesure
réelle d'atelier. Quatre variables :

| Variable | Ce que c'est | Unité | Plage dans les données |
|---|---|---|---|
| `temperature_c` | température du moteur | °C | 23,5 à 94,5 |
| `vibration_mm_s` | vitesse de vibration | mm/s | 0,02 à 22,23 |
| `load_pct` | charge, en part de la capacité nominale | % | 20 à 100 |
| `runtime_hours` | heures de fonctionnement cumulées | h | 0 à 20 000 |

Cible : `failure` (1 = panne), 678 pannes sur 5 000 relevés, soit 13,6 %. Découpage stratifié 80 / 20 :
4 000 relevés pour l'entraînement, 1 000 pour le test (136 pannes).

## Performances
Sur le jeu de test (1 000 relevés), au seuil 0,15 :

| | Rappel | Précision | F1 | Exactitude |
|---|---|---|---|---|
| MaintAI au seuil 0,15 | 0,875 | 0,500 | 0,636 | 0,864 |
| Méthode « jamais de panne » | 0,000 | 0,000 | 0,000 | 0,864 |

Matrice de confusion : 119 pannes vues, 17 pannes ratées, 119 fausses alertes, 745 machines saines sans alerte.
L'exactitude est la même que celle de la méthode « jamais de panne » : elle ne dit rien ici, puisque la
panne est rare. Mesures sans seuil : AUC 0,944 et précision moyenne (AP) 0,760.

## Seuil d'alerte
Seuil utilisé : 0,15

Il est choisi par le coût (ADR 009, `docs/adr/009-seuil-par-le-cout.md`) : une panne ratée coûte 10 000 DH,
une fausse alerte 1 500 DH. Parmi les seuils de 0,05 à 0,95, 0,15 est le moins cher : 348 500 DH pour
1 000 relevés, contre 433 000 DH au seuil 0,30 et 459 500 DH au seuil du meilleur F1 (0,35).
Le seuil théorique, 1 500 / 11 500 = 0,130, donne le même ordre de grandeur. Ce seuil amène 238 alertes
pour 1 000 relevés, dont une sur deux est fausse.

## Ce qui compte pour le modèle
Les coefficients (effet d'un écart-type sur le logit) et l'importance par permutation (baisse de la
précision moyenne quand on mélange la variable) donnent le même ordre :

| Variable | Coefficient | Permutation |
|---|---|---|
| `vibration_mm_s` | 2,164 | 0,519 |
| `temperature_c` | 1,370 | 0,171 |
| `load_pct` | 1,248 | 0,162 |
| `runtime_hours` | 0,718 | 0,055 |

Pour une alerte donnée, `POST /v1/explain` rend la probabilité, la base (le logit d'un relevé moyen,
−3,728) et la contribution de chaque variable au logit, de la plus forte à la plus faible. Base + somme
des contributions = logit, et la probabilité est celle de `/v1/predict`. Ces contributions décrivent le
calcul du modèle, pas la cause physique de la panne.

## Limites
- Les données sont synthétiques : les performances ci-dessus ne valent pas pour un atelier réel tant que
  le modèle n'a pas été réentraîné et mesuré sur de vrais relevés.
- Quatre variables seulement. Le type de machine, son âge, sa dernière maintenance, la pression, le
  courant ou le bruit n'existent pas pour le modèle : deux machines différentes avec le même relevé
  reçoivent la même probabilité.
- Hors des plages d'entraînement (par exemple plus de 95 °C ou plus de 20 000 h), le modèle extrapole une
  droite sur le logit, sans garantie. L'API accepte des valeurs plus larges que ces plages.
- Le modèle est linéaire : il ne voit pas les interactions (une vibration forte seulement quand la machine
  est chaude, par exemple).
- Au seuil 0,15, une alerte sur deux est fausse, et 12,5 % des pannes ne sont pas signalées.
- Le seuil dépend de deux coûts estimés (10 000 DH et 1 500 DH) : s'ils changent, le seuil change.
- Un relevé est jugé seul, sans historique : une dérive lente d'une machine n'est pas vue.

## Usage prévu
Aider le chef d'équipe à choisir quelles machines inspecter en priorité, et lui montrer pourquoi une
machine est signalée. Le modèle ne doit pas servir à arrêter une machine automatiquement, à remplacer la
maintenance planifiée ou les consignes de sécurité, ni à juger le travail d'un opérateur. Il ne doit pas
être utilisé sur d'autres machines ou d'autres capteurs sans nouvel entraînement et nouvelle mesure.
