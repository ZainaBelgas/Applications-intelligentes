# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** Zainab BELGAS et Chaimaa EZZERAG  ·  **Membres :** Zainab BELGAS, Chaimaa EZZERAG  ·  **Date :** 24/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
27 failed, 106 passed, 4 warnings in 18.62s
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Plus bas que 0,3. Une panne ratée coûte 10 000 DH, presque 7 fois plus qu'une fausse alerte (1 500 DH). Il vaut donc mieux accepter plusieurs fausses alertes pour éviter une seule panne ratée, et pour cela il faut alerter plus tôt, donc baisser le seuil. Nous nous attendons à un seuil entre 0,10 et 0,20.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    # Une alerte, c'est p >= seuil ; on range chaque relevé dans une des quatre cases.
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1          # alerte, et la panne a bien eu lieu
        elif alerte:
            fp += 1          # fausse alerte : la machine était saine
        elif y == 1:
            fn += 1          # panne ratée : aucune alerte
        else:
            vn += 1          # machine saine, pas d'alerte
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if (vp + fn) else 0.0          # la part des pannes que le modèle voit
    precision = vp / (vp + fp) if (vp + fp) else 0.0       # la part des alertes qui sont de vraies pannes
    f1 = 2 * rappel * precision / (rappel + precision) if (rappel + precision) else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    # Clé en tuple : d'abord le coût le plus bas ; à coût égal, -seuil fait gagner le seuil le plus haut.
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # Alerter vaut la peine quand p × cout_panne > (1 - p) × cout_alerte,
    # donc quand p > cout_alerte / (cout_alerte + cout_panne).
    return cout_alerte / (cout_alerte + cout_panne)
```

Sortie de `python -m maintai.evaluation` :

```
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 est la moyenne harmonique du rappel et de la précision : il compte une panne ratée et une fausse alerte comme si elles coûtaient pareil. Dans l'atelier, une panne ratée coûte 6,7 fois plus cher. Au seuil 0,35 (meilleur F1, 0,683), il y a peu de fausses alertes (53) mais 38 pannes ratées, soit 380 000 DH à elles seules, pour un total de 459 500 DH : c'est même plus cher que le seuil 0,30. Au seuil 0,15, on a 66 fausses alertes de plus (+99 000 DH) mais 21 pannes ratées de moins (−210 000 DH) : le total tombe à 348 500 DH, soit 111 000 DH de moins. Le seuil théorique, 1 500 / 11 500 = 0,130, va dans le même sens ; 0,15 est le point le plus proche sur la grille.

Notre prédiction était donc juste : le seuil le moins cher (0,15) est plus bas que 0,3.

## 3. Sprint 2 : expliquer le modèle

**Prédiction** (écrite avant d'exécuter, en lisant la règle de `maintai/dataset.py`). Ordre attendu, de la plus importante à la moins importante : vibration, température, charge, heures. La règle est `0,08 × (température − 60) + 0,6 × (vibration − 3) + 0,03 × (charge − 60) + 0,00008 × (heures − 10 000)`. Pour comparer, on multiplie chaque poids par l'écart-type de la variable : vibration 0,6 × 2,12 ≈ 1,27 (loi gamma(2 ; 1,5), écart-type 1,5 × √2) ; température 0,08 × 10 = 0,80 ; charge 0,03 × 23,1 ≈ 0,69 (uniforme de 20 à 100) ; heures 0,00008 × 5 774 ≈ 0,46 (uniforme de 0 à 20 000).

Sortie de `python -m maintai.explain` :

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

Oui, deux fois. Les coefficients donnent vibration (2,164), température (1,370), charge (1,248), heures (0,718) ; la permutation donne le même ordre : 0,519 ; 0,171 ; 0,162 ; 0,055. C'est aussi l'ordre de notre prédiction. Les rapports entre coefficients suivent même ceux de la règle : 2,164 / 1,370 = 1,58 pour 1,27 / 0,80 = 1,59. La permutation creuse davantage l'écart : mélanger la vibration fait perdre 0,519 de précision moyenne, trois fois plus que la température, alors que son coefficient n'est que 1,6 fois plus grand. Température et charge sont très proches dans les deux mesures.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    clf = model.named_steps["clf"]
    # coef_[0] suit l'ordre des colonnes vues à l'entraînement, c'est-à-dire FEATURES
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]
    # 1. le relevé standardisé par le scaler du modèle, colonnes dans l'ordre de FEATURES
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    # 2. la contribution d'une variable : son coefficient × sa valeur standardisée
    contrib = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    # 3. la base est le logit d'un relevé moyen (toutes les valeurs standardisées valent 0) : l'intercept
    base = float(clf.intercept_[0])
    logit = base + sum(contrib.values())
    probabilite = 1 / (1 + math.exp(-logit))
    # 4. de la contribution la plus forte à la plus faible, en valeur absolue
    triees = dict(sorted(contrib.items(), key=lambda kv: abs(kv[1]), reverse=True))
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in triees.items()},
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4),
    }


