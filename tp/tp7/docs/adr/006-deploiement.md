# ADR 006 : déploiement de MaintAI par image GHCR et artefact de CI

Date : 03/12/2026 · Auteurs : Zainab Belgas (équipe : Marwa Elomari Alaoui, Amira Zahr, Chaimaa Ezzerag)

## Contexte

MaintAI doit tourner sur le PC d'un autre membre de l'équipe, qui n'a que Docker : ni Python, ni code source.
L'image Docker ne contient volontairement ni le modèle, ni les données, ni la clé API (décision du TP6) : il faut donc décider comment ces trois éléments arrivent sur la machine, et comment revenir à la version précédente si une mise à jour se passe mal.

## Options étudiées

1. **Construire l'image sur le PC de déploiement** (`git clone` puis `docker build`) : rien à publier, mais il faut le code source et un entraînement sur place ; deux machines peuvent alors faire tourner deux images différentes sous le même nom.
2. **Copier l'image à la main** (`docker save` / `docker load`, clé USB) : fonctionne hors ligne, mais aucune trace de la version déployée et rien n'est vérifié par la CI.
3. **Image publiée sur GHCR par la CI à chaque tag `v*`, modèle récupéré dans l'artefact `maintai-modele` du même run** : une seule source pour l'image, des versions nommées, un contenu testé avant publication.

## Décision

Nous retenons l'option 3.

- **L'image** est construite et publiée par le job `image` de `.github/workflows/ci.yml`, uniquement pour un tag `v*` et uniquement si le job `test` est vert. Son nom est `ghcr.io/zainabelgas/maintai:<tag>`. Le paquet est public : le PC de déploiement fait `docker pull` sans compte ni jeton.
- **Le modèle et les données de référence** viennent de l'artefact `maintai-modele` (dossiers `models/` et `data/`) téléchargé depuis la page du **même run** que l'image. Ils sont montés en lecture seule par `deploy/compose.yaml`.
- **La clé API** est écrite à la main dans un `.env` local, copié de `deploy/.env.example`. Elle ne passe ni par Git, ni par l'image, ni par l'artefact.
- **La version déployée** est une seule ligne du `.env` : `MAINTAI_IMAGE=ghcr.io/zainabelgas/maintai:<tag>`.

### Lien entre l'image et son artefact

| Tag | Commit | Run | Image (digest) | Artefact `maintai-modele` (MD5 de `model.joblib`) |
|---|---|---|---|---|
| `v0.5.0` | `2a03ccf` | [47102302889](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47102302889) | `sha256:8620bbfa…022e9c` | `6faa811008a12b3978b887d4a5c199a9` |
| `v0.5.1` | `a5b5e03` | [47104038033](https://github.com/ZainaBelgas/Applications-intelligentes/actions/runs/47104038033) | `sha256:d28918f1…0740d2` | `6faa811008a12b3978b887d4a5c199a9` |

Les deux runs produisent le même modèle (même empreinte, données `sensors.csv` identiques) : entre `v0.5.0` et `v0.5.1`, seule l'image change, donc `models/` et `data/` restent en place pendant la mise à jour et le retour arrière.
Règle pour la suite : si l'empreinte du modèle change entre deux tags, on range chaque artefact dans un dossier au nom du tag (`models-v0.5.2/`) et on change le dossier monté en même temps que `MAINTAI_IMAGE`.

### Procédure de retour arrière

1. Dans `.env` du PC de déploiement, remettre l'ancien tag : `MAINTAI_IMAGE=ghcr.io/zainabelgas/maintai:v0.5.0`.
2. `docker compose up -d` : Compose recrée les deux conteneurs avec l'ancienne image, déjà présente sur le disque.
3. Vérifier la version affichée en haut de `http://<IP>:8000/docs` et `GET /health` (`model_loaded: true`).
4. Si le modèle avait changé avec la version retirée, remettre aussi le dossier `models/` de l'artefact de l'ancien tag avant l'étape 2.

Répétée sur le PC de développement avec les images déjà téléchargées, la mise à jour `v0.5.0 → v0.5.1` puis le retour `v0.5.1 → v0.5.0` ont pris 12,0 s chacun, jusqu'à ce que `/docs` réponde avec la bonne version.

## Conséquences

- **Facilité** : le PC de déploiement n'a besoin que de Docker et de quatre éléments (`compose.yaml`, `.env`, `models/`, `data/`). Une version est un tag Git, une image et un run : on sait toujours quel code tourne.
- **Retour arrière rapide** tant que l'ancienne image est sur le disque ; il ne faut donc pas faire `docker image prune -a` sur le PC de déploiement, et il ne faut jamais republier un tag existant avec un autre contenu.
- **Coupure de service** : `docker compose up -d` arrête l'ancien conteneur avant de démarrer le nouveau, l'API ne répond pas pendant une dizaine de secondes. Acceptable pour un TP, pas pour une usine en production.
- **Le journal `logs/predictions.jsonl` survit** aux changements d'image (dossier monté) : la mesure de dérive continue d'une version à l'autre, mais il faut l'archiver quand on change de modèle, sinon on compare d'anciens relevés à une nouvelle référence.
- **À surveiller** : les artefacts GitHub expirent (90 jours par défaut), alors que l'image reste sur GHCR. Pour une version gardée longtemps, il faudra conserver le modèle ailleurs (MLflow ou un stockage DVC, déjà utilisés au TP5).
- **Paquet public** : pratique pour le TP, mais l'image expose le code. Avec un vrai client, le paquet serait privé et le PC de déploiement ferait `docker login` avec un jeton en lecture seule.
