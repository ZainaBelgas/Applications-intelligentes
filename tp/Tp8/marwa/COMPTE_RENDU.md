# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Étudiante :** Marwa Elomari Alaoui  ·  **Groupe :** G1  ·  **Date :** 10/12/2026, 12 h 00

> Toutes les sorties ci-dessous viennent de mon PC (Windows, PowerShell, portable sans carte graphique, Ollama local). Les prédictions ont été écrites avant d'exécuter.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    About an hour ago
qwen2.5:1.5b            65ec06548149    986 MB    2 hours ago
```

Dernière ligne de `python -m pytest` après le sprint 1 (sprint 2 pas encore écrit) :

```
5 failed, 68 passed
```

Les 5 échecs sont tous dans `tests/test_rag.py` (sprint 2) ; `python -m pytest tests/test_llm.py` donne **10 passed**.

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction** (écrite avant d'exécuter) :

Sans : 0 sur 5. qwen2.5:1.5b entoure son JSON de ```json … ```, ce qui fait échouer `model_validate_json`, et il invente des symptômes hors liste (« chauffe », « surchauffe et vibration »).  ·  Avec : 5 sur 5 *valides*. Le schéma imposé par `format` contraint chaque token, mais rien ne garantit que les valeurs soient *justes*.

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

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
MESSAGE : la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
REPONSE : {"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
TEMPS   : 11,0 s   (1er appel : chargement du modèle en mémoire)

MESSAGE : Compresseur C2 : bruit métallique au démarrage, rien d'urgent
REPONSE : {"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
TEMPS   : 5,8 s

MESSAGE : fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine
REPONSE : {"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}
TEMPS   : 5,8 s

MESSAGE : convoyeur 4 à l'arrêt complet, la ligne est bloquée
REPONSE : {"machine": "Convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}
TEMPS   : 5,9 s

MESSAGE : pompe P7 un peu chaude (62 degrés) mais tourne normalement
REPONSE : {"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}
TEMPS   : 5,9 s
```

| Message | Incident obtenu | Temps (s) |
|---|---|---|
| la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin | `{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}` | 11,0 (1er appel : chargement du modèle) ; 5,8 au 2e passage |
| Compresseur C2 : bruit métallique au démarrage, rien d'urgent | `{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}` | 5,8 / 5,5 |
| fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine | `{"machine": "T1", "symptome": "fuite", "urgence": 2, "temperature_c": null}` | 5,8 / 5,2 |
| convoyeur 4 à l'arrêt complet, la ligne est bloquée | `{"machine": "Convoyeur 4", "symptome": "arret", "urgence": 3, "temperature_c": null}` | 5,9 / 5,7 |
| pompe P7 un peu chaude (62 degrés) mais tourne normalement | `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}` | 5,9 / 6,1 |

Incidents attendus, pour comparer champ par champ :

| Message | machine | symptome | urgence | temperature_c |
|---|---|---|---|---|
| 1 | presse 3 | surchauffe (ou vibration : le formulaire n'en garde qu'un) | 3 | 85 |
| 2 | compresseur C2 | bruit | 1 | null |
| 3 | tour T1 | fuite | 3 | null |
| 4 | convoyeur 4 | arret | 3 | null |
| 5 | pompe P7 | surchauffe | 1 | 62 |

Comparaison champ par champ (✔ juste, ✘ faux) :

| Message | machine | symptome | urgence | temperature_c | Justes |
|---|---|---|---|---|---|
| 1 | ✔ « la presse 3 » (bonne machine, article en trop) | ✔ vibration (mais la surchauffe est perdue) | ✔ 3 | ✔ 85 | 4/4 |
| 2 | ✔ Compresseur C2 | ✔ bruit | ✔ 1 | ✔ null | 4/4 |
| 3 | ✔ « T1 » (bonne machine, « tour » perdu) | ✔ fuite | ✘ 2 au lieu de 3 | ✔ null | 3/4 |
| 4 | ✔ Convoyeur 4 | ✔ arret | ✔ 3 | ✔ null | 4/4 |
| 5 | ✔ Pompe P7 | ✘ autre au lieu de surchauffe | ✘ 2 au lieu de 1 | ✔ 62 | 2/4 |
| **Total** | 5/5 | 4/5 | 3/5 | 5/5 | **17/20** |