# maintai/api/main.py
@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    e = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(probabilite=e["probabilite"], base=e["base"], contributions=e["contributions"])
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain  {"temperature_c": 66.0, "vibration_mm_s": 5.4, "load_pct": 55.0, "runtime_hours": 4000}
{"probabilite":0.1822,"base":-3.728,"contributions":{"vibration_mm_s":2.417,"temperature_c":0.842,"runtime_hours":-0.746,"load_pct":-0.286}}
POST /v1/predict  (même relevé)
{"failure_probability":0.1822,"alert":true,"threshold":0.15,"model_version":"2026-12-24T11:12:34Z"}
```

Vérification à la main : −3,728 + 2,417 + 0,842 − 0,746 − 0,286 = −1,501, et 1 / (1 + e^1,501) = 0,182, la probabilité de `/v1/predict`.

Ce que nous dirions au chef d'équipe : « Cette machine est signalée surtout parce qu'elle vibre à 5,4 mm/s, bien au-dessus de la moyenne de 3, et qu'elle chauffe un peu (66 °C) ; elle est récente et peu chargée, ce qui fait baisser le risque, estimé à 18 % : ce n'est pas urgent, mais regardez d'abord du côté de la vibration. » Avec l'ancien seuil 0,30, cette machine n'aurait pas été signalée. Cette explication décrit le calcul du modèle, pas la cause physique.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    # Test de direction : on part de NORMAL et on n'augmente que `variable` ; la probabilité doit monter.
    use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    # Test d'invariance : le même relevé, avec ses champs dans l'ordre inverse, donne la même probabilité.
    inverse = dict(reversed(list(NORMAL.items())))
    assert list(inverse) != list(NORMAL)                  # l'ordre a bien changé
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    # 85 °C, 9 mm/s, 95 % de charge, 19 000 h : la probabilité doit atteindre le seuil d'alerte.
    usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py`, `test_monitoring.py` (9 tests) |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_tracking.py`, `test_evaluation.py`, `test_explain.py`, `test_comportement.py` (30 tests) |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_assistant_api.py`, `test_explain_api.py` (26 tests) |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_ui.py`, `test_cli.py` (8 tests) |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py` (41 tests) |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` (19 tests) |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui (5 passed).

Total : 9 + 30 + 26 + 8 + 41 + 19 = 133 tests. Dernière ligne de `python -m pytest` à la fin du TP :

```
133 passed, 4 warnings in 15.62s
```

Étapes intermédiaires : 17 failed, 116 passed à la fin du sprint 1 ; 10 failed, 123 passed à la fin du sprint 2.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

À COMPLÉTER après la fusion : `git tag v1.0.0` puis `git push --tags` ; lien : `https://ghcr.io/<compte>/maintai:v1.0.0`

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

L'ADR est dans `docs/adr/009-seuil-par-le-cout.md`. En résumé :

