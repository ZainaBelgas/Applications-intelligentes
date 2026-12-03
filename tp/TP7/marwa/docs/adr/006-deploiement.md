# ADR 006 : déployer MaintAI depuis une image publiée sur ghcr.io

Date : [jj/mm/aaaa] · Auteurs : [noms]

## Contexte
Le chef de projet exige que la version en service soit une version testée, et qu'on puisse revenir à la précédente en une minute. Le PC de déploiement n'a ni Python ni le code source : il doit recevoir un service prêt à lancer.

## Options étudiées
1. **Cloner le dépôt et lancer `docker compose up --build` sur le PC de déploiement** : simple, mais l'image est construite sur place, sans garantie qu'elle corresponde au code testé ; il faut Git et tout le code sur la machine ; un retour arrière impose de reconstruire.
2. **Image publiée par la CI sur ghcr.io pour chaque tag `v*`, tirée par un `compose.yaml` minimal** : l'image n'est publiée que si le job `test` est vert ; la version est une ligne du `.env` (`MAINTAI_IMAGE`) ; mais il faut un registre (paquet public ou authentification) et le modèle doit être livré à part.
3. **Plateforme gérée (Azure ML, Kubeflow)** : déploiement, versions et surveillance intégrés, mais coût, compte cloud ou cluster Kubernetes, et complexité disproportionnée pour MaintAI aujourd'hui.

## Décision
Option 2. Un tag `v*` déclenche la CI : tests, puis `docker build` et `docker push` vers `ghcr.io/<propriétaire>/maintai:<tag>`. Sur le PC de déploiement, on copie le dossier `deploy/` (un `compose.yaml` qui ne construit rien), on écrit le `.env` à la main (`MAINTAI_IMAGE` et la clé d'API), et on dézippe l'artefact `maintai-modele` du même run (`models/` et `data/` à côté de `compose.yaml`), monté en lecture seule.

**Retour arrière :** remettre l'ancien tag dans `MAINTAI_IMAGE` (par ex. `...:v0.5.0`), puis `docker compose up -d`. Mesuré : [N] secondes entre la modification du `.env` et la réponse de l'API.

## Conséquences
- Facilité : seule une version testée peut être publiée ; changer ou annuler une version = une ligne du `.env` ; le PC de déploiement n'a besoin que de Docker.
- Coût : le paquet ghcr.io doit être public (ou il faut un `docker login`) ; le modèle voyage à part de l'image (artefact téléchargé à la main, gardé 90 jours par GitHub) : il faut veiller à prendre celui du même run que l'image ; le `.env` et la clé sont gérés à la main ; un seul PC, pas de redondance.
- À surveiller : `/health` (service), `docker compose logs api` et `/stats` (requêtes), `python -m maintai.drift` dans le conteneur (dérive des données).
