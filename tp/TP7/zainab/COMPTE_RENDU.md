# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** équipe ShopExpress AI  ·  **Membres :** Zainab Belgas, Marwa Elomari Alaoui, Amira Zahr, Chaimaa Ezzerag  ·  **Date :** 03/12/2026

Travail terminé le 3 décembre 2026 à 12 h 20 (heure locale), selon Zainab BELGAS. Les dates et heures des commits, des pushes et des runs GitHub Actions sont celles enregistrées par GitHub.

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt `Applications-intelligentes`. Le projet, lui, est dans `tp/tp7` (tout en minuscules) : le workflow s'y place avec `defaults.run.working-directory: tp/tp7`. La casse compte, car le runner est sous Linux.

Dernière ligne de `python -m pytest` après la mise en place :

```
50 passed, 4 warnings in 60.64s (0:01:00)
```

(Sous Windows, dans `tp\tp7\.venv`. Les mêmes 50 tests prennent 11 à 15 s sur le runner Linux de GitHub.)

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs, commentaires du starter retirés) :

```yaml
name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: tp/tp7

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: tp/tp7/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            tp/tp7/models/
            tp/tp7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run :

> **Précision.** Notre premier run rouge n'est pas un run de pull request. La PR #5 (`tp7` → `main`) apportait le fichier `ci.yml` et a été fusionnée sans qu'aucun run `pull_request` n'apparaisse dans l'onglet Actions. Le premier run du workflow est donc le `push` sur `main` qui a suivi cette fusion (commit `4a51925`). Il ne faut pas le confondre avec le run rouge de la PR du sprint 2, décrit en partie 3.

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47096163619 (événement `push` sur `main`) |
| durée | 1 min 22 s |
| étape en échec | `Run python -m pytest` du job `test` (Ruff : `All checks passed!`) |
| étapes et job « skipped » | l'étape `actions/upload-artifact@v6` (donc pas d'artefact `maintai-modele`) et le job `image` en entier, à cause de `needs: test` |
| tests en échec (journal de l'étape rouge) | `5 failed, 45 passed, 4 warnings in 12.03s`, les 5 dans `tests/test_monitoring.py` : `test_each_request_is_logged_with_its_status_and_duration` (StopIteration), `test_stats_count_requests_and_server_errors` (`assert 0 == (0 + 3)`), `test_each_prediction_is_written_to_the_log` (FileNotFoundError sur `logs/predictions.jsonl`), `test_hotter_machines_drift_on_temperature_only` (`assert False`), `test_drift_command_exit_code` (`assert 0 == 1`) |

Ces cinq tests décrivent le travail du sprint 2 (journal des requêtes, `/stats`, journal des prédictions, dérive) : la CI est rouge parce que le code n'existe pas encore, pas parce que le pipeline est mal écrit.

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Rien : aucun workflow n'est listé et aucun run ne démarre, sans le moindre message d'erreur. GitHub ne lit les workflows que dans `.github/workflows/` à la racine du dépôt ; un dossier `.github` plus bas dans l'arborescence est un dossier ordinaire. C'est pour cela que le fichier est à la racine et que le chemin du projet est donné par `working-directory`.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Parce que `main` devient rouge à son tour, et c'est exactement ce qui nous est arrivé avec le run ci-dessus : tant que `main` est rouge, on ne sait plus si une nouvelle branche casse quelque chose ou si elle hérite de l'échec, le job `image` est sauté (donc aucune image ni artefact à déployer) et toute l'équipe part d'une base cassée. La PR est le dernier endroit où l'erreur ne gêne que son auteur.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | 2026-12-03 12:02:32,762 INFO GET /health 200 2.1 ms
api-1  | 2026-12-03 12:03:05,721 INFO POST /v1/predict 200 47.6 ms
api-1  | 2026-12-03 12:03:10,123 INFO GET /stats 200 2.0 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":101,"errors":0,"mean_latency_ms":51.0,"by_status":{"200":101}}
```

(101 = 1 `GET /health` + 100 `POST /v1/predict` ; l'appel à `/stats` lui-même n'est compté qu'après sa réponse.)

Journal `logs/predictions.jsonl` neuf pour l'essai (le fichier n'existait pas avant le premier envoi), `GET /health` → `{"status":"ok","model_loaded":true}`.

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` (50 relevés, 10 alertes) | 50 relevés reçus · `temperature_c` écart 0.02 ok · `vibration_mm_s` 0.06 ok · `load_pct` 0.02 ok · `runtime_hours` 0.12 ok · « Pas de dérive. » | `$LASTEXITCODE` = 0 |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` (50 relevés, 19 alertes) | 100 relevés reçus · `temperature_c` écart **0.76 DÉRIVE** · `vibration_mm_s` 0.03 ok · `load_pct` 0.04 ok · `runtime_hours` 0.13 ok · « Dérive sur : temperature_c. » | `$LASTEXITCODE` = 1 |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

