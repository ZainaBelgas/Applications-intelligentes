# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 24/12/2026 · Équipe : Amira Zahr

## Ce que fait le modèle

À partir des capteurs d'une machine, MaintAI estime son risque de panne (une probabilité de 0 à 1) et déclenche
une alerte quand ce risque atteint le seuil. La décision de contrôler ou d'arrêter la machine reste à la
maintenance. Techniquement : une régression logistique sur variables standardisées (scikit-learn 1.8.0).

## Données

- Origine : relevés simulés avec `python -m maintai.dataset` (graine 42), donc aucune machine réelle.
- Taille : 5 000 relevés, partagés en 4 000 (entraînement) et 1 000 (test) par un découpage stratifié.
- Cible : `failure`, qui vaut 1 en cas de panne (13,6 % des cas).

| Variable | Unité | Minimum et maximum observés |
|---|---|---|
| temperature_c | °C | de 23,5 à 94,5 |
| vibration_mm_s | mm/s | de 0,02 à 22,23 |
| load_pct | % de la charge nominale | de 20 à 100 |
| runtime_hours | heures cumulées | de 3 à 20 000 |

## Performances

Mesures sur le jeu de test (136 pannes), comparées à une méthode qui n'alerte jamais.

| Mesure | MaintAI (seuil 0,15) | « Jamais de panne » |
|---|---|---|
| Rappel | 0,875 | 0,000 |
| Précision | 0,500 | 0 (pas d'alerte) |
| F1 | 0,636 | 0 |
| Exactitude | 0,864 | 0,864 |
| Coût pour 1 000 relevés | 348 500 DH | 1 360 000 DH |

Au seuil 0,15 : 119 pannes détectées, 17 manquées, 119 fausses alertes et 745 machines saines laissées tranquilles.
Indépendamment du seuil : AUC 0,944, average precision 0,76. L'exactitude, identique dans les deux colonnes,
ne permet pas de juger ce modèle.

## Seuil d'alerte

Seuil utilisé : 0,15

Ce choix repose sur le coût (ADR 009), avec 10 000 DH par panne manquée et 1 500 DH par fausse alerte. Parmi les
19 seuils testés (0,05 à 0,95), c'est le moins coûteux : 348 500 DH pour 1 000 relevés, alors que l'ancien seuil
de 0,3 donnait 433 000 DH. Le prix à payer : la moitié des alertes sont fausses.

## Ce qui compte pour le modèle

| Variable | Coefficient (par écart-type, sur le logit) | Importance par permutation |
|---|---|---|
| vibration_mm_s | 2,164 | 0,519 |
| temperature_c | 1,370 | 0,171 |
| load_pct | 1,248 | 0,162 |
| runtime_hours | 0,718 | 0,055 |

Le classement est identique avec les deux méthodes. Pour un relevé donné, `POST /v1/explain` détaille la part de
chaque variable dans le logit. Il s'agit d'expliquer le calcul, pas de trouver la cause mécanique d'une panne.

## Limites

- Entraîné sur des données simulées : on ignore ce qu'il vaut sur un vrai parc de machines.
- Il ne connaît ni le type de machine, ni ses anciennes pannes, ni son dernier entretien.
- Chaque relevé est traité isolément : une dégradation progressive sur plusieurs jours lui échappe.
- Hors des valeurs observées ci-dessus, la prédiction n'est pas fiable, même si l'API accepte le relevé.
- L'absence d'alerte ne garantit rien : 17 pannes sur 136 sont manquées.
- Le même jeu de test a servi à choisir et à évaluer le seuil, d'où un résultat peut-être optimiste.

## Usage prévu

- **Oui :** aider l'atelier à décider quelles machines contrôler d'abord, un humain gardant la décision.
- **Non :** arrêter automatiquement une machine, remplacer l'entretien prévu ou les contrôles de sécurité, noter
  un technicien, ou l'appliquer à de vraies machines sans nouvel entraînement ni nouvelle mesure.