**Valides :** 5 sur 5 avec le schéma imposé (toutes acceptées par Pydantic du premier coup). **Justes :** 17 champs sur 20. La température est toujours bien lue (un nombre écrit en clair) ; l'urgence est le champ le plus fragile, car elle demande d'interpréter le message.

**Temps :** environ 11 s pour le premier appel (chargement de qwen2.5:1.5b en mémoire), puis 5 à 6 s par message, sans carte graphique.

**Erreurs du modèle ou du formulaire ?**
- Du **modèle** : l'urgence du message 3 (machine arrêtée, fuite qui grandit, donc 3) et celle du message 5 (« tourne normalement », donc 1) ; le symptôme « autre » du message 5, alors que « un peu chaude (62 degrés) » indique une surchauffe légère.
- Du **formulaire** : message 1, une seule case `symptome` pour deux symptômes ; `machine` est un texte libre, donc « la presse 3 », « T1 » et « Convoyeur 4 » ne suivent pas un même format.

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

- **Message :** « la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin »
- **Réponse :** `{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}`
- **Ce qui est faux :**
  - `symptome` = `vibration` : la **surchauffe** (85 °C) a disparu. Le message décrit deux symptômes, mais le formulaire n'a qu'une case : l'erreur vient **du formulaire**, pas seulement du modèle (piste : `symptomes: list[...]`, exercice 4).
  - `machine` = « la presse 3 » au lieu de « presse 3 » : l'article est recopié. C'est valide pour Pydantic (`str`), mais deux incidents sur la même machine ne seraient plus regroupés.
  - `urgence` = 3 et `temperature_c` = 85.0 sont justes.

Deuxième cas, message 5 : « pompe P7 un peu chaude (62 degrés) mais tourne normalement » donne `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}`. Le symptôme devrait être `surchauffe` et l'urgence 1 (« tourne normalement »). Pydantic accepte, car `autre` est dans la liste et 2 est entre 1 et 3.
- **Pourquoi Pydantic l'accepte :** il vérifie les types et les bornes (symptôme dans la liste, urgence entre 1 et 3, température entre −20 et 150), pas le sens. Un test avec un faux LLM ne peut pas non plus voir cette erreur : c'est nous qui écrivons ses réponses.

## 3. Sprint 2 : chercher par le sens

**Prédiction** (écrite avant d'exécuter) : 30 mots donnent le meilleur **hit@1**, car un morceau court parle d'une seule idée, et son vecteur colle à la question. 150 mots donnent un hit@3 au moins aussi bon : il n'y a que 22 morceaux, et un gros morceau contient presque sûrement la phrase attendue. En revanche, son vecteur « moyenne » plusieurs sujets. Avec 30 mots, le titre du document disparaît de la plupart des morceaux (« 4 000 heures : vidange » ne dit plus de quelle machine il s'agit).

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

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
> python -m pytest -q
73 passed

> python -m maintai.rag.index
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 47 s

> python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
0.666  procedure_vibration.md           # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.635  procedure_vibration.md           et 15 mm/s, la machine reste en service mais une inspection est progra...
0.577  procedure_vibration.md           dans le registre de maintenance. La remise en service n'est autorisée ...

> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?