PR #6 (`tp7-sprint2` → `main`) : https://github.com/ZainaBelgas/Applications-intelligentes/pull/6

| Run | Commit | Durée | Résultat |
|---|---|---|---|
| [47100152983](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47100152983) | `2951873` | 1 min 7 s | **rouge** : étape `Run ruff check maintai tests ui`, job `image` sauté, pytest jamais lancé |
| [47101098090](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47101098090) | `a6caf4d` | 2 min 30 s | **vert** : `test` (1 min 24 s, `50 passed, 4 warnings in 11.53s`) puis `image` (1 min 0 s) |

Cause réelle du run rouge de la PR : deux erreurs Ruff `RUF100 Unused noqa directive (unused: F401)` dans `maintai/api/main.py`, lignes 5 et 15. Le starter importait `time` et `RequestStats, log_prediction, logger` avec `# noqa: F401 (sprint 2)` parce qu'ils n'étaient pas encore utilisés. Une fois le sprint 2 codé, ces imports servent et la dispense devient elle-même une erreur. Les 50 tests passaient en local, mais nous n'avions lancé que `pytest`, pas `ruff check` : la CI a lancé les deux. Correction : retirer les deux commentaires `noqa` (2 lignes, commit `a6caf4d`), sans toucher aux tests ni au workflow.

Après la fusion, `main` est verte sur `2a03ccf` : [47101859263](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47101859263) (2 min 23 s).

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
Image publiée : ghcr.io/zainabelgas/maintai:v0.5.0
```

Run du tag `v0.5.0` (commit `2a03ccf`) : [47102302889](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47102302889), 2 min 46 s, vert, digest `sha256:8620bbfa9de0ec4facc82f3066656f0d4522a5d06eddd877082a255c0e022e9c`. L'artefact `maintai-modele` du même run contient `models/model.joblib`, `models/model_info.json`, `models/metrics.json` et `data/sensors.csv`. Le paquet est public : `docker pull` réussit sans être connecté à ghcr.io.

> **État de cette partie.** Le déploiement a été répété sur le PC de Zainab, dans un dossier vide ne contenant que `deploy/compose.yaml`, un `.env`, et `models/` + `data/` de l'artefact (image tirée de GHCR, sans build). Les sorties ci-dessous viennent de cette répétition et sont marquées « répétition ». **L'essai entre deux PC (PC d'un camarade + autre PC) n'a pas été réalisé à la date de ce rendu** : le dossier de déploiement est prêt (`compose.yaml`, `models/` et `data/` de l'artefact du run v0.5.0, réunis dans un ZIP hors du dépôt), mais aucune mesure n'a été relevée sur un second PC. Les cases « à mesurer » et « à coller » sont donc laissées vides plutôt que remplies avec des valeurs supposées.

Sur le PC de déploiement (prénom du membre : *à compléter*), sortie de `docker compose ps` :

```
(à coller depuis le PC du camarade)
```

Répétition sur le PC de Zainab :

```
SERVICE   IMAGE                                STATUS         PORTS
api       ghcr.io/zainabelgas/maintai:v0.5.0   Up 8 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
ui        ghcr.io/zainabelgas/maintai:v0.5.0   Up 7 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://<IP>:8000/health` | à mesurer · répétition (`localhost`) : `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://<IP>:8501` | à mesurer · répétition (`localhost`) : HTTP 200 |
| `simulate --url ... --hotter 15` | `http://<IP>:8000` | à mesurer · répétition (`localhost`) : `50 relevés envoyés à http://localhost:8000 : 16 alertes` |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
(à coller depuis le PC du camarade)
```

Répétition sur le PC de Zainab (code de sortie 1) :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Parce que le journal du PC de déploiement est neuf et ne contient que les 50 relevés chauds, alors qu'au sprint 2 le journal mélangeait 50 relevés normaux et 50 relevés chauds. `drift` compare la moyenne de **tout** le journal à celle de l'entraînement : au sprint 2, les relevés normaux diluent le décalage de moitié (0,76 ≈ 1,48 / 2). Les machines ne sont pas plus chaudes, c'est la fenêtre observée qui change. Conséquence pratique : sur un journal qui grossit sans fin, une dérive récente finit noyée dans l'historique ; il faudrait mesurer sur une fenêtre glissante.

Mise à jour puis retour arrière :

Version 2 : `__version__ = "0.5.1"` sur la branche `tp7-v0.5.1`, PR #7 verte ([47103105400](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47103105400), 2 min 28 s), fusionnée (`a5b5e03`, `main` verte : [47103574841](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47103574841)), puis tag `v0.5.1` : [47104038033](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47104038033), 2 min 47 s, `Image publiée : ghcr.io/zainabelgas/maintai:v0.5.1`.

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/zainabelgas/maintai:v0.5.0` | 0.5.0 | PC du camarade : à mesurer |
| version 2 | `ghcr.io/zainabelgas/maintai:v0.5.1` | 0.5.1 | PC du camarade : à mesurer · répétition : 12,0 s |
| retour arrière | `ghcr.io/zainabelgas/maintai:v0.5.0` | 0.5.0 | PC du camarade : à mesurer · répétition : 12,0 s |

