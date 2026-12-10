# TP8 — Intégration d’un LLM et recherche sémantique dans MaintAI

## Compte rendu individuel

**Réalisé par : CHAIMAA EZZERAG**  
**Date :** 10 décembre 2026

## Objectif du TP

Ce travail porte sur deux fonctionnalités de MaintAI : la transformation d’un message de maintenance en incident structuré et la recherche de passages pertinents dans une documentation technique. Les résultats ci-dessous reprennent les mesures du compte rendu fourni.

## 1. Préparation de l’environnement

Le TP repose sur une installation locale d’Ollama sous Windows. Deux modèles sont disponibles, comme le montre la commande `ollama list` :

```text
NAME                    ID              SIZE
qwen3-embedding:0.6b    ac6da0dfba84    639 MB
qwen2.5:1.5b            65ec06548149    986 MB
```

Dernière ligne de `python -m pytest` avant les modifications :

```text
16 failed, 57 passed, 4 warnings in 30.65s
```

Le diagnostic initial révèle 16 échecs, répartis également entre les tests du LLM et ceux de la recherche documentaire.

## 2. Sprint 1 — Extraction et validation des incidents

### Prédiction avant les essais

- Sans schéma imposé : [recopier la prédiction initiale sur 5].
- Avec schéma imposé : [recopier la prédiction initiale sur 5].

### Classe `Incident` et fonction `extraire_incident`

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Vérifie la réponse et demande une correction si nécessaire."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )

    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            if essai == 1:
                raise ValueError("Le LLM n'a pas produit de JSON valide") from err

            erreur = err.errors()[0]["msg"]
            consigne += f"\n\nRéponse invalide : {erreur}\nCorrige le JSON."
```

Résultat de `python -m pytest tests/test_llm.py` :

```text
10 passed in 0.63s
```

### Essais avec Ollama

**Presse 3** — « la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin »

```json
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
```

Temps de réponse : **5,87 s**.

**Pompe P7** — « pompe P7 un peu chaude (62 degrés) mais tourne normalement »

```json
{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}
```

Temps de réponse : **5,48 s**.

| Message | Symptôme extrait | Urgence | Température | Temps de réponse |
|---|---|---:|---:|---:|
| Presse 3 | `vibration` | 3 | 85 °C | 5,87 s |
| Compresseur C2 | `bruit` | 1 | — | 5,52 s |
| Tour T1 | `fuite` | 2 | — | 5,50 s |
| Convoyeur 4 | `arret` | 3 | — | 5,29 s |
| Pompe P7 | `autre` | 2 | 62 °C | 5,48 s |

Avec le schéma imposé, **5 réponses sur 5** ont passé la validation. Le nombre de réponses valides sans schéma n’a pas été mesuré pendant ces essais.

### Exemple d’un incident valide avec une information discutable

Pour la pompe P7, le modèle attribue une urgence de `2`. Le technicien dit que la pompe est un peu chaude et tourne normalement. Je classerais donc le signalement au niveau `1`. Comme le message ne précise pas le niveau d’urgence, cette différence relève de l’interprétation du texte. Pydantic accepte `2` parce que cette valeur respecte les bornes du formulaire.

Le cas de la presse 3 montre aussi une limite du formulaire. Le message indique que la presse chauffe et vibre, alors que le champ `symptome` accepte une seule valeur. L’incident conserve la vibration et la température, mais le symptôme de surchauffe est omis.

## 3. Sprint 2 — Recherche documentaire sémantique

### Prédiction avant les essais

Prédiction non consignée avant l’essai

### Fonctions `decouper` et `chercher`

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Découpe le texte en morceaux qui partagent des mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")

    mots = texte.split()
    pas = taille - chevauchement
    morceaux = []

    for debut in range(0, len(mots), pas):
        fin = debut + taille
        morceaux.append(" ".join(mots[debut:fin]))
        if fin >= len(mots):
            break

    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Renvoie les k morceaux les plus proches de la question."""
    vecteur_question = normaliser(embed([question]))[0]
    scores = index.vecteurs @ vecteur_question
    meilleurs_indices = np.argsort(-scores)[:k]

    return [
        {**index.morceaux[i], "score": round(float(scores[i]), 3)}
        for i in meilleurs_indices
    ]
```

Résultat de `python -m pytest` après les deux sprints :

```text
73 passed, 4 warnings in 31.30s
```

### Premier essai avec des morceaux de 60 mots

Question : « Que faire si la vibration dépasse 15 mm/s ? »

```text
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 48 s

0.666  procedure_vibration.md  # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.635  procedure_vibration.md  et 15 mm/s, la machine reste en service mais une inspection est progra...
0.577  procedure_vibration.md  dans le registre de maintenance. La remise en service n'est autorisée ...

hit@3 = 0.87 (13/15 questions)
```

