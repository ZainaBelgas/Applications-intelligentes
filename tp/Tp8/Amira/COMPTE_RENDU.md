# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G1  ·  **Membres :** Amira Zahr  ·  **Date :** 10/12/2026   ·  **Heures :** 11:45 

> Mesures faites sur notre PC (Ollama, qwen2.5:1.5b et qwen3-embedding:0.6b).

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    24 minutes ago
qwen2.5:1.5b            65ec06548149    986 MB    39 minutes ago
```

Dernière ligne de `python -m pytest` (code des sprints 1 et 2 déjà écrit) :

```
5 failed, 68 passed, 6 warnings in 60.86s (0:01:00)
```

Les 10 tests de `test_llm.py` et les 13 de `test_rag.py` passent. Les 5 échecs sont dans `test_ci.py` : le fichier `ci.yml` est cherché à la racine du dépôt (ici `C:\Users\user\.github\workflows\ci.yml`), où il n'existe pas.

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction** :

Nous n'avons pas noté de prédiction avant les mesures. Avec le schéma imposé, nous avons obtenu 5 réponses valides sur 5. La mesure sans schéma n'a pas été faite.

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for _ in range(2):                                   # au plus deux essais
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)     # lit ET vérifie
        except ValidationError as err:
            # seconde chance : on renvoie au LLM sa réponse et la première erreur
            consigne += (
                f"\n\nRéponse invalide : {brut}\n"
                f"Erreur : {err.errors()[0]['msg']}\n"
                "Corrige et réponds uniquement avec le JSON."
            )
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sorties de `python -m maintai.llm` et temps de réponse :

| Message | Incident obtenu | Temps (s) |
|---|---|---|
| la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin | `{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}` | 17,7 |
| Compresseur C2 : bruit métallique au démarrage, rien d'urgent | `{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}` | 9,5 |
| fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine | `{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}` | 8,1 |
| convoyeur 4 à l'arrêt complet, la ligne est bloquée | `{"machine": "Convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}` | 8,8 |
| pompe P7 un peu chaude (62 degrés) mais tourne normalement | `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}` | 10,0 |

Incidents attendus, pour comparer champ par champ :

| Message | machine | symptome | urgence | temperature_c |
|---|---|---|---|---|
| 1 | presse 3 | surchauffe ou vibration (une seule case) | 3 | 85 |
| 2 | compresseur C2 | bruit | 1 | null |
| 3 | tour T1 | fuite | 3 | null |
| 4 | convoyeur 4 | arret | 3 | null |
| 5 | pompe P7 | surchauffe | 1 | 62 |

Bilan : 17 champs justes sur 20 (en acceptant « la presse 3 » et « T1 » comme noms de machine). Erreurs : l'urgence du message 3, le symptôme et l'urgence du message 5.

Un incident **valide mais faux** :

- Message : « pompe P7 un peu chaude (62 degrés) mais tourne normalement »
- Réponse : `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}`
- Ce qui est faux : le symptôme devrait être `surchauffe` et l'urgence 1, puisque la pompe tourne normalement. Pydantic accepte la réponse car les types, la liste de valeurs et les bornes sont respectés, mais il ne vérifie pas le sens.

## 3. Sprint 2 : chercher par le sens

**Prédiction** :

Nous n'avons pas noté de prédiction avant les mesures. Résultat : 150 mots fait mieux que 30 mots en hit@1 (0,67 contre 0,53) et en hit@3 (0,87 contre 0,80). Explication probable : les morceaux de 30 mots perdent le contexte, comme le nom de la machine.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement
    morceaux = []
    for debut in range(0, len(mots), pas):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):               # le dernier morceau atteint la fin : aucun mot perdu
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]                # vecteur de longueur 1
    scores = index.vecteurs @ q                           # un cosinus par morceau
    meilleurs = np.argsort(scores)[::-1][:k]              # du plus grand au plus petit
    return [
        {"source": index.morceaux[i]["source"], "texte": index.morceaux[i]["texte"],
         "score": round(float(scores[i]), 3)}
        for i in meilleurs
    ]