Les durées de la répétition vont de `docker compose up -d` jusqu'à ce que `/docs` réponde avec la nouvelle version, les deux images étant déjà téléchargées. Sur le PC du camarade, la première mise à jour comptera en plus le téléchargement de `v0.5.1`.

Les artefacts des deux runs contiennent le même modèle (`model.joblib`, MD5 `6faa811008a12b3978b887d4a5c199a9`, mêmes métriques : accuracy 0,904, rappel 0,75, précision 0,622 au seuil 0,3) : `models/` et `data/` ne changent pas pendant la mise à jour ni le retour arrière.

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker, un accès réseau à ghcr.io, et un dossier avec quatre éléments : `compose.yaml` (celui de `deploy/`), un `.env` local (`MAINTAI_IMAGE`, `MAINTAI_API_KEY`), et les dossiers `models/` et `data/` de l'artefact `maintai-modele`. Un dossier `logs/` se crée au premier lancement. Il n'y a **pas** Python, pas de `.venv`, pas le code source ni Git, pas de `Dockerfile` (aucun build), pas MLflow ni DVC, et pas de compte GitHub puisque le paquet est public.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Nos PC, les runners prêtés par GitHub, un PC avec Docker pour le service | Un cluster Kubernetes, chez soi ou dans un cloud | Le cloud Azure, service géré par Microsoft |
| Ce qu'il faut installer ou payer | Python, Docker, un compte GitHub ; gratuit à notre échelle | Un cluster Kubernetes à installer et à maintenir, plus Kubeflow ; logiciel libre, mais des machines et des compétences d'exploitation | Rien à installer ; un abonnement Azure, facturé à l'usage (calcul, stockage, points de terminaison) |
| Suivi des expériences | MLflow local (`mlflow.db`, `mlruns/`) : paramètres, métriques, `data_md5`, modèle | Métadonnées et comparaison des runs de Kubeflow Pipelines, Katib pour la recherche d'hyperparamètres | Suivi intégré au studio, compatible avec l'API MLflow |
| Pipeline d'entraînement planifié | Pas vraiment : la CI réentraîne à chaque push ; un `schedule:` (cron) dans Actions serait possible, sans reprise par étape | Kubeflow Pipelines : étapes en conteneurs, exécutions récurrentes, cache par étape | Pipelines Azure ML avec planification et déclencheurs, calcul qui s'allume à la demande |
| Mise en service du modèle | Image sur GHCR + `docker compose up -d` sur un PC, modèle monté depuis l'artefact | KServe : service de modèles sur le cluster, mise à l'échelle et déploiement progressif | Points de terminaison gérés (temps réel ou par lot), répartition du trafic entre deux versions |
| Surveillance | Faite à la main : journal par requête, `/stats`, `python -m maintai.drift` | À assembler : Prometheus et Grafana pour le service, outils de dérive à ajouter | Supervision des points de terminaison et détection de dérive proposées par la plateforme |
| Quand ça vaut la complexité | Une petite équipe, un modèle, une machine : notre cas | Plusieurs équipes et modèles, un cluster déjà là, des entraînements lourds, la volonté de ne pas dépendre d'un fournisseur | Une organisation déjà sur Azure, pas d'équipe pour exploiter un cluster, des exigences de sécurité et d'audit |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Garder notre chaîne. MaintAI, c'est un modèle de 1,8 Ko entraîné en quelques secondes sur 5 000 lignes, servi sur une seule machine : un pipeline complet prend moins de 3 minutes sur GitHub Actions et un retour arrière 12 secondes. Kubeflow ou Azure ML coûteraient plus de travail d'installation et d'exploitation que le projet entier, sans rien résoudre que nous n'ayons déjà.