- **Coûts retenus :** une panne ratée 10 000 DH, une fausse alerte 1 500 DH.
- **Options :** 0,30 (seuil actuel, 433 000 DH), 0,35 (meilleur F1, 459 500 DH), 0,15 (le moins cher, 348 500 DH).
- **Seuil choisi :** 0,15, mis par défaut dans `maintai/config.py`. Le seuil théorique (0,130) le confirme.
- **Ce qu'il coûte :** 348 500 DH pour 1 000 relevés, soit 84 500 DH de moins (−19,5 %) qu'au seuil 0,30.
- **Ce qu'il change pour l'atelier :** 238 alertes pour 1 000 relevés au lieu de 164, dont une sur deux est fausse (119) ; 17 pannes encore ratées au lieu de 34 (rappel 0,875 au lieu de 0,750).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?

   Non. L'exactitude compte toutes les bonnes réponses, et 86,4 % des relevés sont des machines saines : dire « jamais de panne » suffit pour avoir 0,864, mais avec un rappel de 0, donc 136 pannes ratées et 1 360 000 DH pour 1 000 relevés. Au seuil 0,15, le modèle a la même exactitude mais voit 119 pannes sur 136 (rappel 0,875) et coûte 348 500 DH, presque quatre fois moins. Son exactitude est basse parce qu'on a choisi d'accepter 119 fausses alertes, qui coûtent peu. Les mesures sans seuil le confirment : AUC 0,944 et précision moyenne 0,760, contre 0,5 et 0,136 pour un modèle qui ne sait rien.

2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?

   Que 0,5 n'est le bon seuil que si les deux erreurs coûtent pareil. Ici, au seuil 0,5, le modèle rate 58 pannes sur 136 (rappel 0,574) pour seulement 28 fausses alertes : 58 × 10 000 + 28 × 1 500 = 622 000 DH pour 1 000 relevés. Au seuil 0,15 : 17 pannes ratées et 119 fausses alertes, soit 348 500 DH. Le seuil « du milieu » coûte 273 500 DH de plus, parce qu'il économise des inspections à 1 500 DH en laissant passer des pannes à 10 000 DH.

3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?

   Le calcul est exact parce que la régression logistique additionne sur le logit : logit = intercept + Σ coefficient × valeur standardisée. Chaque variable a une part fixe, indépendante des autres, et la base est l'intercept. Une forêt aléatoire n'a ni coefficients ni intercept : c'est une moyenne d'arbres faits de seuils. L'effet d'une variable y dépend de la valeur des autres (les interactions) et n'est pas proportionnel à sa valeur. Pour partager la prédiction, il faut alors les vraies valeurs SHAP : la moyenne de l'apport d'une variable sur toutes les combinaisons des autres (TreeSHAP), avec pour base la prédiction moyenne sur les données, ou une approximation comme LIME.

4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?

   Le code n'a pas changé de comportement, c'est le modèle appris qui a changé. Les tests unitaires vérifient des fonctions sur de petits exemples fixes ; les tests de comportement vérifient ce que le modèle a appris. Le plus probable : les données d'entraînement ont changé (nouvelle version, dérive, moins de pannes, une colonne dans une autre unité), ou un réglage (C, le type de modèle, le seuil). Par exemple le rappel passe sous 0,85 au seuil choisi, ou un coefficient change de signe et plus de vibration fait baisser le risque. Il faut alors comparer les données et les métriques des deux runs dans MLflow avant de livrer, et ne pas baisser l'exigence du test pour faire passer la CI.


## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

- Branche : `tp10`, créée depuis `main`.
- Commits : « TP10 : starter », « TP10 sprint 1 : seuil par le coût, ADR 009 », « TP10 sprint 2 : explain et /v1/explain », « TP10 sprint 3 : tests de comportement, fiche du modèle, version 1.0.0 ».
- Vérifié en local avant de pousser : `ruff check maintai tests ui` sans erreur, `python -m pytest` : 133 passed.
- Pull request `tp10` → `main` : À COMPLÉTER (lien)
- CI : À COMPLÉTER (verte ?)
- Tag : `v1.0.0`, À COMPLÉTER après la fusion

## 8. Ce qui reste flou

- La calibration : le seuil théorique (0,130) suppose que les probabilités du modèle sont justes. Nous ne savons pas encore comment le vérifier (courbe de calibration ?), ni si l'écart avec 0,15 vient de là ou seulement de la grille de 0,05 en 0,05.
- Comment estimer les deux coûts dans un vrai atelier, et que faire s'ils ne sont pas les mêmes d'une machine à l'autre.
- Les valeurs SHAP pour un modèle non linéaire (forêt aléatoire) : nous avons compris le principe, pas le calcul.
