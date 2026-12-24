# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Nom :** Amira Zahr  ·  **Date :** 24/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
27 failed, 106 passed, 4 warnings in 25.73s
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

*(Rédigée après l'exécution, à partir du raisonnement sur les coûts.)*
Le seuil le moins cher devrait être plus bas que 0,3. Une panne ratée (10 000 DH) coûte environ 6,7 fois plus cher qu'une
fausse alerte (1 500 DH) : il vaut donc mieux alerter plus souvent, même avec plus de fausses alertes. Si les probabilités
sont bien calibrées, le seuil attendu est 1 500 / (1 500 + 10 000) ≈ 0,13.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1
        elif alerte:
            fp += 1
        elif y == 1:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # p × cout_panne > (1 - p) × cout_alerte  <=>  p > cout_alerte / (cout_alerte + cout_panne)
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

Le F1 compte une panne ratée et une fausse alerte de la même façon. Dans l'atelier, une panne ratée coûte 10 000 DH et une
fausse alerte 1 500 DH, soit environ 6,7 fois moins. Il vaut donc mieux baisser le seuil : de 0,35 à 0,15, on accepte
66 fausses alertes de plus (99 000 DH) pour éviter 21 pannes ratées (210 000 DH), soit 111 000 DH de moins.

## 3. Sprint 2 : expliquer le modèle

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

Oui, l'ordre est le même avec les deux méthodes : vibration, température, charge, heures de fonctionnement.

Dans `dataset.py`, les coefficients seuls (0,6 ; 0,08 ; 0,03 ; 0,00008) ne suffisent pas, car les unités sont différentes.
Il faut les multiplier par l'écart-type de chaque variable : vibration 0,6 × 2,13 = 1,28 ; température 0,08 × 10,0 = 0,80 ;
charge 0,03 × 23,4 = 0,70 ; heures 0,00008 × 5 775 = 0,46. On retrouve le même ordre.

**Prédiction** *(rédigée après l'exécution, à partir des réglages de `dataset.py`)* : en multipliant chaque coefficient
par l'écart-type de sa variable, on attend l'ordre vibration, puis température, puis charge, puis heures de fonctionnement.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    coefficients = model.named_steps["clf"].coef_[0]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, coefficients)}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    parts = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])
    logit = base + sum(parts.values())
    triees = sorted(parts.items(), key=lambda fv: abs(fv[1]), reverse=True)
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in triees},
        "logit": round(logit, 3),
        "probabilite": round(1 / (1 + math.exp(-logit)), 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    resultat = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(
        probabilite=resultat["probabilite"],
        base=resultat["base"],
        contributions=resultat["contributions"],
    )
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
Relevé  : {"temperature_c": 68, "vibration_mm_s": 5.2, "load_pct": 80, "runtime_hours": 12000}
Réponse : {"probabilite": 0.71, "base": -3.728, "contributions": {"vibration_mm_s": 2.214, "temperature_c": 1.116,
           "load_pct": 1.047, "runtime_hours": 0.246}}
```

« Le modèle donne 71 % de risque de panne à cette machine, surtout à cause de la vibration (5,2 mm/s), puis de la
température et de la charge : vérifiez d'abord la vibration. »

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    # Une seule variable augmente : la probabilité doit monter
    plus_use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, plus_use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    # Le même relevé, avec ses champs dans l'ordre inverse
    inverse = dict(reversed(list(NORMAL.items())))
    assert list(inverse) != list(NORMAL)
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py`, `test_monitoring.py` (dérive) |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_tracking.py`, `test_evaluation.py`, `test_explain.py`, `test_comportement.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_explain_api.py`, `test_assistant_api.py`, `test_monitoring.py` |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_cli.py`, `test_ui.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_llm.py`, `test_rag.py`, `test_answer.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

- Tag : `v1.0.0`, à créer après la fusion de la pull request
- Image : **à coller** `ghcr.io/<compte>/<dépôt>:<étiquette>`

### Résultats des tests à chaque étape

| Étape | Résultat de `python -m pytest` |
|---|---|
| Départ | 27 failed, 106 passed |
| Sprint 1 | 17 failed, 116 passed |
| Sprint 2 | 10 failed, 123 passed |
| Sprint 3 | 133 passed |

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

Voir [ADR 009](adr/009-seuil-par-le-cout.md). Coûts : 10 000 DH par panne ratée, 1 500 DH par fausse alerte. Seuil choisi : 0,15,
qui coûte 348 500 DH pour 1 000 relevés au lieu de 433 000 DH. Pour l'atelier : 238 alertes au lieu de 164, dont 119 fausses,
et 17 pannes ratées au lieu de 34.

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
   **Réponse :** Non. Les pannes sont rares (13,6 %), donc ne jamais alerter donne déjà 0,864. Mais cette méthode rate les 136 pannes (rappel 0), alors que le modèle en voit 119 (rappel 0,875) au seuil 0,15. Le coût passe de 1 360 000 DH à 348 500 DH. C'est l'exactitude qui est une mauvaise mesure ici.
2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
   **Réponse :** 0,5 n'est le bon milieu que si les deux erreurs coûtent pareil. Au seuil 0,5, on rate 58 pannes sur 136 (rappel 0,574) et le coût est de 622 000 DH, contre 17 pannes ratées et 348 500 DH au seuil 0,15, soit 273 500 DH de plus.
3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
   **Réponse :** La régression logistique additionne coefficient × valeur, donc chaque variable a une part séparée. Une forêt n'a pas de coefficients : elle fait la moyenne d'arbres, où l'effet d'une variable dépend des autres. Il faut une autre méthode pour répartir la prédiction, comme TreeSHAP.
4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?
   **Réponse :** Le code est correct, mais le modèle a changé : données d'entraînement différentes ou abîmées (étiquettes inversées, unité changée, trop peu de pannes), ou autres réglages. Il a appris une relation fausse, par exemple que plus de vibration fait baisser le risque. Il faut comparer les données et les paramètres des deux runs dans MLflow, et ne pas livrer ce modèle.

## 7. Le rendu Git

- **Branche :** `main`
- **Commits :** `f5c2fb0` « TP10 : rendu d'Amira » (suppression de l'ancien dossier `M`) et `1fb9aeb`
  « TP10 : fiche du modele » (ajout du compte rendu, de l'ADR 009, du code et de la fiche du modèle)
- **Pull request :** aucune pour ce rendu, les commits ont été poussés directement sur `main`
- **État de la CI :** non vérifié
- **Tag :** aucun tag `v1.0.0` créé pour ce rendu

## 8. Ce qui reste flou

- Le seuil 0,15 a été choisi et mesuré sur le même jeu de test. Faut-il un jeu de validation séparé, ou une validation
  croisée, pour estimer le coût réel ?
- Le seuil théorique (0,13) suppose des probabilités bien calibrées. Comment le vérifier sur ce modèle ?