Nous changerions d'avis quand l'un de ces signaux apparaît : un entraînement trop long ou trop gros pour un runner gratuit (données réelles volumineuses, GPU) ; un réentraînement régulier à déclencher par la dérive, avec validation avant mise en service ; plusieurs modèles ou plusieurs sites à servir, avec une coupure de service qui n'est plus acceptable ; ou des exigences d'accès et d'audit. Azure ML si l'entreprise est déjà chez Azure et n'a pas d'équipe pour gérer un cluster, Kubeflow si un cluster Kubernetes existe déjà et qu'on veut rester indépendant du fournisseur.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image est publiée sur GHCR par la CI à chaque tag `v*` et tirée par `docker compose` d'après la variable `MAINTAI_IMAGE` du `.env`, tandis que le modèle et les données de référence viennent de l'artefact `maintai-modele` du même run, montés en lecture seule. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE` et on relance `docker compose up -d` (avec l'artefact de l'ancien tag si le modèle avait changé), puis on vérifie la version dans `/docs`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie, sur une machine neuve et à chaque push ou PR, que le projet s'installe à partir de `requirements.txt`, que le code respecte Ruff, que les données se génèrent, que le modèle s'entraîne, que les 50 tests passent et que l'image se construit. Elle ne vérifie pas que le modèle est bon sur des données réelles (seulement ce que les tests demandent), ni que le service fonctionne une fois déployé (réseau, `.env`, volumes, pare-feu du PC), ni la dérive future, ni ce qu'aucun test ne couvre. Notre run rouge de la PR #6 le montre dans l'autre sens : elle ne vérifie que ce qu'on y a mis, mais elle le vérifie à chaque fois, même quand nous l'oublions en local.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Parce qu'une image publiée est une version que quelqu'un peut déployer : elle doit correspondre à une décision (un tag posé sur un commit validé), porter un nom stable et ne jamais changer de contenu. Publier à chaque push remplirait le registre d'images intermédiaires, et le retour arrière « remettre `v0.5.0` » n'aurait plus de sens si ce nom désignait un contenu différent d'un jour à l'autre.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   De `secrets.GITHUB_TOKEN` : un jeton que GitHub crée automatiquement au début de chaque run et révoque à la fin. Ses droits sont limités par le bloc `permissions` du job (`contents: read`, `packages: write`), et sa valeur est masquée dans les journaux. Personne dans l'équipe ne le connaît ni ne le stocke.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le troisième, celui des données : `python -m maintai.drift` sur le journal des prédictions. `/health` (niveau 1) dit seulement que le processus tourne et que le modèle est chargé ; les journaux de requêtes et `/stats` (niveau 2) ne montrent que des codes 200 et des durées normales, comme dans notre essai (101 requêtes, 0 erreur) alors que la température avait dérivé. Encore faut-il le préciser : la dérive signale que les relevés ne ressemblent plus à l'entraînement, donc que les prédictions sont suspectes ; pour prouver qu'elles sont fausses, il faudrait les comparer aux pannes réellement observées.

## 8. Le rendu Git

- Projet complet (code, tests, Docker, `deploy/`, ADR, workflow) : https://github.com/ZainaBelgas/Applications-intelligentes_TP7_TEST (dossier `tp/tp7`, workflow dans `.github/workflows/ci.yml`)
- Dépôt du groupe, mes deux fichiers (`README.md` : ce compte rendu, `ci.yml` : copie du workflow) : https://github.com/ZainaBelgas/Applications-intelligentes/tree/main/tp/tp7/zainab (branche `zainab-tp7-rendu`)
- Pull requests du TP dans le dépôt du groupe : sprint 1 : https://github.com/ZainaBelgas/Applications-intelligentes/pull/5 ; sprint 2 : https://github.com/ZainaBelgas/Applications-intelligentes/pull/6 ; version 0.5.1 : https://github.com/ZainaBelgas/Applications-intelligentes/pull/7 ; compte rendu et ADR : https://github.com/ZainaBelgas/Applications-intelligentes/pull/8
- La CI est verte sur la pull request : oui pour les PR #6 (après correction), #7 et #8
- Le tag `tp7` existe sur GitHub : non. Il devait être posé après l'essai entre deux PC, qui n'a pas été réalisé. Tags publiés : `v0.5.0` (`2a03ccf`) et `v0.5.1` (`a5b5e03`)
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non (ils sont dans `.gitignore`)

## 9. Ce qui reste flou

- Pourquoi la PR #5 n'a produit aucun run `pull_request` alors qu'elle apportait `ci.yml` : nous n'avons vu le premier run qu'après la fusion, sur `main`, ce qui nous a fait fusionner sans filet.
- Le seuil de dérive (0,5 écart-type) et le minimum de 30 relevés : comment les choisir pour de vraies machines, et sur quelle fenêtre de temps mesurer pour qu'une dérive récente ne soit pas noyée dans l'historique (0,76 contre 1,48 dans nos essais) ?
- La dérive ne regarde que les moyennes des entrées. Comment détecter un modèle qui se trompe alors que les entrées n'ont pas bougé, sans connaître tout de suite les pannes réelles ?
- La mise à jour coupe le service une dizaine de secondes. Comment faire sans coupure avec Docker seul, sans passer à Kubernetes ?
- Les artefacts GitHub expirent : où conserver durablement le modèle associé à une image (MLflow, stockage DVC, ou dans une seconde image) ?