> python -m maintai.rag.evaluate -k 1
hit@1 = 0.60 (9/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : La bande transporteuse ne bouge plus, que vérifier en premier ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?

===== TAILLE 30, CHEVAUCHEMENT 10 =====
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 53 s
hit@3 = 0.80 (12/15 questions)
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
hit@1 = 0.53 (8/15 questions)
  ratée : Que faire si la vibration dépasse 15 mm/s ?
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
  ratée : Combien de temps faut-il pour recharger un chariot élévateur ?

===== TAILLE 150, CHEVAUCHEMENT 30 =====
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 35 s
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
hit@1 = 0.67 (10/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
  ratée : Que se passe-t-il si la pompe tourne sans eau ?
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?

===== TAILLE 60, CHEVAUCHEMENT 15 ===== (reconstruit pour revenir à l'index par défaut)
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 46 s
hit@3 = 0.87 (13/15)   hit@1 = 0.60 (9/15)   (mêmes questions ratées qu'au premier passage)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 60, 15 (défaut) | 55 | 47 | 0,60 (9/15) | 0,87 (13/15) |
| 30, 10 | 118 | 53 | 0,53 (8/15) | 0,80 (12/15) |
| 150, 30 | 22 | 35 | 0,67 (10/15) | 0,87 (13/15) |

**Prédiction contre mesure.** Prédiction : 30 mots, meilleur hit@1 ; 150 mots, hit@3 au moins aussi bon. Mesure : la seconde moitié se vérifie (150 mots : hit@3 = 0,87, égal à 60 mots), la première non. 30 mots donne le **plus mauvais** hit@1 (0,53) et le plus mauvais hit@3 (0,80). 150 mots donne le meilleur hit@1 (0,67). Avec ce corpus, un morceau trop court perd son contexte (titre, nom de la machine) plus qu'il ne gagne en précision. Plus de morceaux, c'est aussi un index plus long : 53 s pour 118 morceaux, contre 35 s pour 22.

**Les questions ratées changent avec la taille.** À 30 et 60 mots, la vidange de la presse hydraulique est ratée ; à 150 mots, elle est trouvée. À 150 mots, en revanche, deux questions précises sont ratées (chiffons pleins d'huile, courroie du compresseur C1) : leur réponse tient en une ligne, noyée dans un gros morceau qui parle d'autre chose.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

**Question ratée (60 mots, hit@3) :** « Tous les combien faut-il vidanger l'huile de la presse hydraulique ? ». Réponse attendue : « 4 000 heures », dans `notice_presse_hydraulique.md`.

Top 3 obtenu (60 mots) :

```
> python -m maintai.rag.index --question "Tous les combien faut-il vidanger l'huile de la presse hydraulique ?"
0.571  notice_presse_hydraulique.md     # Notice : presse hydraulique PH-200 (presses 1 à 4) ## Description Pr...
0.513  rapport_incident_2024_03.md      # Rapport d'incident : presse 3, mars 2024 ## Faits Le 12 mars, la pre...
0.490  notice_tour.md                   de l'huile de graissage centralisé. - Chaque semaine : contrôle de la ...
```

Explication : le bon document arrive premier, mais c'est son **début** (titre et description de la presse PH-200), qui ressemble à la question par les mots « presse hydraulique ». La ligne « Toutes les 4 000 heures : vidange complète de l'huile » est dans un morceau suivant, qui a perdu le titre : il parle d'heures et de vidange, sans dire de quelle machine. Ce morceau n'arrive même pas dans le top 3. Il est dépassé par un rapport d'incident sur la presse 3 (mot « presse ») et par la notice du tour, qui parle aussi d'huile et d'entretien périodique. Le découpage a séparé le **contexte** (la machine) de l'**information** (4 000 heures). Avec 150 mots, les deux sont dans le même morceau, et la question est trouvée. Piste de correction : ajouter le titre du document au début de chaque morceau (exercice 5).

Deuxième cas, en hit@1 : « Que faire si la vibration dépasse 15 mm/s ? ». Le bon document arrive premier (`procedure_vibration.md`, 0,666), mais c'est son **début** (titre et introduction), et le seuil « 15 mm/s » se trouve dans le 2ᵉ morceau (0,635). Le bon document est trouvé, pas le bon passage.

## 4. Décision : l'ADR 007 « taille des morceaux »

Voir `docs/adr/007-taille-des-morceaux.md`. Décision : **60 mots, chevauchement 15, k = 3**. Même hit@3 que 150 mots (0,87), pour une consigne environ 2,5 fois plus courte en séance 11 (≈ 180 mots au lieu de ≈ 450).

## 5. Questions de compréhension

1. **Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ?** C'est de l'injection de dépendance : la fonction ne sait pas qui répond. En service, on lui passe `ollama_incident` ; dans les tests, un faux LLM qui rend des réponses écrites d'avance. Sinon, la CI de GitHub devrait joindre un serveur Ollama qui n'existe pas sur le runner : `ConnectError`, CI rouge. Les tests deviendraient aussi lents (5 à 20 s par appel) et non déterministes. On peut aussi changer de LLM (local, serveur de la classe, API payante) sans toucher la fonction.
2. **Le test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` prouve-t-il que le vrai modèle corrige ses erreurs ?** Non. Il prouve que *notre code* renvoie la consigne avec l'erreur et accepte la seconde réponse. La « correction », c'est le faux LLM qui la fournit, écrite d'avance. Le comportement du vrai modèle se mesure à part, sur de vrais messages.
3. **Pourquoi le même modèle d'embedding pour l'index et pour les questions ?** Chaque modèle définit son propre espace : ses dimensions n'ont pas le même sens, et souvent pas la même taille (1024 ici). Un cosinus entre un vecteur de qwen3-embedding et celui d'un autre modèle ne mesure rien. Changer de modèle oblige à reconstruire l'index.
4. **Un score de 0,40, est-ce une bonne correspondance ?** Pas en soi. Le score est relatif au modèle et au corpus : on l'a vu, une phrase sans rapport donne déjà environ 0,38, et deux phrases voisines environ 0,63. Ce qui compte, c'est le rang du bon morceau (d'où hit@k) et l'écart avec les autres scores. Un seuil absolu se calibre sur des questions de test.

## 6. Le rendu Git

- Tests : sprint 1 terminé (`tests/test_llm.py` : **10 passed** ; total à ce stade **5 failed, 68 passed**, les 5 échecs étant les tests du sprint 2) ; sprint 2 terminé : **73 passed**.
- Dépôt du groupe : https://github.com/ZainaBelgas/Applications-intelligentes, dossier `tp/Tp8/marwa`.
- Fichiers rendus : `COMPTE_RENDU.md`, `maintai/llm.py`, `maintai/rag/index.py`, `docs/adr/007-taille-des-morceaux.md` (même organisation que les autres membres du groupe).
- Commit : « TP8 Marwa : compte rendu, llm.py, index.py, ADR 007 ».
- Ni `.venv` ni `index/` ne sont envoyés sur Git : l'index se reconstruit avec `python -m maintai.rag.index`.

## 7. Ce qui reste flou

1. **Le choix de l'urgence par le LLM.** Le modèle se trompe surtout sur l'urgence (3 champs justes sur 5). Je ne sais pas encore si c'est mieux de préciser dans la consigne ce que veulent dire 1, 2 et 3 (par exemple « 3 = machine arrêtée ou ligne bloquée »), ou de calculer l'urgence avec des règles dans le code plutôt que de la demander au LLM.
2. **Le nom de la machine.** Le LLM écrit « la presse 3 », « T1 », « Convoyeur 4 » : chaque fois un format différent. Faut-il une liste fermée de machines (`Literal`), comme pour le symptôme, alors que l'usine peut ajouter des machines ?
3. **Le morceau qui contient le titre.** Pour la vidange et pour la vibration, c'est le début du document qui arrive premier, pas le passage avec la réponse. L'exercice 5 (titre dans chaque morceau) devrait aider, mais je ne sais pas si cela ne va pas faire remonter le titre encore plus souvent.
4. **La séance 11.** Si la recherche ramène un mauvais morceau, le LLM répondra-t-il quand même avec assurance ? Comment le forcer à dire « je ne sais pas » ?
