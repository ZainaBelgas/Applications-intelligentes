# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 24/12/2026 · Équipe : Marwa elomari alaoui

## Ce que fait le modèle
Le modèle reçoit un relevé de capteurs d'une machine et rend une probabilité de panne, entre 0 et 1. Si elle atteint
le seuil, MaintAI lève une alerte ; c'est ensuite l'équipe de maintenance qui décide de vérifier ou d'arrêter la machine.
Le modèle est une régression logistique sur des variables standardisées (scikit-learn 1.8.0).

## Données
- Origine : données synthétiques, générées par `python -m maintai.dataset` (graine 42). Ce ne sont pas de vraies machines.
- Taille : 5 000 relevés, soit 4 000 pour l'entraînement et 1 000 pour le test, avec la même part de pannes dans les deux.
- Cible : `failure` (1 = panne), 13,6 % des relevés.

| Variable | Unité | Valeurs dans les données |
|---|---|---|
| `temperature_c` | °C | 23,5 à 94,5 |
| `vibration_mm_s` | mm/s | 0,02 à 22,23 |
| `load_pct` | % de la capacité nominale | 20 à 100 |
| `runtime_hours` | heures cumulées | 3 à 20 000 |

## Performances
Sur les 1 000 relevés de test (136 pannes), au seuil 0,15 :

| | MaintAI | « Jamais de panne » |
|---|---|---|
| Rappel | 0,875 | 0,000 |
| Précision | 0,500 | 0 (aucune alerte) |
| F1 | 0,636 | 0 |
| Exactitude | 0,864 | 0,864 |
| Coût pour 1 000 relevés | 348 500 DH | 1 360 000 DH |

Matrice de confusion : 119 pannes vues, 17 pannes ratées, 119 fausses alertes, 745 machines saines sans alerte.
Mesures sans seuil : AUC 0,944 et average precision 0,76. L'exactitude est la même pour les deux méthodes :
elle ne suffit pas pour juger ce modèle.

## Seuil d'alerte
Seuil utilisé : 0,15

Il a été choisi par le coût (ADR 009) : 10 000 DH pour une panne ratée, 1 500 DH pour une fausse alerte. C'est le moins
cher des 19 seuils essayés, de 0,05 à 0,95 : 348 500 DH pour 1 000 relevés, contre 433 000 DH au seuil 0,3.
En contrepartie, une alerte sur deux est fausse.

## Ce qui compte pour le modèle
| Variable | Coefficient (effet d'un écart-type sur le logit) | Permutation (baisse de l'average precision) |
|---|---|---|
| `vibration_mm_s` | 2,164 | 0,519 |
| `temperature_c` | 1,370 | 0,171 |
| `load_pct` | 1,248 | 0,162 |
| `runtime_hours` | 0,718 | 0,055 |

Les deux méthodes donnent le même ordre. Pour une alerte précise, `POST /v1/explain` montre ce que chaque variable ajoute
ou enlève au logit. Cela explique le calcul du modèle, pas la cause physique de la panne.

## Limites
- Données synthétiques : les performances sur de vraies machines sont inconnues.
- Quatre variables seulement : ni le type de machine, ni l'historique des pannes, ni la date du dernier entretien.
- Un relevé est jugé seul : le modèle ne voit pas une vibration qui augmente depuis plusieurs jours.
- Hors des plages du tableau ci-dessus (l'API accepte jusqu'à 150 °C ou 100 000 h), la prédiction n'est pas fiable.
- 17 pannes sur 136 passent sans alerte : l'absence d'alerte ne prouve pas que la machine est saine.
- Le seuil a été choisi et mesuré sur le même jeu de test : le résultat affiché peut être un peu optimiste.

## Usage prévu
- Prévu : aider l'atelier à choisir les machines à vérifier en premier, avec une décision humaine.
- À ne pas faire : arrêter une machine automatiquement, remplacer les contrôles de sécurité ou l'entretien prévu,
  évaluer le travail d'un technicien, ou utiliser le modèle sur de vraies machines sans le réentraîner et le mesurer.