```

Question « Que faire si la vibration dépasse 15 mm/s ? » (index 60/15), top 3 :

```
0.666  procedure_vibration.md   # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.635  procedure_vibration.md   et 15 mm/s, la machine reste en service mais une inspection est progra...
0.577  procedure_vibration.md   dans le registre de maintenance. La remise en service n'est autorisée ...
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 98 | 0,53 (8/15) | 0,80 (12/15) |
| 60, 15 (défaut) | 55 | 79 | 0,60 (9/15) | 0,87 (13/15) |
| 150, 30 | 22 | 64 | 0,67 (10/15) | 0,87 (13/15) |

150 mots donne le meilleur hit@1, et il est à égalité avec 60 mots en hit@3. 30 mots est le moins bon sur les deux. Avec 15 questions, une question vaut environ 0,07 : les écarts sont faibles.

Une question ratée (60/15, hit@3) : « Tous les combien faut-il vidanger l'huile de la presse hydraulique ? »

Top 3 obtenu :

```
0.571  notice_presse_hydraulique.md   # Notice : presse hydraulique PH-200 (presses 1 à 4) ## Description Pr...
0.513  rapport_incident_2024_03.md    # Rapport d'incident : presse 3, mars 2024 ## Faits Le 12 mars, la pre...
0.490  notice_tour.md                 de l'huile de graissage centralisé. - Chaque semaine : contrôle de la ...
```

Morceau venu à la place : le début de la notice de la presse (titre et description), au lieu du morceau suivant, qui contient « Toutes les 4 000 heures : vidange complète de l'huile ». Pourquoi selon nous : le premier morceau reprend les mots « presse », « hydraulique » et « huile » de la question, alors que le morceau avec la réponse a perdu le titre du document et ne dit plus qu'il s'agit de la presse hydraulique.

## 4. Décision : l'ADR 007 « taille des morceaux »

Voir `docs/adr/007-taille-des-morceaux.md`.

## 5. Questions de compréhension

1. **Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ?** C'est de l'injection de dépendance : la fonction ne sait pas qui répond. En service, on lui passe `ollama_incident` ; dans les tests, un faux LLM qui rend des réponses écrites d'avance. Sinon, la CI de GitHub devrait joindre un serveur Ollama qui n'existe pas sur le runner : `ConnectError`, CI rouge. Les tests deviendraient aussi lents (5 à 20 s par appel) et non déterministes. On peut aussi changer de LLM (local, serveur de la classe, API payante) sans toucher la fonction.
2. **Le test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` prouve-t-il que le vrai modèle corrige ses erreurs ?** Non. Il prouve que *notre code* renvoie la consigne avec l'erreur et accepte la seconde réponse. La « correction », c'est le faux LLM qui la fournit, écrite d'avance. Le comportement du vrai modèle se mesure à part, sur de vrais messages.
3. **Pourquoi le même modèle d'embedding pour l'index et pour les questions ?** Chaque modèle définit son propre espace : ses dimensions n'ont pas le même sens, et souvent pas la même taille (1024 ici). Un cosinus entre un vecteur de qwen3-embedding et celui d'un autre modèle ne mesure rien. Changer de modèle oblige à reconstruire l'index.
4. **Un score de 0,40, est-ce une bonne correspondance ?** Pas en soi. Le score est relatif au modèle et au corpus : on l'a vu, une phrase sans rapport donne déjà environ 0,38, et deux phrases voisines environ 0,63. Ce qui compte, c'est le rang du bon morceau (d'où hit@k) et l'écart avec les autres scores. Un seuil absolu se calibre sur des questions de test.

## 6. Le rendu Git
https://github.com/ZainaBelgas/Applications-intelligentes/blob/tp8-amira/tp/Tp8/Amira
## 7. Ce qui reste flou

Comment faire pour que chaque morceau garde le titre de son document, et est-ce que cela améliore hit@3 ?