La recherche place trois passages du document `procedure_vibration.md` en tête du classement.

### Comparaison des tailles de morceaux

| Taille et chevauchement | Morceaux | Temps d’indexation | Hit@1 | Hit@3 |
|---|---:|---:|---:|---:|
| 30 mots, chevauchement de 10 | 118 | 69 s | 0,53 (8/15) | 0,80 (12/15) |
| 60 mots, chevauchement de 15 | 55 | 48 s | Non mesuré | 0,87 (13/15) |
| 150 mots, chevauchement de 30 | 22 | 39 s | 0,67 (10/15) | 0,87 (13/15) |

Avec 150 mots, la réponse attendue apparaît en première position pour 10 questions sur 15, contre 8 avec 30 mots. Elle apparaît dans les trois premiers résultats pour 13 questions, contre 12 avec 30 mots. Des morceaux plus longs peuvent garder une consigne et son contexte ensemble, ce qui pourrait expliquer une partie de l’écart.

### Exemple d’une question ratée

**Question :** « Où faut-il jeter les chiffons pleins d’huile ? »

Avec des morceaux de 150 mots, la recherche a renvoyé :

```text
0.434  manuel_atelier.md           les poubelles ordinaires. Les huiles usagées sont vidées dans la cuve ...
0.369  procedure_lubrification.md  # Procédure : lubrification des roulements Un roulement mal graissé ch...
0.347  notice_tour.md             # Notice : tour à commande numérique TN-400 (tours T1 et T2) ## Descri...
```

La réponse attendue est **« dans le fût rouge du local technique »**. Elle figure dans le morceau précédent de `manuel_atelier.md`. Le premier résultat vient donc du bon document, mais commence après le passage qui indique où jeter les chiffons. Le morceau contenant « fût rouge » ne figure pas parmi les trois premiers résultats.

## 4. Choix technique et justification (ADR 007)

L’ADR est disponible dans `docs/adr/007-taille-des-morceaux.md`.

Je retiens des morceaux de **150 mots avec un chevauchement de 30 mots**. Sur les 15 questions évaluées, ce réglage donne un meilleur hit@1 et un meilleur hit@3 que les morceaux de 30 mots. Sur mon poste, l’indexation a pris **39 s**, contre **69 s** avec les morceaux de 30 mots.

En séance 11, les trois passages transmis au LLM pourront contenir jusqu’à **450 mots au total**, contre 90 avec des morceaux de 30 mots. Il faudra vérifier si ce contexte améliore les réponses et mesurer son effet sur le temps de génération.

## 5. Analyse et compréhension

**1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI sinon ?**

Ce paramètre permet d’utiliser Ollama dans l’application et un faux LLM dans les tests. Le faux LLM fournit les réponses prévues pour vérifier la validation et la seconde tentative. Si la fonction appelait directement Ollama, la CI devrait disposer d’un serveur Ollama et du modèle pour exécuter ces tests.

**2. Le test de la seconde tentative prouve-t-il que le vrai modèle corrige ses erreurs ?**

Le test vérifie que le programme détecte une réponse invalide, envoie une deuxième consigne avec le message d’erreur et accepte une réponse corrigée. La seconde réponse du faux LLM est définie dans le test. Il faut un essai avec Ollama pour observer si le vrai modèle se corrige.

**3. Pourquoi utiliser le même modèle d’embedding pour les morceaux et les questions ?**

L’utilisation d’un encodeur commun garantit que les questions et les passages sont représentés dans le même espace vectoriel. Il devient alors possible de comparer leurs représentations et de classer les résultats par similarité.

**4. Un score de 0,40 indique-t-il une bonne correspondance ?**

Il faut regarder le classement et lire le passage. Dans notre essai sur les chiffons pleins d’huile, le premier morceau obtient un score de `0.434`, alors qu’il ne contient pas l’information attendue. Le score aide à classer les passages. La lecture du texte permet de vérifier qu’il répond à la question.

## 6. Suivi du rendu Git

- Branche de travail : [à renseigner après vérification].
- Commits : [indiquer les commits du TP8].
- Pull request : [ajouter le lien].
- Tests en local : **73 tests réussis**.
- État de la CI GitHub : [à renseigner après exécution].
- Tag `tp8` : [à renseigner après la fusion].
## Conclusion

Ce TP met en évidence l’intérêt de la validation des réponses du LLM et de la recherche sémantique. Les résultats fournis indiquent 73 tests réussis. Le découpage de 150 mots avec un chevauchement de 30 mots est retenu pour la suite, sous réserve de vérifier son effet sur la génération des réponses.
