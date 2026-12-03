# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G1  ·  **Membres :** Marwa El Omari Alaoui  ·  **Date :** 03/12/2026  ·  **Heure :** 15:30

> Dépôt du TP : https://github.com/marwaelomarialaoui/session-9 (dossier `TP/TP7`)

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml` (à la racine du dépôt : GitHub ne lit les workflows qu'à cet endroit).

Dernière ligne de `python -m pytest` après la mise en place :

```
5 failed, 45 passed   (après le sprint 1)   ·   50 passed (après le sprint 2)
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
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
            TP/TP7/models/
            TP/TP7/data/sensors.csv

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

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | run #1 de la pull request #1 (onglet Actions du dépôt session-9) |
| durée | 1 min 34 s |
| étape en échec | `Run python -m pytest` |
| étapes et job « skipped » | l'étape `upload-artifact` et tout le job `image` (il a `needs: test`) |
| tests en échec (journal de l'étape rouge) | 5 failed, 45 passed, tous dans `tests/test_monitoring.py` : `test_each_request_is_logged_with_its_status_and_duration`, `test_stats_count_requests_and_server_errors`, `test_each_prediction_is_written_to_the_log`, `test_hotter_machines_drift_on_temperature_only`, `test_drift_command_exit_code` |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide : GitHub ne cherche les workflows que dans `.github/workflows/` **à la racine** du dépôt, jamais dans un sous-dossier.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Parce que `main` recevrait du code qui ne passe pas les tests : tout le monde partirait d'une base cassée, et un tag posé ensuite publierait une image défectueuse.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | 2026-12-03 11:43:42,537 INFO POST /v1/predict 200 21.1 ms
api-1  | 2026-12-03 11:43:42,620 INFO POST /v1/predict 200 52.2 ms
api-1  | 2026-12-03 11:43:56,106 INFO GET /stats 200 1.3 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":100,"errors":0,"mean_latency_ms":58.6,"by_status":{"200":100}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` | temperature_c 0.02 ok · vibration 0.06 · load 0.02 · runtime 0.12 → « Pas de dérive » | 0 |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | **temperature_c 0.76 DÉRIVE** · vibration 0.03 · load 0.04 · runtime 0.13 | 1 |

Le run de la pull request après le sprint 2 : run #2, 2 min 41 s, **vert** (test et image), artefact `maintai-modele` produit.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
ghcr.io/marwaelomarialaoui/maintai:v0.5.0
```

Déploiement comme demandé au tableau : dossier `maintai-prod` (data, models, `.env`, `compose.yaml`), puis dans le terminal de ce dossier :

```
PS C:\Users\PC\maintai-prod> docker compose pull
 ✔ Image ghcr.io/marwaelomarialaoui/maintai:v0.5.1 Pulled        84.6s
PS C:\Users\PC\maintai-prod> docker compose up -d
 ✔ Container maintai-prod-api-1 Started
 ✔ Container maintai-prod-ui-1  Started
```

Puis dans le terminal du projet (`TP/TP7`, venv activé) :

```
python -m maintai.simulate --key marwa2004
50 relevés envoyés à http://localhost:8000 : 10 alertes
python -m maintai.simulate --url http://192.168.28.59:8000 --key marwa2004 --hotter 15
50 relevés envoyés à http://192.168.28.59:8000 : 16 alertes
$env:MAINTAI_LOG_DIR = "C:\Users\PC\maintai-prod\logs"
python -m maintai.drift
100 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.73   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
```

(0.73 : le journal du déploiement mélange ici 50 relevés chauds et 50 relevés normaux ; avec seulement les relevés chauds, l'écart était de 1.48.)

Sur le PC de déploiement (prénom du membre : Marwa), sortie de `docker compose ps` :

```
NAME                 IMAGE                                       COMMAND                  SERVICE   STATUS          PORTS
maintai-prod-api-1   ghcr.io/marwaelomarialaoui/maintai:v0.5.0   "uvicorn maintai.api…"   api       Up 11 minutes   0.0.0.0:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/marwaelomarialaoui/maintai:v0.5.0   "python -m streamlit…"   ui        Up 11 minutes   0.0.0.0:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://192.168.28.59:8000/health` | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://192.168.28.59:8501` | page « MaintAI · prédiction de panne » (5000 relevés, 13.6 % de panne) |
| `simulate --url ... --hotter 15` | `http://192.168.28.59:8000` | 50 relevés envoyés : 16 alertes |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Au sprint 2, le journal contenait 50 relevés normaux **puis** 50 relevés chauds : la moyenne des 100 relevés n'était décalée que de moitié (+7,5 °C, écart 0.76). Dans le conteneur, le journal ne contient que les 50 relevés chauds (+15 °C, soit 1,5 écart-type) : écart 1.48.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/marwaelomarialaoui/maintai:v0.5.0` | 0.5.0 | 36 s (premier pull) |
| version 2 | `ghcr.io/marwaelomarialaoui/maintai:v0.5.1` | 0.5.1 | ~85 s (pull) + 2 s |
| retour arrière | `ghcr.io/marwaelomarialaoui/maintai:v0.5.0` | 0.5.0 | environ 2 s pour `docker compose up -d` (conteneurs redémarrés en 1,6 s) + quelques secondes de démarrage de l'API — image déjà présente, pas de téléchargement |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut seulement Docker et un dossier avec `compose.yaml`, `.env` (image + clé), `models/` et `data/` (l'artefact du run). Il n'y a **ni Python, ni le code source, ni Git** : l'image vient de ghcr.io.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | nos PC + runners GitHub + un PC avec Docker | un cluster Kubernetes (sur site ou cloud) | le cloud Microsoft Azure |
| Ce qu'il faut installer ou payer | outils gratuits, Docker Desktop ; GitHub gratuit pour un petit projet | un cluster Kubernetes et son administration | abonnement Azure, paiement à l'usage (calcul, stockage) |
| Suivi des expériences | MLflow (local, `mlflow.db`) | Kubeflow Pipelines / intégration MLflow possible | intégré (workspace, runs, métriques) |
| Pipeline d'entraînement planifié | à la main ou via un workflow Actions planifié | Kubeflow Pipelines (DAG, planification) | pipelines Azure ML planifiables |
| Mise en service du modèle | image Docker + `docker compose` sur une machine | KServe sur Kubernetes, montée en charge | endpoints gérés (en ligne / batch) |
| Surveillance | journal, `/stats`, `drift.py` écrits par nous | à assembler (Prometheus, Grafana…) | monitoring et détection de dérive intégrés |
| Quand ça vaut la complexité | petite équipe, un modèle, un serveur | plusieurs modèles, équipe plateforme, Kubernetes déjà là | entreprise déjà sur Azure, besoins de conformité et d'échelle |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Notre chaîne actuelle : un seul modèle, peu d'utilisateurs, coût nul. On passerait à une plateforme quand il faudra plusieurs modèles, des réentraînements automatiques réguliers, plusieurs serveurs ou une forte disponibilité (Kubeflow si l'entreprise a déjà Kubernetes, Azure ML si elle est déjà sur Azure).

## 6. Décision : l'ADR 006

L'image est construite et publiée par la CI sur ghcr.io pour chaque tag `v*`, uniquement si les tests sont verts ; le PC de déploiement la télécharge avec `docker compose pull`, et le modèle arrive par l'artefact du même run (dossiers `models/` et `data/`). Pour revenir en arrière, on remet l'ancien tag dans la ligne `MAINTAI_IMAGE` du `.env` puis `docker compose up -d` : quelques secondes.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie, sur une machine neuve, que le code s'installe, respecte le style (ruff), que les données et le modèle se produisent, que les tests passent et que l'image Docker se construit. Elle ne vérifie pas que le modèle est bon sur les vraies données de production, ni que le service tourne bien une fois déployé, ni ce que les tests ne couvrent pas.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Un tag marque une version voulue et testée : on obtient des images numérotées (v0.5.0, v0.5.1) vers lesquelles on peut revenir, sans encombrer le registre d'une image par commit, et sans publier du travail en cours.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   De `secrets.GITHUB_TOKEN`, un jeton temporaire créé automatiquement par GitHub pour chaque run ; `permissions: packages: write` l'autorise à publier.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le troisième : la surveillance du modèle (journal des prédictions + `python -m maintai.drift`), qui compare les entrées reçues aux données d'entraînement. `/health` ne dit que « le service répond ».

## 8. Le rendu Git

- Dépôt personnel : https://github.com/marwaelomarialaoui/session-9 (pull requests #1 TP7, #2 version 0.5.1, tags `v0.5.0`, `v0.5.1`, `tp7`)
- Rendu du groupe : https://github.com/ZainaBelgas/Applications-intelligentes/tree/main/tp/TP7/marwa
- Tag final : `tp7`
