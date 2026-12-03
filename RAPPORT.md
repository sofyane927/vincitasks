# Rapport de TP · Chaîne CI/CD de VinciTasks

| | |
|---|---|
| **Étudiant** | Sofyane Ikich |
| **Formation** | Mastère DevOps · Sup de Vinci 2026-2027 |
| **Module** | CI/CD – M1 |
| **Dépôt** | https://github.com/sofyane927/vincitasks |
| **Modalité** | Individuel |

## Sommaire

1. [Contexte](#contexte)
2. [Jour 1 · Contrôle des changements et premier pipeline CI](#jour-1--contrôle-des-changements-et-premier-pipeline-ci)
   - [TP 1A · Dépôt et règles de contribution](#tp-1a--dépôt-et-règles-de-contribution)
   - [TP 1B · Premier pipeline d'intégration continue](#tp-1b--premier-pipeline-dintégration-continue)
   - [TP 1C · Industrialisation du pipeline](#tp-1c--industrialisation-du-pipeline)
   - [Bonus · Hook pre-commit](#bonus--hook-pre-commit)
   - [Difficultés rencontrées (jour 1)](#difficultés-rencontrées-jour-1)
3. [Jour 2 · Artefacts, versionnement et déploiement continu](#jour-2--artefacts-versionnement-et-déploiement-continu)
   - [TP 2A · Construire et publier l'image](#tp-2a--construire-et-publier-limage)
   - [TP 2B · Déploiement continu en recette et en production](#tp-2b--déploiement-continu-en-recette-et-en-production)
   - [TP 2C · Release versionnée et retour arrière](#tp-2c--release-versionnée-et-retour-arrière)
   - [Bonus · docker-compose et Kubernetes](#bonus--docker-compose-et-kubernetes)
   - [Difficultés rencontrées (jour 2)](#difficultés-rencontrées-jour-2)
4. [Bilan des jours 1 et 2](#bilan-des-jours-1-et-2)
5. [Jour 3 · Sécurité dans le pipeline](#jour-3--sécurité-dans-le-pipeline-secrets-sast-sca)
   - [TP 3A · Chasse aux secrets et durcissement](#tp-3a--chasse-aux-secrets-et-durcissement)
   - [TP 3B · Pipeline de sécurité](#tp-3b--pipeline-de-sécurité)
   - [TP 3C · Remédiation, non-régression et conformité](#tp-3c--remédiation-non-régression-et-conformité)
   - [Matrice de conformité PSSI](#matrice-de-conformité-pssi)
   - [Difficultés rencontrées (jour 3)](#difficultés-rencontrées-jour-3)
6. [Jour 4 · DAST, IAST et performance du pipeline](#jour-4--dast-iast-et-performance-du-pipeline)
   - [DAST avec OWASP ZAP](#dast-avec-owasp-zap-étapes-1-et-2)
   - [IAST pédagogique](#iast-pédagogique-étape-3)
   - [Performance du pipeline](#performance-du-pipeline-étape-4)
   - [Indicateurs DORA et SLO](#indicateurs-dora-et-slo-étape-5)
   - [Analyse de cause d'un échec](#analyse-de-cause-dun-échec-étape-6)
   - [Difficultés rencontrées (jour 4)](#difficultés-rencontrées-jour-4)
7. [Conclusion](#conclusion)

## Contexte

VinciTasks est une API de gestion de tâches écrite en Python (Flask). Au départ, le code était poussé directement sur la branche principale, sans revue ni test automatique, ce qui avait causé deux incidents de production.

L'objectif des deux premiers jours est de construire une chaîne CI/CD complète : aucune modification n'entre dans `main` sans revue ni tests, et chaque fusion produit une image Docker versionnée, déployée automatiquement en recette puis en production après approbation, avec une procédure de retour arrière éprouvée.

---

## Jour 1 · Contrôle des changements et premier pipeline CI

### TP 1A · Dépôt et règles de contribution

#### Règles de contribution (PR #1)

- **`.github/CODEOWNERS`** désigne le responsable de chaque partie du code : `@sofyane927` pour l'ensemble du dépôt, et explicitement pour `/.github/workflows/`, car une modification des pipelines peut contourner tous les contrôles.
- **`.github/pull_request_template.md`** impose une structure à chaque PR : *Pourquoi*, *Quoi*, *Comment tester* (tests, CI au vert) et *Impact sécurité* (aucun secret, dépendances justifiées). Ce modèle a été utilisé dans les PR suivantes.

#### Protection de la branche `main`

Ruleset `protect-main`, actif sur la branche par défaut :

| Règle | Réglage | Risque couvert |
|---|---|---|
| Restrict deletions | Activé | Suppression accidentelle ou malveillante de la branche principale |
| Block force pushes | Activé | Réécriture de l'historique et disparition de code déjà validé |
| Require a pull request before merging | Activé, 0 approbation (voir ci-dessous) | Code envoyé en production sans passer par une revue ni par la CI |
| Dismiss stale pull request approvals | Activé | Code ajouté après la relecture, donc fusionné sans avoir été relu |
| Require review from Code Owners | Activé | Modification d'une zone sensible (les workflows) sans l'accord de son responsable |
| Require conversation resolution | Activé | Remarque de relecture ignorée au moment de la fusion |
| Require status checks to pass | Activé au TP 1C | Fusion d'un code qui ne passe pas le lint ou les tests |
| Liste de contournement (bypass) | Vide | Personne, propriétaire compris, ne peut passer outre les règles |

**Choix : 0 approbation obligatoire.** Je travaille seul sur le dépôt, et GitHub n'autorise pas l'auteur d'une PR à l'approuver. Conformément à l'énoncé, la relecture a été faite par un camarade (hm-950) en commentaire. La règle *Require review from Code Owners* prendra tout son sens en équipe, quand l'auteur d'une modification ne sera pas le propriétaire du code concerné.

#### Preuve du refus de push direct

Un `git push` direct sur `main` est refusé par GitHub (`GH013: Repository rule violations`, « Changes must be made through a pull request ») :

![Refus du push direct](refus-push-direct.png)

#### Première PR fonctionnelle : champ priorité (PR #2)

Ajout d'un champ `priority` (valeurs `basse`, `normale`, `haute`, valeur par défaut `normale`) sur la branche `feat/priorite-taches` :

- `app/db.py` : colonne `priority TEXT NOT NULL DEFAULT 'normale'` ;
- `app/routes.py` : lecture du champ, validation (réponse **400** si la valeur est inconnue), ajout dans `_to_dict` ;
- `tests/test_tasks.py` : deux tests, `test_default_priority` (priorité `normale` par défaut) et `test_invalid_priority` (valeur `urgente` refusée avec le code 400).

Commits au format *Conventional Commits* : `feat: ajout du champ priorite`, puis `test: ajout des tests sur la priorite des taches`. La PR utilise le modèle (cases *Tests unitaires* et *Aucun secret* cochées) et a été relue et commentée par hm-950 avant la fusion.

### TP 1B · Premier pipeline d'intégration continue

Le workflow `.github/workflows/ci.yml` se déclenche sur chaque push et chaque PR vers `main`, avec la seule permission `contents: read`. Il installe les dépendances, lance `ruff check .` puis `pytest --junitxml=rapport-tests.xml`.

**Première exécution :** durée totale du job **8 s**, dont **4 s** pour l'étape `pip install`.

#### Analyse de l'échec volontaire

`test_health` a été modifié pour attendre `"status" == "ko"`. La CI a échoué, et la cause apparaît directement dans les logs :

```
AssertionError: assert 'ok' == 'ko'   (tests/test_tasks.py:4)
1 failed, 7 passed
```

La modification a ensuite été annulée (retour à `"ok"`, voir les difficultés rencontrées) et le pipeline est repassé au vert.

**Délai de détection :** une vingtaine de secondes entre le push et l'apparition de la croix rouge (l'exécution CI a duré 15 s). Ce délai est déterminant pour l'équipe : plus une erreur est signalée tôt, moins elle coûte à corriger. Le développeur a encore le contexte en tête, personne n'a construit de code par-dessus, et le code défaillant n'atteint jamais la branche principale.

### TP 1C · Industrialisation du pipeline

#### Structure du workflow

| Élément | Mise en œuvre | Intérêt |
|---|---|---|
| Job `lint` | `Lint (ruff)` | Rejeter rapidement un code mal écrit, avant de lancer les tests |
| Job `test` | `needs: lint`, matrice Python **3.11** et **3.12**, `fail-fast: false` | Garantir le fonctionnement sur les deux versions supportées ; voir le résultat des deux même si l'une échoue |
| Artefact JUnit | `actions/upload-artifact@v4` avec `if: always()` (`rapport-tests-py3.11`, `rapport-tests-py3.12`) | Conserver le rapport de tests, surtout en cas d'échec |
| Cache pip | `cache: pip`, clé basée sur `requirements-dev.txt` | Accélérer l'installation des dépendances |
| `concurrency` | `group: ci-${{ github.ref }}`, `cancel-in-progress: true` | Annuler une exécution devenue obsolète quand un nouveau commit arrive sur la même branche |
| Badge | En tête du `README.md` | Rendre l'état de la CI visible au premier coup d'œil |

#### Mesures du cache pip

Job `Tests (Python 3.12)`, étape « Installer les dépendances » :

| Exécution | Durée de `pip install` |
|---|---|
| Sans cache (TP 1B) | 4 s |
| Cache activé, premier passage (cache vide, enregistré en fin de job) | 4 s |
| Cache activé, second passage (`Cache restored from key`) | 3 s |

Le premier passage ne gagne rien : le cache est encore vide et n'est enregistré qu'à la fin du job. Au second passage, pip réutilise les paquets déjà téléchargés et l'installation passe de 4 à 3 s, soit environ 25 % de moins.

Le gain est faible ici, car VinciTasks n'a que quelques dépendances légères, et des mesures à la seconde près varient d'une exécution à l'autre. Sur un projet aux dépendances nombreuses ou lourdes, le cache fait gagner plusieurs dizaines de secondes par job. Multiplié par le nombre de jobs de la matrice et de pushs quotidiens, il accélère nettement le retour d'information et réduit la consommation de minutes CI. La clé étant calculée sur `requirements-dev.txt`, toute modification des dépendances crée un nouveau cache.

#### Pipeline obligatoire avant fusion

Règles ajoutées au ruleset de `main` :

- **Require status checks to pass**, avec `Lint (ruff)`, `Tests (Python 3.11)` et `Tests (Python 3.12)` : aucun code ne peut être fusionné si le lint ou les tests échouent, sur l'une ou l'autre version de Python ;
- **Require branches to be up to date before merging** : la PR doit être testée sur la dernière version de `main`, pour éviter que deux PR validées séparément ne cassent `main` une fois combinées.

**Preuve du blocage :** sur une PR où `test_health` est volontairement cassé (PR #6), les deux jobs de test échouent (`Required checks failing`) et le bouton **Merge pull request** est grisé. La PR a été fermée sans être fusionnée.

![PR bloquée par les checks obligatoires](pr-bloquee.png)

### Bonus · Hook pre-commit

Le fichier `.pre-commit-config.yaml` lance ruff (version 0.7.4, identique à la CI) avant chaque commit. Une erreur de lint est ainsi détectée sur le poste du développeur, avant même le push.

- Activation, une fois par poste : `pip install pre-commit`, puis `pre-commit install`.
- Vérification avec `pre-commit run --all-files` : `ruff ... Passed` sur le code actuel. Sur un fichier contenant un import inutilisé, le hook échoue (`Failed`, règle `F401`) et bloque le commit.

Le hook ne remplace pas la CI : il peut être contourné (`git commit --no-verify`) ou ne pas être installé. La CI reste le contrôle obligatoire avant la fusion.

### Difficultés rencontrées (jour 1)

| Problème | Cause | Solution |
|---|---|---|
| Premier `git push` refusé (`Permission denied (publickey)`) | Aucune clé SSH configurée | Génération d'une clé ed25519 et ajout de la clé publique dans GitHub |
| Ruff en échec (règle `W292`) | Absence de saut de ligne en fin de fichier | Correction avec `ruff check . --fix` |
| Le workflow n'était pas pris en compte | Faute de frappe dans le dossier (`worflows` au lieu de `workflows`) | Renommage du dossier |
| `git revert HEAD` sans effet | L'éditeur Vim s'est ouvert et a été quitté sans valider | Retour à `"ok"` commité manuellement |

---

## Jour 2 · Artefacts, versionnement et déploiement continu

### TP 2A · Construire et publier l'image

#### Dockerfile

| Exigence | Mise en œuvre | Justification |
|---|---|---|
| Multi-stage | Étape `build` qui installe les dépendances dans `/install` ; l'image finale ne copie que ce résultat | Aucun cache ni outil de build dans l'image livrée |
| Image de base | `python:3.12-slim` | Moins de paquets, donc une image plus légère et moins de vulnérabilités potentielles |
| Utilisateur non root | UID `10001` | Si l'application est compromise, l'attaquant n'a pas les droits root dans le conteneur |
| Serveur | `gunicorn -b 0.0.0.0:8000 wsgi:app` | Serveur de production, contrairement au serveur de développement de Flask |
| Version | Argument de build `APP_VERSION` recopié en variable d'environnement | `/health` indique quelle version tourne réellement |
| Base de données | `VINCITASKS_DB=/tmp/vincitasks.db` | Seul emplacement accessible en écriture à l'utilisateur non root |
| Santé | `HEALTHCHECK` qui appelle `/health` (en Python, l'image slim ne contenant pas `curl`) | Docker sait si l'application répond, pas seulement si le processus tourne |
| Cache des couches | `requirements.txt` copié et installé avant le code | Une modification du code ne relance pas l'installation des dépendances |

Le `.dockerignore` exclut notamment `.git`, `.venv`, `tests`, `*.db`, les caches et la documentation.

**Test en local :** `/health` renvoie `{"status":"ok","version":"0.0.1-local"}`, `docker exec vt id` affiche `uid=10001(vincitasks)` et le healthcheck passe à l'état `healthy`.

#### Taille des images

| Image de base | Taille (`docker images`) |
|---|---|
| `python:3.12-slim` | 132 Mo |
| `python:3.12` (complète) | 1,12 Go |

L'image slim est environ 8,5 fois plus légère : elle se télécharge et se déploie plus vite, et elle ne contient pas les outils inutiles en production (compilateurs, bibliothèques système), ce qui réduit la surface d'attaque.

#### Publication sur GHCR

Le workflow `cd.yml` construit et publie l'image sur `ghcr.io/sofyane927/vincitasks` à chaque fusion dans `main` et à chaque tag `v*.*.*` :

- permissions du job `image` limitées à `contents: read` et `packages: write` ;
- Buildx (`docker/setup-buildx-action@v3`) et connexion à GHCR avec le jeton temporaire `GITHUB_TOKEN`, sans aucun secret écrit en clair ;
- tags calculés par `docker/metadata-action@v5` : `type=sha` et `type=semver,pattern={{version}}` ;
- `APP_VERSION` transmise en `build-args` ;
- cache de build `type=gha` (`mode=max`), qui évite de reconstruire les couches inchangées.

#### Première version : v1.0.0

Après le tag annoté `v1.0.0`, le package porte les tags `1.0.0` et `sha-4b6a7f9`. L'image tirée depuis GHCR répond `{"status":"ok","version":"1.0.0"}`.

Digest de l'image 1.0.0 :
`sha256:19f563cac62cc63fa777a7f78ba97d58b29a537f542d3cea2b21c741045a3ac0`

**Tag ou digest ?** Un tag (`1.0.0`, `sha-4b6a7f9`) est une étiquette lisible mais mobile : il peut être déplacé vers une autre image et ne garantit donc pas ce qui sera déployé. Un digest est l'empreinte SHA-256 du contenu de l'image : il est immuable et désigne toujours exactement la même image, c'est pourquoi on déploie par digest. Ici, les tags `1.0.0` et `sha-4b6a7f9` pointent d'ailleurs vers le même digest, puisqu'il s'agit de la même image.

### TP 2B · Déploiement continu en recette et en production

#### Environnements

| Environnement | Règles de protection | Justification |
|---|---|---|
| `recette` | Aucune approbation ; branches autorisées : `main` et tags `v*` | Déploiement automatique pour vérifier rapidement chaque version, uniquement à partir de code validé |
| `production` | **Required reviewers** : sofyane927 ; branches autorisées : `main` et tags `v*` | Aucune mise en production sans décision humaine, et jamais depuis une branche de travail |

**Choix : Prevent self-review non activé.** Travaillant seul, j'aurais été dans l'impossibilité d'approuver mes propres déploiements. L'énoncé prévoit de l'activer en binôme.

#### Pipeline de déploiement

`cd.yml` enchaîne trois jobs : `image`, puis `deploy-recette`, puis `deploy-production`.

- **Sorties du job `image`** : la version (`steps.meta.outputs.version`) et la référence immuable `ghcr.io/sofyane927/vincitasks@sha256:...` (sortie `digest` de `build-push-action`).
- **Déploiement par digest** (`scripts/deploy.sh`) : on installe exactement l'image construite, même si un tag est déplacé entre-temps.
- **Test de fumée** (`scripts/smoke-test.sh`) : il interroge `/health` jusqu'à 20 fois, toutes les 2 secondes, et échoue si l'application ne répond pas ou si la version qui répond n'est pas celle attendue. Testé en local : version `1.0.0` attendue, succès ; version `9.9.9` attendue, échec `Version inattendue`.
- **Permissions minimales** : `contents: read` et `packages: write` pour `image` ; `contents: read` (lecture des scripts) et `packages: read` (téléchargement de l'image) pour les déploiements ; aucune permission par défaut (`permissions: {}`).
- **Aucun secret en clair** : seul le jeton temporaire `GITHUB_TOKEN` est utilisé.
- **Prévention des injections** : les valeurs issues du workflow sont transmises aux scripts par variables d'environnement, jamais insérées directement dans les commandes.
- **Compatibilité Windows/Linux** : `.gitattributes` force les scripts `.sh` en fins de ligne LF, sans quoi ils échoueraient sur le runner Linux.
- **Traçabilité** : le job de production écrit un résumé dans `$GITHUB_STEP_SUMMARY` (image, version, commit, auteur).

#### Déroulé complet (fusion de la PR #10)

| Étape | Durée | Horaire (UTC) |
|---|---|---|
| Construire et publier l'image | 27 s | 13:49:52 → 13:50:19 |
| Déployer en recette (automatique) | 13 s | 13:50:25 → 13:50:38 |
| Attente d'approbation | environ 5 min | 13:50:38 → 13:55:35 |
| Déployer en production | 14 s | 13:55:35 → 13:55:49 |

Le déploiement en production a été approuvé par sofyane927 avec le commentaire « Recette OK, je valide la mise en production ». Image déployée : `ghcr.io/sofyane927/vincitasks@sha256:5ff00a62aaf0231fb64e2d87e9bcebcc7f4aa941a486e0071d89f4d16d4f8359` (version `sha-7fd3e5f`).

L'automatisation est rapide (moins d'une minute de travail machine) : l'essentiel du délai vient de la décision humaine, ce qui est voulu pour la production.

Attente d'approbation avant la production :

![Attente d'approbation](attente-approbation.png)

Résumé du déploiement en production :

![Résumé du déploiement](resume-deploiement.png)

Pipeline complet terminé :

![Pipeline complet](pipeline-complet.png)

### TP 2C · Release versionnée et retour arrière

#### Release automatique v1.1.0

Le job `release` de `cd.yml` ne s'exécute que sur les tags (`if: startsWith(github.ref, 'refs/tags/v')`), après la production, avec la seule permission `contents: write`. Il lance `gh release create "$GITHUB_REF_NAME" --generate-notes --verify-tag`.

Après le tag `v1.1.0`, le pipeline a enchaîné image, recette, approbation, production, puis release. La release est publiée avec des notes générées automatiquement à partir des PR : https://github.com/sofyane927/vincitasks/releases/tag/v1.1.0. Sur `main`, le job `release` est bien ignoré (`skipped`).

**Pourquoi un incrément mineur (1.0.0 → 1.1.0) ?** Selon le versionnement sémantique (MAJEUR.MINEUR.CORRECTIF), on incrémente le numéro mineur lors de l'ajout d'une fonctionnalité **rétrocompatible**. Le champ `priorite` est une nouveauté, mais il est facultatif et vaut `normale` par défaut : un client qui crée des tâches sans ce champ fonctionne exactement comme avant. Il ne s'agit donc ni d'un simple correctif (incrément correctif), ni d'un changement cassant (incrément majeur).

#### Workflow de retour arrière

`rollback.yml` se lance manuellement (`workflow_dispatch`) avec une entrée obligatoire `version`. Le job :

1. s'exécute dans l'environnement `production`, donc **avec approbation obligatoire** ;
2. vérifie le format de la version (`X.Y.Z`) ;
3. tire l'image `ghcr.io/sofyane927/vincitasks:<version>` et **échoue explicitement**, avec un message clair, si elle n'existe pas ;
4. récupère le digest de cette image et la déploie **par digest** ;
5. lance le test de fumée sur la version demandée, puis écrit un résumé.

#### Exercice d'incident : retour de 1.1.0 à 1.0.0

Scénario : la version 1.1.0 est déclarée défectueuse par le support ; il faut revenir à la 1.0.0.

| Événement | Heure (UTC) |
|---|---|
| Décision de revenir à 1.0.0 (lancement de *Rollback production*) | 14:15:25 |
| Demande d'approbation affichée | 14:15:27 |
| Approbation (« Incident 1.1.0 : retour arrière vers 1.0.0 validé ») | environ 14:16:03 |
| Début du job | 14:16:04 |
| Test de fumée réussi (la version `1.0.0` répond) | 14:16:16 |

**Temps de restauration mesuré : 51 secondes**, de la décision au test de fumée réussi.

| Phase | Durée | Part du total |
|---|---|---|
| Attente de l'approbation humaine | environ 37 s | plus de 70 % |
| Démarrage du runner et récupération du code | environ 5 s | environ 10 % |
| Téléchargement de l'image, déploiement, test de fumée | 2 s + 1 s + 2 s | environ 10 % |

L'image redéployée a le digest `sha256:19f563cac62c…3ac0`, identique à celui de la 1.0.0 publiée au TP 2A : c'est exactement la même image qui est revenue en production.

**Pistes pour réduire ce temps :**

1. **Raccourcir l'attente de l'approbation**, qui représente la plus grande part du délai : désigner plusieurs approbateurs d'astreinte sur l'environnement `production`, ou prévoir un environnement dédié au retour arrière vers une version déjà validée, avec une approbation allégée.
2. **Supprimer le redéploiement** : conserver l'ancienne version active à côté de la nouvelle (déploiement *blue/green*). Le retour arrière se résume alors à rebasculer le trafic, ce qui est quasi instantané. Le retour arrière peut aussi être déclenché **automatiquement** si le test de fumée échoue après un déploiement.

Ce chiffre ne couvre que l'intervalle entre la décision et la restauration. Dans un incident réel, il faut y ajouter le temps de **détection** : une supervision avec alertes sur `/health` réduirait aussi ce délai.

![Retour arrière réussi](rollback-reussi.png)

### Bonus · docker-compose et Kubernetes

#### docker-compose

Le fichier `docker-compose.yml` construit et lance VinciTasks en une commande (`docker compose up -d --build`, puis `docker compose down`). Vérifié en local : `/health` renvoie `{"status":"ok","version":"0.0.0-compose"}`, le conteneur est `healthy` et tourne avec l'utilisateur 10001.

#### Manifestes Kubernetes

Le dossier `k8s/` contient :

- **`deployment.yaml`** : 2 réplicas de l'image **référencée par digest** (version 1.0.0).
  - Stratégie **RollingUpdate** avec `maxUnavailable: 0` et `maxSurge: 1` : les pods sont remplacés un par un, sans jamais descendre sous 2 pods prêts, donc sans interruption de service.
  - **readinessProbe** sur `/health` : aucun trafic n'est envoyé à un pod tant qu'il n'est pas prêt. Une **livenessProbe** redémarre un pod qui ne répond plus.
  - Sécurité : utilisateur non root (10001), pas d'élévation de privilèges, toutes les capacités Linux retirées, limites CPU et mémoire.
- **`service.yaml`** : un Service `ClusterIP` qui expose les pods sur le port 80 et répartit le trafic entre eux.

**Limites :** faute de cluster Kubernetes disponible, les manifestes n'ont pas été appliqués (seule la syntaxe YAML a été vérifiée). Par ailleurs, la base SQLite est stockée dans `/tmp`, donc propre à chaque pod et perdue à chaque redémarrage : en production réelle, une base de données partagée (par exemple PostgreSQL) serait nécessaire.

### Difficultés rencontrées (jour 2)

| Problème | Cause | Solution |
|---|---|---|
| L'environnement `production` ne demandait pas d'approbation | Le reviewer avait été saisi sans être sélectionné dans la liste, la règle n'était pas enregistrée | Vérification de la configuration via l'API GitHub avant la fusion, puis correction ; sans cela, la production aurait été déployée sans contrôle humain |
| Journal du test de fumée trompeur (`curl: (56) Connection reset by peer`) alors que l'étape réussissait | L'application met une à deux secondes à démarrer et le script fourni n'affichait rien en cas de succès | Le script affiche désormais chaque nouvel essai et le succès (PR #15), par exemple `Test de fumée OK (essai 2) : {"status":"ok","version":"sha-89829f2"}` |
| Chaque fusion dans `main` relance le déploiement, y compris pour de la documentation | Le CD se déclenche sur tout push dans `main` | Après l'incident, les déploiements en production suivants (rapport, bonus, correctif du journal) ont été **refusés** pour maintenir la 1.0.0 ; amélioration possible : `paths-ignore` sur la documentation |
| Manifestes Kubernetes non testables | Aucun cluster disponible | Limite indiquée dans le rapport ; syntaxe vérifiée uniquement |

---

## Bilan des jours 1 et 2

À l'issue des deux premiers jours, la chaîne CI/CD de VinciTasks garantit que :

- **aucun code n'entre dans `main` sans PR, relecture et CI au vert** (lint et tests sur Python 3.11 et 3.12) ;
- **chaque fusion produit une image Docker versionnée et traçable** (tags `sha` et semver, digest immuable) ;
- **chaque version est déployée automatiquement en recette**, puis **en production après approbation humaine**, avec un test de fumée qui vérifie la version réellement en service ;
- **un retour arrière est possible en moins d'une minute**, mesuré lors d'un exercice d'incident.

**Point d'attention identifié pour le jour 3 :** le fichier `app/config.py` du code de départ contient des valeurs sensibles écrites en dur (`SECRET_KEY` et clés d'accès au stockage). Elles devront être retirées du code et gérées comme des secrets (traité au TP 3A).

---

## Jour 3 · Sécurité dans le pipeline (secrets, SAST, SCA)

Le RSSI a publié la PSSI applicable aux développements (annexe A de l'énoncé, règles R1 à R10) et soupçonne la présence de secrets et de vulnérabilités dans le code. L'objectif est de démontrer que le pipeline applique automatiquement ces règles et en produit la preuve.

### TP 3A · Chasse aux secrets et durcissement

#### Inventaire des secrets (étape 1)

Analyse de **tout l'historique Git** avec gitleaks 8.21.2 (`gitleaks git -v`, 33 commits analysés) : **2 secrets détectés**, tous introduits par le commit `472af75` (import du code de départ).

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:9` | `aws-access-token` | **Vrai secret** | `STORAGE_ACCESS_KEY_ID` : préfixe `AKIA` suivi de 16 caractères, format exact d'un identifiant de clé d'accès AWS. Associé à la clé secrète de la ligne 10, il donne accès au stockage. |
| `app/config.py:10` | `generic-api-key` | **Vrai secret** | `STORAGE_SECRET_ACCESS_KEY` : chaîne aléatoire de 40 caractères à forte entropie, clé secrète de la paire précédente. C'est l'élément le plus critique. |

Aucun faux positif. Un troisième secret, **non détecté par gitleaks**, est présent ligne 8 : `SECRET_KEY = "vinci-super-secret-key-2026"`, la clé de signature de Flask (elle permettrait de forger des cookies de session). Les valeurs du code de départ sont fictives, mais elles sont traitées comme de vrais secrets, conformément à la règle R1.

**Comparaison avec bandit** (`bandit -r app wsgi.py`, alertes `B105 hardcoded_password_string`) :

| Secret | gitleaks | bandit B105 |
|---|---|---|
| `SECRET_KEY` (ligne 8) | Non détecté | Détecté (sévérité Low) |
| `STORAGE_ACCESS_KEY_ID` (ligne 9) | Détecté (`aws-access-token`) | Non détecté |
| `STORAGE_SECRET_ACCESS_KEY` (ligne 10) | Détecté (`generic-api-key`) | Détecté (sévérité Low) |

**Les deux outils ne trouvent pas les mêmes choses, car ils ne cherchent pas de la même façon :**

- **gitleaks** recherche des **formats de secrets connus** (expressions régulières par fournisseur : AWS, GitHub, etc.) et des chaînes à **forte entropie**, dans tous les fichiers texte et dans **tout l'historique Git**. Il trouve l'identifiant `AKIA...` grâce à son format, mais pas `vinci-super-secret-key-2026`, trop lisible pour être repéré par l'entropie.
- **bandit** analyse le **code Python actuel** (arbre syntaxique) et signale une chaîne littérale affectée à une variable dont le **nom** évoque un mot de passe (`secret`, `password`, `token`...). Il trouve `SECRET_KEY` grâce à son nom, mais pas `STORAGE_ACCESS_KEY_ID`, dont le nom ne contient aucun de ces mots. Il ne voit pas l'historique.

Les deux outils sont donc **complémentaires**. On note aussi que bandit classe ces alertes en sévérité *Low* : avec la règle R4 (blocage à partir de la sévérité moyenne), elles ne bloqueraient pas le pipeline, d'où l'intérêt d'un outil dédié aux secrets. bandit a par ailleurs signalé trois autres anomalies (`B104` dans `wsgi.py`, `B608` et `B506` dans `app/routes.py`), qui relèvent de l'analyse statique de la suite du TP.

#### Procédure de remédiation (étape 2)

Procédure qu'appliquerait l'équipe si ces secrets étaient réels, rédigée avant toute modification du code :

1. **Révoquer et remplacer immédiatement les secrets (en premier).** Le dépôt est public : un secret publié est considéré comme compromis dès sa publication, car des robots analysent GitHub en continu. On désactive la clé d'accès au stockage (console IAM), on en génère une nouvelle, et on génère une nouvelle `SECRET_KEY` (ce qui invalide toutes les sessions en cours). La PSSI (R1) impose la révocation sous 24 heures. Supprimer le secret du code sans le révoquer ne protège de rien.
2. **Stocker les nouveaux secrets dans un gestionnaire dédié** (secrets d'environnement GitHub, ou coffre de type Vault) et redéployer avec la nouvelle configuration (R7).
3. **Prévenir** : le **RSSI** (obligatoire selon la PSSI), le responsable technique et l'équipe, le propriétaire du compte cloud concerné. Si des données personnelles ont pu être consultées, le **DPO**, qui décide d'une éventuelle notification à la CNIL (72 heures au titre du RGPD).
4. **Vérifier l'absence d'usage frauduleux** depuis la date de publication (commit du 30/11/2026) : journaux d'audit du fournisseur cloud (par exemple CloudTrail filtré sur l'identifiant de clé : appels d'API, adresses IP et régions inhabituelles, création de ressources, lecture ou téléchargement de fichiers), facture et alertes de consommation, journaux applicatifs (sessions ou actions anormales). En cas d'usage suspect, la procédure devient une gestion d'incident de sécurité.
5. **Retirer les secrets du code et empêcher la récidive** : lecture depuis l'environnement, gitleaks en CI et en pre-commit, *push protection* de GitHub.
6. **Faut-il réécrire l'historique Git ?**
   - *Avantages* : le secret disparaît des futurs clones, l'historique respecte la lettre de la règle R1, et les outils ne le signalent plus.
   - *Risques* : tous les identifiants de commits changent, ce qui impose un **push forcé sur `main`** (interdit par nos règles, donc une dérogation R8 validée par le RSSI), casse les clones, forks et PR ouvertes de l'équipe, et rompt la traçabilité (tags, releases et images `sha-...` liés aux anciens commits).
   - *Ce que cela ne résout pas* : le secret a déjà pu être copié (forks, clones, caches, robots), et GitHub peut garder les anciens commits accessibles par leur identifiant. **La réécriture ne remplace jamais la révocation**, qui reste la seule mesure efficace.
   - *Décision* : pas de réécriture. Les secrets étant révoqués, ils n'ont plus de valeur ; leurs empreintes sont déclarées dans `.gitleaksignore` avec la date de révocation. Une réécriture (avec `git filter-repo`) ne serait envisagée que pour une donnée impossible à révoquer, par exemple une donnée personnelle.
7. **Tracer l'incident** : compte rendu, chronologie et actions correctives, conservés au moins 90 jours (R10).

#### Externalisation des secrets (étape 3)

- `app/config.py` : chaque valeur en dur est remplacée par `os.environ.get("NOM", "")`. Il ne reste aucune alerte `B105` dans bandit.
- Secret d'environnement `SECRET_KEY` ajouté à l'environnement `production` (*Settings › Environments › production › Add secret*), avec une valeur aléatoire forte.
- `scripts/deploy.sh` transmet la variable au conteneur avec `-e SECRET_KEY`, sans jamais l'écrire en clair. Les jobs `deploy-production` (`cd.yml`) et `rollback` (`rollback.yml`) la reçoivent via `env: SECRET_KEY: ${{ secrets.SECRET_KEY }}`. Elle n'est disponible que dans ces jobs, après approbation de la production.
- Les 8 tests passent toujours.
- **Preuve en production** : lors du déploiement qui a suivi la fusion (approuvé avec le commentaire « Correctif de sécurité : secrets externalisés, déploiement validé »), le journal affiche `SECRET_KEY: ***`. GitHub masque automatiquement la valeur, qui n'apparaît nulle part en clair. Le test de fumée est passé (`Test de fumée OK (essai 2) : {"status":"ok","version":"sha-ddd4926"}`).

#### gitleaks en CI et en pre-commit (étape 4)

**Workflow `security.yml`**, job `Secrets (gitleaks)` : récupération de tout l'historique (`fetch-depth: 0`), déclenché sur chaque PR, chaque push sur `main`, manuellement et chaque lundi. Commentaires sur les PR désactivés pour ne pas donner de droit d'écriture (permissions `contents: read` et `pull-requests: read` uniquement).

**Le job échoue-t-il alors que les secrets ont été retirés ?** Oui, dès qu'il analyse tout l'historique. Retirer un secret du code crée un nouveau commit, mais **n'efface pas les commits précédents** : le commit `472af75` contient toujours les valeurs, et gitleaks les retrouve. Sans `.gitleaksignore`, l'analyse complète de l'historique échoue (2 secrets, 33 commits analysés). Sur une PR, en revanche, l'action n'analyse que les nouveaux commits de la PR (4 commits pour la PR #17), d'où un résultat vert qui ne prouve rien sur l'historique.

Le fichier **`.gitleaksignore`** liste les empreintes (`Fingerprint`) des 2 secrets révoqués, avec un commentaire indiquant la date de révocation (2026-12-02). Résultat de l'analyse complète lancée manuellement sur `main` après fusion : **37 commits analysés, `no leaks found`**. Tout nouveau secret, lui, reste détecté.

**Hook pre-commit** : le hook `gitleaks` est ajouté à `.pre-commit-config.yaml` (en plus de ruff), puis activé avec `pre-commit install`. Tentative de commit d'un faux jeton GitHub (`ghp_` suivi de 36 caractères aléatoires) :

```
$ git commit -m "test: faux jeton"
ruff.....................................................................Passed
Detect hardcoded secrets.................................................Failed
- hook id: gitleaks
- exit code: 1

Finding:     GITHUB_TOKEN = "REDACTED
Secret:      REDACTED
RuleID:      github-pat
Entropy:     4.834184
File:        faux_jeton.py
Line:        1
Fingerprint: faux_jeton.py:github-pat:1

11:47AM INF 1 commits scanned.
11:47AM WRN leaks found: 1
```

**Le commit est refusé** (code de sortie 1) : le secret n'atteint même pas l'historique local.

**Secret scanning et push protection** activés dans *Settings › Code security* : GitHub analyse lui aussi le dépôt et refuse un push contenant un secret reconnu, même si le hook local n'est pas installé.

#### Durcissement des workflows (étape 5)

| Mesure | `ci.yml` | `cd.yml` | `rollback.yml` | `security.yml` |
|---|---|---|---|---|
| `permissions: {}` au niveau du workflow, droits accordés job par job | ✅ | ✅ | ✅ | ✅ |
| `persist-credentials: false` sur chaque `actions/checkout` | ✅ (2/2) | ✅ (3/3) | ✅ (1/1) | ✅ (1/1) |
| Actions épinglées par **SHA de commit complet**, version en commentaire | ✅ | ✅ | ✅ | ✅ |
| Aucun `${{ github.event... }}` dans une commande `run:` | ✅ | ✅ | ✅ | ✅ |

- **Droits par job** : lecture seule partout, sauf `packages: write` pour publier l'image et `contents: write` pour créer la release (R7, moindre privilège).
- **`persist-credentials: false`** : le jeton n'est pas laissé dans la configuration Git du runner, où une étape compromise pourrait le réutiliser ; aucun job n'a besoin de pousser du code.
- **Épinglage par SHA** : un tag comme `v4` peut être déplacé par l'auteur de l'action (ou par un attaquant qui l'a compromis) ; un SHA désigne un code précis et immuable. Toutes les actions sont épinglées, pas seulement `actions/checkout` (v4.4.0) et `actions/setup-python` (v5.6.0) : par exemple `docker/build-push-action` v6.19.2 et `gitleaks/gitleaks-action` v2.3.9.
- **Injections** : les valeurs dynamiques sont transmises aux commandes par des variables d'environnement, jamais insérées directement.

#### Dependabot (étape 6)

`.github/dependabot.yml` surveille chaque semaine trois écosystèmes : `pip`, `github-actions` et `docker`. Dès sa fusion, Dependabot a ouvert **11 PR** (non fusionnées, comme demandé) :

| Écosystème | PR ouvertes |
|---|---|
| pip | gunicorn 22.0.0 → 27.0.1, requests 2.31.0 → 2.34.2, pyyaml 6.0.2 → 6.0.4, pytest 8.3.3 → 9.2.0, ruff 0.7.4 → 0.17.6 |
| github-actions | gitleaks-action 2.3.9 → 3.0.0, upload-artifact 4.6.2 → 7.0.2, setup-buildx-action 3.12.0 → 4.4.1, metadata-action 5.10.0 → 6.2.0, build-push-action 6.19.2 → 7.4.0 |
| docker | python 3.12-slim → 3.15-slim |

**Observations :**

- Dependabot met aussi à jour les **actions épinglées par SHA** : l'épinglage ne fige donc pas les versions pour toujours, il rend chaque mise à jour visible et relue en PR.
- Plusieurs PR sont des **changements de version majeure** (Python 3.15, pytest 9, actions en v6 ou v7) : elles peuvent casser la compatibilité et doivent passer par la CI et une revue attentive avant fusion.
- Une analyse avec **pip-audit** (`pip-audit -r requirements.txt`) relève des vulnérabilités connues dans `requests` 2.31.0 (3), `flask` 3.0.3 (1), `werkzeug` 3.0.3 (7) et `jinja2` 3.1.4 (3). La PR `requests` en corrige une partie. En revanche, Dependabot n'a pas encore proposé Flask, Werkzeug et Jinja2 : par défaut, il ouvre **au plus 5 PR par écosystème**, et la limite est atteinte pour `pip`. Ces mises à jour, qui concernent la règle R3, devront être traitées en priorité.

#### Conformité à la PSSI après le TP 3A

| Règle | Mise en œuvre et preuve |
|---|---|
| **R1** · aucun secret dans le code ni l'historique, révocation sous 24 h | Secrets sortis du code ; gitleaks en CI (historique complet) et en pre-commit ; secret scanning et push protection ; secrets historiques révoqués et déclarés dans `.gitleaksignore` |
| **R2** · revue et approbation tracée avant production | PR obligatoire et environnement `production` avec approbation (jours 1 et 2) |
| **R3** · pas de vulnérabilité haute ou critique corrigeable en production | Dependabot actif ; vulnérabilités identifiées par pip-audit, correction à venir |
| **R5** · image minimale, non root | Image `python:3.12-slim`, utilisateur 10001 (jour 2) ; analyse de l'image à venir |
| **R7** · moindre privilège, secrets dans un gestionnaire dédié | `permissions: {}` et droits par job ; `SECRET_KEY` dans les secrets d'environnement GitHub |

### TP 3B · Pipeline de sécurité

#### Workflow `security.yml` complet (étape 7)

Déclencheurs : push sur `main`, PR vers `main`, chaque lundi à 6 h (`cron: "0 6 * * 1"`) et lancement manuel (`workflow_dispatch`). Les cinq jobs s'exécutent **en parallèle** (aucune dépendance `needs`), ce qui limite la durée totale à celle du job le plus long.

| Job (nom du check) | Outil | Configuration | Bloquant ? | Règle PSSI |
|---|---|---|---|---|
| `secrets` · Secrets (gitleaks) | gitleaks | Historique complet, empreintes révoquées dans `.gitleaksignore` | Oui | R1 |
| `sast` · SAST (Semgrep) | Semgrep 1.184.0 (conteneur `semgrep/semgrep`) | `semgrep scan --config p/python --config p/owasp-top-ten --sarif`, publication avec `github/codeql-action/upload-sarif` | Non (rapport) | R4 |
| `bandit` · SAST (Bandit) | Bandit 1.9.4 | `bandit -r app wsgi.py --severity-level medium` | Oui | R4 |
| `sca` · SCA (pip-audit, Trivy) | pip-audit 2.10.1 et Trivy | `pip-audit -r requirements.txt`, puis Trivy `scan-type: fs`, `severity: HIGH,CRITICAL`, `ignore-unfixed: true`, `exit-code: "1"` | Oui | R3 |
| `image` · Image (Trivy, SBOM) | Trivy | `docker build`, analyse de l'image (mêmes seuils), puis SBOM `format: cyclonedx` archivé 90 jours | Oui | R5, R6, R10 |

Choix de mise en œuvre :

- **Moindre privilège (R7)** : chaque job a seulement `contents: read`, sauf `sast` qui reçoit en plus `security-events: write`, indispensable pour publier ses résultats dans *Security › Code scanning*.
- **Résultats complets** : dans `sca`, Trivy s'exécute même si pip-audit échoue (`if: ${{ !cancelled() }}`) ; dans `image`, le SBOM est généré et archivé même si l'analyse trouve des vulnérabilités. Un échec n'empêche donc jamais de produire la preuve.
- **Chaîne d'approvisionnement** : toutes les actions sont épinglées par SHA, et les versions des outils sont figées (Bandit, pip-audit, image Semgrep). Par prudence, les versions retenues ont été publiées depuis au moins deux semaines.
- **SBOM** : l'artefact `sbom-cyclonedx` (inventaire CycloneDX des composants de l'image) est conservé 90 jours, ce qui répond à R6 et à la durée de conservation de R10.

#### Contrôles obligatoires et premier résultat (étape 8)

Les quatre jobs bloquants sont ajoutés aux **status checks requis** du ruleset de `main` : `Secrets (gitleaks)`, `SAST (Bandit)`, `SCA (pip-audit, Trivy)` et `Image (Trivy, SBOM)`. Semgrep n'est pas requis : il produit un rapport.

Sur le code actuel, le workflow **échoue**, comme attendu (PR #30) :

| Check | Résultat |
|---|---|
| Secrets (gitleaks) | ✅ Réussi |
| SAST (Semgrep) | ✅ Réussi (non bloquant, 6 alertes publiées) |
| SAST (Bandit) | ❌ Échec : 3 anomalies de sévérité moyenne |
| SCA (pip-audit, Trivy) | ❌ Échec : 14 vulnérabilités connues dans 4 dépendances (pip-audit) |
| Image (Trivy, SBOM) | ❌ Échec : 1 vulnérabilité HIGH corrigeable dans l'image ; SBOM tout de même produit |

#### Problèmes détectés

**Analyse statique du code (Bandit et Semgrep)**

| Outil | Règle | Fichier | Sévérité | Problème |
|---|---|---|---|---|
| Bandit | `B608` hardcoded_sql_expressions | `app/routes.py:71` | Moyenne (confiance faible) | Requête SQL construite par concaténation du paramètre `q` |
| Semgrep | `tainted-sql-string` | `app/routes.py:71` | Erreur (élevée) | Même injection SQL, confirmée par analyse de flux depuis `request.args` |
| Bandit | `B506` yaml_load | `app/routes.py:79` | Moyenne (confiance haute) | `yaml.load(..., Loader=yaml.Loader)` sur des données envoyées par l'utilisateur |
| Semgrep | `avoid-pyyaml-load` | `app/routes.py:79` | Erreur (élevée) | Même problème de désérialisation |
| Bandit | `B104` hardcoded_bind_all_interfaces | `wsgi.py:6` | Moyenne | Serveur de développement lancé sur `0.0.0.0` |
| Semgrep | `avoid_app_run_with_bad_host` | `wsgi.py:6` | Avertissement | Même constat |
| Semgrep | `dependabot-missing-cooldown` | `.github/dependabot.yml` (lignes 4, 12, 20) | Avertissement | Aucun délai avant de proposer une version tout juste publiée |

- **Injection SQL** (`/tasks/search`) : le paramètre `q` est inséré tel quel dans la requête. Une recherche comme `' OR 1=1 --` modifie la requête et permet de lire ou d'altérer la base. Correction : requête paramétrée (`LIKE ?`).
- **Désérialisation YAML** (`/tasks/import`) : `yaml.Loader` peut instancier des objets Python arbitraires, ce qui peut aller jusqu'à l'exécution de code à distance. Correction : `yaml.safe_load`.
- **`0.0.0.0`** : ce code ne sert qu'au lancement en développement (`debug=True`) ; en production, gunicorn écoute sur `0.0.0.0` dans le conteneur, ce qui est nécessaire. Il faut soit retirer ce mode de lancement, soit justifier l'alerte (dérogation R8).
- **Cooldown Dependabot** : bonne pratique contre les attaques de la chaîne d'approvisionnement (attendre quelques jours qu'une nouvelle version soit éprouvée avant de la proposer).
- **Complémentarité** : les deux outils trouvent les mêmes failles dans le code, mais Semgrep les classe plus haut, car son analyse de flux prouve que la donnée vient de l'utilisateur ; Bandit ne fait qu'un constat local (d'où sa confiance « faible » sur l'injection SQL). Semgrep couvre aussi la configuration (`dependabot.yml`).

**Dépendances Python (pip-audit)** : sévérités issues de la base d'avis de sécurité de GitHub.

| Paquet | CVE | Sévérité | Corrigé en | Problème |
|---|---|---|---|---|
| flask 3.0.3 | CVE-2026-27205 | Faible | 3.1.3 | En-tête `Vary: Cookie` manquant dans certains cas |
| werkzeug 3.0.3 | CVE-2024-49767 | Moyenne | 3.0.6 | Épuisement de ressources lors de l'analyse de formulaires |
| werkzeug 3.0.3 | CVE-2024-49766 | Moyenne | 3.0.6 | `safe_join` non sûr sous Windows |
| werkzeug 3.0.3 | CVE-2025-66221 | Moyenne | 3.1.4 | `safe_join` et noms de périphériques Windows |
| werkzeug 3.0.3 | CVE-2026-21860 | Moyenne | 3.1.5 | `safe_join` et noms de périphériques Windows |
| werkzeug 3.0.3 | CVE-2026-27199 | Moyenne | 3.1.6 | `safe_join` et noms de périphériques Windows |
| werkzeug 3.0.3 | CVE-2026-102598 | Moyenne | 3.1.9 | `safe_join` et noms de périphériques Windows |
| jinja2 3.1.4 | CVE-2024-56201 | Moyenne | 3.1.5 | Sortie du bac à sable via un nom de fichier malveillant |
| jinja2 3.1.4 | CVE-2024-56326 | Moyenne | 3.1.5 | Sortie du bac à sable via la méthode `format` |
| jinja2 3.1.4 | CVE-2025-27516 | Moyenne | 3.1.6 | Sortie du bac à sable via le filtre `attr` |
| requests 2.31.0 | CVE-2024-35195 | Moyenne | 2.32.0 | Vérification TLS désactivée pour toute la session après un `verify=False` |
| requests 2.31.0 | CVE-2024-47081 | Moyenne | 2.32.4 | Fuite d'identifiants `.netrc` via une URL malveillante |
| requests 2.31.0 | CVE-2026-25645 | Moyenne | 2.33.0 | Réutilisation non sûre d'un fichier temporaire |

pip-audit rapporte 14 identifiants (`PYSEC-...`) pour 13 CVE distinctes (CVE-2024-49767 apparaît sous deux identifiants). Trivy, sur le même `requirements.txt`, ne remonte **aucune** vulnérabilité, car aucune n'atteint le seuil HIGH ou CRITICAL. pip-audit, lui, n'a pas de seuil : il bloque sur toute vulnérabilité connue, ce qui est **plus strict que R3** (qui ne vise que les sévérités haute et critique). Toutes disposent d'un correctif : la mise à jour des dépendances est simple et sera faite dans la suite du TP.

**Image Docker (Trivy)**

| Composant | CVE | Sévérité | Version installée | Corrigé en | Problème |
|---|---|---|---|---|---|
| `libzstd1` (Debian 13.8, image de base `python:3.12-slim`) | CVE-2026-124851 | **HIGH** (Debian) | 1.5.7+dfsg-1 | 1.5.7+dfsg-1+deb13u1 | Fuite d'information via un tampon non initialisé dans Zstandard |

Les paquets Python de l'image ne présentent aucune vulnérabilité HIGH ou CRITICAL. La seule anomalie vient du **système de l'image de base** : c'est pourquoi R5 impose d'analyser l'image elle-même, et pas seulement le code. Trivy retient la sévérité du distributeur (Debian : HIGH), alors que la base GitHub classe cette CVE en faible : les sévérités varient selon les sources. Correction : reconstruire l'image avec une image de base à jour, ou appliquer les mises à jour de sécurité Debian lors du build.

**Onglet *Security › Code scanning*** : les 6 alertes Semgrep y apparaissent, avec la règle, le fichier, la ligne et l'extrait de code concerné, ce qui permet de suivre leur correction dans le temps et de conserver la preuve du contrôle.

#### Conformité à la PSSI après le TP 3B

| Règle | Contrôle automatisé | État actuel |
|---|---|---|
| **R1** · secrets | gitleaks (CI, pre-commit), secret scanning, push protection | ✅ Conforme |
| **R3** · vulnérabilités hautes ou critiques | pip-audit et Trivy (fs), bloquants | ⚠️ Contrôle en place ; dépendances à mettre à jour |
| **R4** · analyse du code, sévérité moyenne bloquante | Bandit bloquant, Semgrep en rapport | ❌ Injection SQL et désérialisation YAML à corriger |
| **R5** · image minimale, non root, analysée | Image slim, UID 10001, Trivy sur l'image avant publication | ❌ 1 CVE HIGH dans l'image de base à corriger |
| **R6** · SBOM par version | SBOM CycloneDX généré à chaque exécution | ✅ Conforme |
| **R10** · conservation 90 jours | SBOM conservé 90 jours | ✅ Pour le SBOM |

Le pipeline remplit désormais son rôle : il **détecte automatiquement** les non-conformités et **bloque** toute fusion tant qu'elles ne sont pas corrigées.

### TP 3C · Remédiation, non-régression et conformité

Toutes les corrections ont été faites sur la branche `fix/securite` (PR #31).

#### Correction des failles avec tests de non-régression (étape 9)

**Méthode :** les tests de `tests/test_security.py` ont été écrits **avant** toute correction et commités seuls (commit `test: tests de non-régression des failles de sécurité (en échec)`), puis le code a été corrigé dans un commit séparé. L'historique de la PR montre donc l'échec, puis le succès.

| Faille | Test de non-régression | Avant correction | Après correction |
|---|---|---|---|
| Injection SQL (`/tasks/search`) | `test_recherche_injection_sql_ne_renvoie_aucune_tache` : `?q=' OR '1'='1` ne doit renvoyer aucune tâche | ❌ Échec : la tâche « confidentielle » est renvoyée | ✅ Succès : liste vide |
| Désérialisation YAML (`/tasks/import`) | `test_import_yaml_objet_python_refuse` : un document `!!python/object/apply:os.system` doit être refusé | ❌ Échec : `assert 201 == 400` (la commande système a été **exécutée**) | ✅ Succès : 400, aucune tâche créée |
| Mode debug (`wsgi.py`) | `test_serveur_dev_sans_debug` : aucun `debug=True` | ❌ Échec : `assert True is not True` | ✅ Succès |
| Écoute sur toutes les interfaces (`wsgi.py`) | `test_serveur_dev_pas_d_ecoute_sur_toutes_les_interfaces` : pas de `0.0.0.0` | ❌ Échec : `'0.0.0.0' not in (...)` | ✅ Succès |

Deux tests complémentaires vérifient que les fonctionnalités restent utilisables (`test_recherche_normale_fonctionne_toujours`, `test_import_yaml_liste_valide_fonctionne_toujours`) : ils passent avant **et** après, ce qui prouve que la correction ne casse rien.

Résultat avant correction : `4 failed, 2 passed`. Après correction : `6 passed`, et **14 tests au total** au vert.

Corrections apportées :

- **Injection SQL** : requête paramétrée `WHERE title LIKE ?` avec la valeur `f"%{q}%"` transmise séparément. La saisie de l'utilisateur ne peut plus modifier la structure de la requête.
- **Désérialisation YAML** : `yaml.safe_load`, qui n'accepte que les types YAML simples (listes, chaînes, nombres) et refuse les balises `!!python/...`. Tout document invalide ou qui n'est pas une liste est rejeté avec un code **400**.
- **Serveur de développement** : `app.run(host="127.0.0.1", port=8000)`, sans `debug=True`. Le mode debug exposait une console d'exécution de code et des traces d'erreur ; l'écoute est limitée à la machine locale. En production, rien ne change : c'est gunicorn qui sert l'application dans le conteneur.
- **Cooldown Dependabot** (alerte Semgrep) : `cooldown: default-days: 7` sur les trois écosystèmes. Une nouvelle version n'est proposée qu'après 7 jours, ce qui protège d'un paquet compromis retiré peu après sa publication.

Après correction, Bandit indique `No issues identified` (code de sortie 0) et Semgrep ne remonte **plus aucune alerte** sur la PR (contre 6 sur `main` avant la fusion).

#### Mise à jour des dépendances (étape 10)

| Paquet | Avant | Après | Vulnérabilités corrigées |
|---|---|---|---|
| Flask | 3.0.3 | 3.1.3 | 1 (CVE-2026-27205) |
| Werkzeug | 3.0.3 | 3.1.9 | 6 CVE |
| Jinja2 | 3.1.4 | 3.1.6 | 3 CVE |
| requests | 2.31.0 | 2.34.2 | 3 CVE |
| PyYAML | 6.0.2 | 6.0.4 | Aucune (mise à jour proposée par Dependabot, PR #23) |
| gunicorn | 22.0.0 | 22.0.0 (inchangé) | Aucune vulnérabilité connue ; la PR Dependabot propose une version **majeure** (27), à évaluer séparément |

Les versions retenues s'appuient sur pip-audit (version minimale corrigée) et sur les PR Dependabot (#26 pour requests, #23 pour PyYAML). Flask, Werkzeug et Jinja2 n'avaient pas encore de PR Dependabot (limite de 5 PR par écosystème) : leurs versions ont été choisies à partir de pip-audit et de la dernière version publiée.

Résultat : `pip-audit -r requirements.txt` affiche **`No known vulnerabilities found`**, et les 14 tests passent.

**Image Docker** : la CVE HIGH de `libzstd1` (CVE-2026-124851) venait de l'image de base. Le Dockerfile applique désormais les correctifs de sécurité Debian lors du build (`apt-get update && apt-get upgrade`, puis suppression du cache apt). Vérification : `libzstd1` passe en version corrigée `1.5.7+dfsg-1+deb13u1`, Trivy ne trouve plus aucune vulnérabilité HIGH ou CRITICAL, l'image pèse 136 Mo (contre 132 Mo) et tourne toujours avec l'utilisateur 10001.

**Tous les contrôles de la PR #31 sont verts**, y compris les quatre contrôles de sécurité obligatoires.

#### Exception documentée (étape 11)

Après correction, **aucune vulnérabilité ne reste sans correctif applicable**. Le fichier `.trivyignore` contient donc une **exception fictive**, clairement signalée comme telle, pour démontrer le format exigé par la règle R8 :

```
# Identifiant   : CVE-2099-00001 (fictif)
# Composant     : libexemple1 (paquet Debian de l'image de base)
# Justification : aucun correctif publié par Debian ; la fonction vulnérable n'est pas
#                 utilisée par VinciTasks (pas d'appel direct, pas d'exposition réseau).
# Mesure        : analyse hebdomadaire (security.yml) pour appliquer le correctif dès sa sortie.
# Validé par    : RSSI VinciTasks (fictif), le 2026-12-02
# Expiration    : 2027-01-01 (30 jours)
CVE-2099-00001 exp:2027-01-01
```

La syntaxe `exp:` de Trivy rend l'expiration **automatique** : passé le 2027-01-01, l'exception est ignorée et la vulnérabilité redevient bloquante, sans dépendre d'une intervention humaine. L'identifiant étant inventé, l'entrée ne masque aucune vulnérabilité réelle.

#### Bonus : règle Semgrep interne

Le fichier `.semgrep/flask-debug-interdit.yml` définit une règle `vincitasks-flask-debug-interdit` (sévérité ERROR, CWE-489) qui détecte `app.run(..., debug=True)`, `app.debug = True`, `app.config["DEBUG"] = True` et `app.config.update(DEBUG=True)`. Elle est ajoutée au job SAST (`--config .semgrep/`).

Vérification en local avec Semgrep 1.184.0 : sur un fichier de démonstration contenant les trois premières formes, la règle remonte **3 alertes** ; sur le code du dépôt, **0 alerte**. Elle complète le test de non-régression : le test protège `wsgi.py`, la règle protège tout le code.

### Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| **R1** · Aucun secret dans le code ni l'historique ; révocation sous 24 h | gitleaks sur tout l'historique ; hook pre-commit gitleaks ; secret scanning et push protection de GitHub | `security.yml` › Secrets (gitleaks), check requis sur `main` (PR, push, chaque lundi) ; poste du développeur ; GitHub | Statut du check, rapport SARIF gitleaks archivé, alertes de secret scanning, `.gitleaksignore` daté | Un secret au format non reconnu peut passer (la `SECRET_KEY` lisible n'a pas été détectée par gitleaks) ; le hook local est contournable (`--no-verify`) ; la **révocation sous 24 h** reste une procédure humaine, non automatisée |
| **R2** · Revue par une personne distincte et approbation tracée avant production | PR obligatoire (ruleset), CODEOWNERS, approbation obligatoire de l'environnement `production` | Ruleset de `main` ; `cd.yml` et `rollback.yml` (`environment: production`) | Historique des PR et des commentaires de revue ; journal des approbations de déploiement (auteur, date, commentaire) | **Partiellement couverte** : travaillant seul, 0 approbation de PR est exigée et l'approbateur de la production est l'auteur (*Prevent self-review* désactivé). Proposition : en équipe, exiger 1 approbation, la revue des Code Owners et activer *Prevent self-review* |
| **R3** · Pas de vulnérabilité haute ou critique corrigeable en production | pip-audit (bloquant) ; Trivy fs et Trivy image (HIGH, CRITICAL, corrigeables) ; Dependabot | `security.yml` › SCA et Image, checks requis ; analyse chaque lundi ; PR Dependabot hebdomadaires | Statut des checks, journaux pip-audit et Trivy, PR Dependabot | L'image analysée est reconstruite dans `security.yml`, ce n'est pas exactement celle que `cd.yml` publie (build séparé, avec cache) ; une CVE publiée après le déploiement est détectée le lundi suivant mais ne retire pas la version en production. Proposition : analyser le digest publié dans `cd.yml` avant le déploiement |
| **R4** · Analyse de sécurité du code à chaque modification ; sévérité moyenne bloquante | Bandit (sévérité moyenne et plus, bloquant) ; Semgrep (p/python, p/owasp-top-ten, règle interne) ; tests de non-régression | `security.yml` › SAST (Bandit), check requis ; SAST (Semgrep) ; CI › Tests | Statut des checks, alertes dans *Security › Code scanning* (SARIF), `tests/test_security.py` | Semgrep n'est **pas bloquant** : une alerte qu'il serait seul à trouver ne bloquerait pas la fusion. Proposition : rendre Semgrep bloquant sur les alertes ERROR (`--error --severity ERROR`). Toute analyse statique laisse des faux négatifs |
| **R5** · Image de base minimale maintenue, sans root, analysée avant publication | Image `python:3.12-slim`, utilisateur 10001, correctifs Debian au build ; Trivy sur l'image ; Dependabot (écosystème docker) | `Dockerfile` ; `security.yml` › Image (Trivy, SBOM), check requis avant toute fusion, donc avant publication | Statut du check, journaux Trivy, test `docker exec ... id` (uid 10001) | Même limite qu'en R3 : l'image scannée n'est pas l'artefact publié ; le cache de build de `cd.yml` peut conserver une couche de correctifs ancienne. Proposition : scanner le digest publié et reconstruire sans cache chaque semaine |
| **R6** · SBOM produit et conservé pour chaque version livrée | SBOM CycloneDX généré par Trivy | `security.yml` › Image (Trivy, SBOM), à chaque exécution | Artefact `sbom-cyclonedx` conservé 90 jours | **Partiellement couverte** : le SBOM n'est pas rattaché à la version livrée (release ou digest) et disparaît après 90 jours alors que la version peut rester en production plus longtemps. Proposition : générer le SBOM dans `cd.yml` à partir du digest publié et le joindre à la release GitHub (ou à une attestation signée) |
| **R7** · Moindre privilège ; secrets dans un gestionnaire dédié | `permissions: {}` puis droits par job ; `persist-credentials: false` ; actions épinglées par SHA ; secrets d'environnement GitHub ; délai Dependabot | Tous les workflows ; *Settings › Environments › production* | Fichiers de workflow versionnés et relus en PR ; journaux montrant `SECRET_KEY: ***` | Les droits ne sont pas vérifiés automatiquement après coup. Proposition : un outil d'audit des workflows en CI (zizmor, OpenSSF Scorecard). Les secrets GitHub restent un gestionnaire simple, sans rotation automatique ni journal d'accès détaillé (contrairement à un coffre de type Vault) |
| **R8** · Dérogation justifiée, validée par le RSSI, 30 jours maximum | Expiration automatique des exceptions Trivy (`exp:`) ; exceptions versionnées | `.trivyignore`, `.gitleaksignore`, modifiés uniquement par PR | Historique Git des exceptions, commentaires de justification et de validation | **Partiellement couverte** : l'expiration est automatique, mais la validation ne l'est pas ; la mention « validé par le RSSI » est déclarative et rien n'empêche de l'écrire sans accord ; `.gitleaksignore` n'a pas d'expiration. Proposition : déclarer l'équipe sécurité comme Code Owner de `.trivyignore` et `.gitleaksignore`, avec revue des Code Owners obligatoire |
| **R9** · Tests de sécurité dynamiques en recette avant la production | Aucun | — | — | **Non couverte.** Proposition : ajouter dans `cd.yml`, entre `deploy-recette` et `deploy-production`, un job DAST (OWASP ZAP *baseline scan*) contre l'application déployée en recette, bloquant sur les alertes hautes |
| **R10** · Journaux et preuves conservés au moins 90 jours | Durée de conservation GitHub des journaux et artefacts : **90 jours** (vérifié via l'API, maximum autorisé pour ce dépôt) ; SBOM conservé 90 jours ; alertes de code scanning historisées | *Settings › Actions › Artifact and log retention* ; `upload-artifact` (`retention-days: 90`) | Journaux des workflows, artefacts SARIF et SBOM, historique des approbations et des PR | **Partiellement couverte** : 90 jours est à la fois le minimum exigé et le maximum de GitHub, donc aucune marge ; les preuves disparaissent ensuite. Proposition : exporter les preuves (SARIF, SBOM, journaux) vers un stockage d'archivage à chaque release |

**Synthèse :** cinq règles sont couvertes automatiquement (R1, R3, R4, R5, R7), avec les limites indiquées ; quatre le sont partiellement (R2, R6, R8, R10) ; une n'est pas couverte (R9). Chaque écart est accompagné d'une proposition. Les principaux risques résiduels concernent l'écart entre l'image analysée et l'image publiée, l'absence de tests dynamiques et la validation humaine des dérogations.

### Difficultés rencontrées (jour 3)

| Problème | Cause | Solution |
|---|---|---|
| Le job gitleaks restait vert sur les PR alors que des secrets existaient dans l'historique | Sur une PR, l'action n'analyse que les nouveaux commits de la PR | Analyse complète déclenchée sur `main` (lancement manuel et chaque lundi) ; constat expliqué dans le rapport |
| Commits refusés par pre-commit | Le fichier `.pre-commit-config.yaml` venait d'être modifié sans être ajouté à l'index | Ajout du fichier de configuration dans le premier commit, puis commits refaits dans le bon ordre (non encore poussés) |
| pip-audit bloquant pour des vulnérabilités de sévérité moyenne | pip-audit n'a pas de seuil de sévérité, contrairement à Trivy | Constat documenté (plus strict que R3) ; toutes les vulnérabilités ont été corrigées par mise à jour |
| Sévérité différente pour une même CVE (CVE-2026-124851) | Debian la classe HIGH, la base GitHub la classe faible ; Trivy retient la sévérité du distributeur | Correction appliquée quelle que soit la source ; écart signalé dans le rapport |
| Flask, Werkzeug et Jinja2 vulnérables sans PR Dependabot | Dependabot ouvre au plus 5 PR par écosystème | Versions choisies avec pip-audit ; limite signalée |
| Déploiement en production approuvé par erreur après la fusion du TP 3B (au lieu d'un refus) | Erreur de clic sur *Approve and deploy* | Exécution **annulée immédiatement** : le job s'est arrêté 5 s après son démarrage, avant l'étape de déploiement (étapes « Déployer par digest » et « Test de fumée » non exécutées). La production n'a pas été modifiée ; l'annulation s'est révélée un filet de sécurité efficace |

## Jour 4 · DAST, IAST et performance du pipeline

La PSSI impose des tests de sécurité dynamiques en recette (R9), les développeurs trouvent le pipeline lent, et le responsable de production attend des indicateurs avant de valider la chaîne.

### DAST avec OWASP ZAP (étapes 1 et 2)

#### Intégration dans le pipeline

Le workflow `.github/workflows/dast.yml` se déclenche **après le workflow CD** (`workflow_run`, `types: [completed]`) et manuellement (`workflow_dispatch`). Le job `DAST (OWASP ZAP)` :

- ne s'exécute que si le CD a **réussi**, et uniquement pour un push du dépôt lui-même (jamais pour du code venant d'une PR externe) ;
- construit l'image, démarre l'application sur le runner (recette simulée, avec `scripts/deploy.sh`), vérifie qu'elle répond (test de fumée), puis crée une tâche de test ;
- lance le scan *baseline* de ZAP sur `http://localhost:8000/tasks` avec les règles de `zap-rules.tsv` ;
- archive `zap-rapport.html` et `zap-rapport.json` (`upload-artifact`, `if: always()`, conservés 90 jours, règle R10), même si le scan échoue.

Durcissement : permission `contents: read` uniquement, actions épinglées par SHA, image ZAP en **version figée** (`ghcr.io/zaproxy/zaproxy:2.16.1`, plutôt que `stable` qui change sans prévenir), `timeout-minutes: 15`.

**Alerte Semgrep sur le workflow lui-même.** La première version récupérait le commit de l'événement déclencheur (`ref: github.event.workflow_run.head_sha`). Semgrep l'a signalé (`workflow-run-target-code-checkout`) : un workflow `workflow_run` s'exécute avec le contexte du dépôt, et récupérer du code venant de l'événement peut faire exécuter du code non fiable. La conversation ouverte par l'alerte a **bloqué la fusion** (règle *Require conversation resolution* du jour 1). Correction : récupération du code de la branche par défaut uniquement, et condition sur l'origine de l'événement (`event == 'push'` et même dépôt). Semgrep : 1 alerte avant, 0 après ; la conversation s'est fermée automatiquement. Les contrôles des jours 1 et 3 ont donc protégé le pipeline contre une erreur dans son propre code.

#### Premier scan et décisions

Premier scan sur le code du jour 3 (sans en-têtes de sécurité) : **échec**, avec `FAIL-NEW: 1, WARN-NEW: 4, IGNORE: 1, PASS: 61`.

Principe de décision, aligné sur la PSSI : sévérité **moyenne ou plus** → FAIL (comme R4 pour l'analyse du code) ; sévérité **faible** → WARN ; information ou alerte concernant l'outil → IGNORE.

| Règle ZAP | Alerte | Risque ZAP | Décision | Justification (lien PSSI) |
|---|---|---|---|---|
| 10021 | X-Content-Type-Options Header Missing | Faible | **FAIL** | Sans `nosniff`, un navigateur peut interpréter une réponse comme un autre type de contenu (attaque par « sniffing » MIME). Correction triviale et sans effet de bord : aucune raison de la laisser passer (R9) |
| 10038 | Content Security Policy (CSP) Header Not Set | **Moyen** | **FAIL** (au lieu de WARN) | Sévérité moyenne : bloquante selon le principe de R4, appliqué ici aux tests dynamiques (R9). Pour une API JSON, `default-src 'none'` est sans effet de bord |
| 10055 | CSP: Failure to Define Directive with No Fallback (apparue au second scan) | **Moyen** | **FAIL** | Certaines directives, comme `form-action`, n'héritent pas de `default-src`. Sévérité moyenne : bloquante, par cohérence avec la règle appliquée à 10038 |
| 10063 | Permissions Policy Header Not Set | Faible | WARN | Risque faible pour une API JSON (aucune fonctionnalité du navigateur utilisée). Signalé sans bloquer ; corrigé tout de même |
| 90004 | Insufficient Site Isolation Against Spectre Vulnerability | Faible | WARN | Risque faible : isolation entre origines. Signalé sans bloquer ; corrigé avec `Cross-Origin-Resource-Policy` |
| 10049 | Storable and Cacheable Content | Information | IGNORE | Informatif. Les réponses contenant des données, `Cache-Control: no-store` est tout de même appliqué |
| 10116 | ZAP is Out of Date | Faible | IGNORE | Concerne l'outil, pas l'application. C'est la contrepartie du choix d'une version figée : la mise à jour de ZAP doit être planifiée (Dependabot ne la suit pas, car l'image est lancée par une commande `docker run`) |

#### Corrections et test de non-régression

En-têtes de sécurité ajoutés à **toutes** les réponses par une fonction `@app.after_request` dans `app/__init__.py` :

| En-tête | Valeur | Alerte traitée |
|---|---|---|
| `X-Content-Type-Options` | `nosniff` | 10021 |
| `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'none'; form-action 'none'` | 10038, 10055 |
| `Cache-Control` | `no-store` | 10049 |
| `Permissions-Policy` | `camera=(), geolocation=(), microphone=()` | 10063 |
| `Cross-Origin-Resource-Policy` | `same-origin` | 90004 |

**Test de non-régression** `tests/test_en_tetes.py` : il vérifie les cinq en-têtes sur 8 cas (`/health`, `/tasks`, recherche, création, erreur 400, erreur 404 applicative, route inexistante de Flask, import YAML). Écrit avant la correction : **8 échecs** ; après la correction : **8 succès** (25 tests au total). Les erreurs sont incluses volontairement, car un en-tête ajouté route par route serait facilement oublié sur une page d'erreur.

**Second scan : réussi.** `FAIL-NEW: 0, WARN-NEW: 1, IGNORE: 2, PASS: 64`. Les alertes 10021, 10038, 10063 et 90004 ont disparu ; 10049 devient « Non-Storable Content » (ignoré).

**Déclenchement automatique après le CD vérifié** : après la mise en production des en-têtes (PR #33, approuvée), le DAST s'est lancé seul (`workflow_run`) et a réussi avec le même résultat (`FAIL-NEW: 0`), rapport archivé (artefact `zap-rapport`, conservé jusqu'au 2027-03-03).

Le second scan a fait apparaître une nouvelle alerte, conséquence directe de la CSP : **10055 · CSP: Failure to Define Directive with No Fallback**. Certaines directives, comme `form-action`, n'héritent pas de `default-src`. Elle a d'abord été laissée en WARN, à tort : ZAP la classe en risque **moyen**, donc **FAIL** selon notre propre règle de décision. L'incohérence a été repérée en relisant le rapport ZAP, puis corrigée (PR #35) avec la même méthode : test des en-têtes mis à jour d'abord (8 échecs), puis `form-action 'none'` ajouté à la CSP (8 succès), et règle 10055 passée en FAIL dans `zap-rules.tsv`.

**Troisième scan : aucune alerte.** `FAIL-NEW: 0, WARN-NEW: 0, IGNORE: 1, PASS: 66`. Le rapport ZAP ne contient plus aucune alerte de risque élevé, moyen ou faible ; seule reste l'information « Non-Storable Content », conséquence attendue de `Cache-Control: no-store`.

### IAST pédagogique (étape 3)

**Fonctionnement de `tests/test_iast.py` :**

1. La fixture remplace `get_db` par une **sonde** qui enveloppe la connexion SQLite : chaque appel à `execute()`, le **puits** SQL, passe par elle.
2. Les tests envoient un **marqueur** unique (`ZZTAINTZZ`) dans les entrées : titre de tâche, paramètre `q` de la recherche, document YAML importé.
3. La sonde cherche ce marqueur dans le **texte SQL** exécuté. S'il y est, l'entrée a traversé l'application jusqu'à la requête sans paramétrage (**flux** source → puits).
4. Un marqueur transmis comme paramètre lié (`?`) n'apparaît pas dans le texte SQL : pas d'alerte.
5. Toute alerte fait échouer le test : l'injection est détectée pendant l'exécution, sans attaque réelle.

**Échec sur le code de départ** (copie de travail créée depuis le premier commit `472af75`, puis `pytest tests/test_iast.py`) :

```
tests/test_iast.py::test_aucune_entree_utilisateur_dans_le_sql[post-/tasks-corps0] PASSED
tests/test_iast.py::test_aucune_entree_utilisateur_dans_le_sql[get-/tasks/search?q=ZZTAINTZZ-None] FAILED
tests/test_iast.py::test_aucune_entree_utilisateur_dans_le_sql[post-/tasks/import-- ZZTAINTZZ\n] PASSED
E       AssertionError: Entrée non paramétrée détectée dans : ["SELECT * FROM tasks WHERE title LIKE '%ZZTAINTZZ%'"]
========================= 1 failed, 2 passed =========================
```

**Succès sur le code corrigé du jour 3** (requête paramétrée) :

```
tests/test_iast.py::test_aucune_entree_utilisateur_dans_le_sql[post-/tasks-corps0] PASSED
tests/test_iast.py::test_aucune_entree_utilisateur_dans_le_sql[get-/tasks/search?q=ZZTAINTZZ-None] PASSED
tests/test_iast.py::test_aucune_entree_utilisateur_dans_le_sql[post-/tasks/import-- ZZTAINTZZ\n] PASSED
============================== 3 passed ==============================
```

**Failles de VinciTasks que ce test ne peut pas détecter, et pourquoi :**

| Faille | Pourquoi l'IAST ne la voit pas |
|---|---|
| Désérialisation YAML dangereuse (`yaml.load` avec `!!python/object/apply`) | Seul le puits SQL est instrumenté. Le danger se produit dans `yaml.load`, avant toute requête : le test d'import passe d'ailleurs **sur le code de départ** |
| Mode `debug=True` et écoute sur `0.0.0.0` | Erreurs de configuration, sans flux de données vers un puits |
| En-têtes de sécurité absents | Propriété des réponses HTTP, pas d'un flux d'entrée (domaine du DAST) |
| Secrets dans le code, dépendances et image vulnérables | Analyse statique (gitleaks, pip-audit, Trivy), pas d'exécution |
| Absence d'authentification et de contrôle d'accès | L'IAST détecte un flux dangereux, pas l'**absence** d'un contrôle : n'importe qui peut lire ou modifier les tâches |
| Injection sur une route non testée, ou après transformation de l'entrée | L'IAST ne voit que le code **exécuté** par les tests (dépendance à la couverture), et perd la trace si le marqueur est modifié (encodage, mise en majuscules, troncature) |

### Performance du pipeline (étape 4)

#### Optimisations appliquées

1. **`paths-ignore` sur le CD** (`**.md`, `**.png`) : une modification de documentation seule ne reconstruit plus l'image et ne redéploie plus. Ce filtre n'est volontairement **pas** appliqué à la CI ni à la Sécurité : leurs checks étant obligatoires sur `main`, une PR de documentation attendrait indéfiniment des checks jamais lancés et ne pourrait plus être fusionnée.
2. **`timeout-minutes` sur chaque job** des cinq workflows (de 5 à 15 minutes selon le job) : un job bloqué (téléchargement figé, service qui ne répond pas) s'arrête au lieu de consommer jusqu'à 6 heures, la limite par défaut de GitHub.
3. **`concurrency`** : déjà en place sur la CI et la Sécurité (`cancel-in-progress: true`) depuis les jours 1 et 3, et ajoutée au DAST.
4. **Version livrée reconstruite sans cache** (`no-cache` sur les tags dans `cd.yml`) : il ne s'agit pas d'un gain de temps mais d'une protection. Le cache des couches pourrait conserver une couche de correctifs système ancienne dans une version livrée.

**Optimisation testée puis retirée : le cache des couches Docker** (Buildx avec `cache-from/cache-to: type=gha`) dans le job d'analyse d'image. Mesure : le job passe de 28 à 36 s **à 56 s** (64 s au premier passage, cache vide). La construction elle-même ne gagne rien (8 s sans cache, 9 s avec, car l'image est petite), et l'installation de Buildx et l'export du cache ajoutent environ 16 s. Le cache a donc été retiré. Il reste utile dans `cd.yml`, où Buildx est de toute façon nécessaire pour publier l'image.

#### Mesures

Durées relevées sur GitHub Actions : « horloge » = de la création à la fin du run, « machine » = somme des durées des jobs.

| Workflow | Durée avant | Optimisation | Durée après |
|---|---|---|---|
| CI | 32 à 36 s (machine 37 à 40 s) | `timeout-minutes` (lint 5 min, tests 10 min), `concurrency` existant | 43 à 47 s (machine 43 à 51 s) : variation de l'environnement GitHub, pas de gain attendu ; pire cas désormais borné à 15 min |
| Sécurité | 41 à 52 s (machine 116 à 132 s) | `timeout-minutes` sur les 5 jobs ; cache Docker testé puis retiré | 36 à 43 s (machine 110 à 112 s) ; pire cas borné à 15 min |
| CD | 58 s machine (image 30 s, recette 15 s, production 13 s), à **chaque** fusion, documentation comprise | `paths-ignore` sur la documentation ; `timeout-minutes` ; tags reconstruits sans cache | Fusion de code : 42 à 53 s machine (image 22 à 24 s, recette 10 à 15 s, production 11 à 14 s) ; fusion de documentation : **aucun run** (0 s, aucune approbation) |
| DAST | 76 s (premier scan) | `timeout-minutes: 15`, `concurrency`, image ZAP figée | 64 à 72 s ; deux scans déclenchés coup sur coup : le premier est **annulé automatiquement** au profit du second (`concurrency`) |

**Gain principal : les déploiements inutiles.** Cette semaine, **5 fusions de documentation** ont lancé un CD complet (environ 45 s de construction et de recette chacune), puis ont dû être refusées à la main en production. Avec `paths-ignore`, elles n'auraient lancé aucun run : moins de minutes consommées, aucune décision humaine inutile, et un indicateur DORA plus juste (ces refus sont comptés comme des « échecs », voir ci-dessous). Vérification : la fusion de ce rapport (documentation seule) n'a déclenché aucun run CD.

Les durées du CD indiquées sont des temps machine : l'horloge complète inclut l'attente de l'approbation humaine (de quelques minutes à plus de 15 minutes), qui reste de loin la plus longue étape et que l'automatisation ne doit pas supprimer pour la production (R2).

### Indicateurs DORA et SLO (étape 5)

```
$ python scripts/dora.py --jours 7
=== Indicateurs DORA sur 7 jours ===
Fréquence de déploiement : 9, soit 1.29 par jour
Délai de mise en production : médiane 3.2 min
Taux d'échec des changements : 43 % (1 rollback(s))
Temps de restauration (rollback) : médiane 0.8 min

=== Performance de la CI (70 exécutions) ===
Durée médiane : 0.6 min, p95 : 1.1 min
Taux de succès : 97 %
SLO 95 % des CI < 10 min : respecté
```

**Critique des hypothèses du script :**

| Indicateur | Hypothèse du script | Est-elle réaliste ici ? | Ce qu'il faudrait pour une vraie équipe |
|---|---|---|---|
| Fréquence de déploiement | Un déploiement = un run CD réussi | **Surestimée** : un même commit déployé deux fois (sur `main`, puis par son tag `v1.1.0`) compte double | Compter les **changements distincts** arrivés en production (par digest ou commit), à partir des déploiements de l'environnement `production` |
| Délai de mise en production | De la date du commit à la fin du CD | **Sous-estimé** : le commit mesuré est celui de la fusion, créé quelques secondes avant le CD. Le temps de développement, de revue et d'attente de la PR n'est pas compté | Mesurer depuis le **premier commit** de la PR (ou l'ouverture de la PR) jusqu'au déploiement en production |
| Taux d'échec des changements | Run CD en échec ou rollback = échec | **Très surestimé (43 %)** : les 5 « échecs » sont tous des **refus volontaires** de mise en production de documentation, et le rollback était un exercice planifié. Aucune version livrée n'a réellement provoqué d'incident | Compter un échec quand un changement **en production** provoque un incident (alerte, rollback, correctif urgent), et distinguer refus d'approbation, annulation et échec technique |
| Temps de restauration | Durée du run de rollback | **Partiel** : 0,8 min mesure seulement l'exécution, approbation comprise. La détection et la décision ne sont pas comptées | Mesurer de l'**ouverture de l'incident** (alerte de supervision) au retour du service, ce qui suppose une supervision en production |
| SLO de la CI | 95 % des CI en moins de 10 minutes | Respecté (p95 de 1,1 min), mais calculé sur toutes les exécutions, y compris les PR Dependabot et le temps d'attente d'un runner | Un SLO défini avec l'équipe, sur les CI des PR de développement, et accompagné d'un SLO de disponibilité de l'application (par exemple 99,5 % des appels à `/health` réussis) |

**Conclusion :** sur une semaine de TP, avec un seul contributeur et des refus volontaires, ces chiffres décrivent l'activité de formation plus que la performance réelle d'une équipe. Ils sont surtout utiles pour **suivre une tendance** une fois les définitions corrigées.

### Analyse de cause d'un échec (étape 6)

**Échec retenu :** le job `Image (Trivy, SBOM)` du workflow *Sécurité*, lors de la PR #30 du TP 3B (2 décembre).

**1. Symptôme**

- Workflow *Sécurité*, job `Image (Trivy, SBOM)`, étape `Analyse de l'image (Trivy)`, en échec. Le check obligatoire bloque alors toute fusion sur `main`.
- Message dans les journaux :

```
vincitasks:analyse (debian 13.8)
Total: 1 (HIGH: 1, CRITICAL: 0)
│ libzstd1 │ CVE-2026-124851 │ HIGH │ fixed │ 1.5.7+dfsg-1 │ 1.5.7+dfsg-1+deb13u1 │
│          │                 │      │       │              │ zstd: Zstandard Information Disclosure via Uninitialized Buffer
##[error]Process completed with exit code 1.
```

**2. Composant défaillant :** une **dépendance** de l'infrastructure, le paquet système `libzstd1` fourni par l'image de base `python:3.12-slim` (Debian 13.8). Ni le code de l'application, ni les dépendances Python, ni la configuration du pipeline ne sont en cause.

**3. Cinq pourquoi**

1. *Pourquoi le job a-t-il échoué ?* Trivy a trouvé une vulnérabilité HIGH disposant d'un correctif (`CVE-2026-124851`), et le job est configuré pour bloquer dans ce cas (`exit-code: "1"`).
2. *Pourquoi ce paquet vulnérable était-il dans l'image ?* Il venait de l'image de base, et le Dockerfile ne faisait que la réutiliser, sans appliquer de mise à jour système.
3. *Pourquoi l'image de base contenait-elle une version non corrigée, alors que Debian avait publié le correctif ?* Les images officielles sont reconstruites périodiquement ; entre deux reconstructions, elles embarquent les paquets du moment, et le projet en hérite sans le savoir.
4. *Pourquoi cela n'avait-il pas été vu plus tôt ?* Jusqu'au jour 3, aucune étape n'analysait l'image : le CD la publiait et la déployait directement, en réutilisant de plus des couches mises en cache.
5. *Pourquoi aucune étape ne l'analysait-elle ?* Le pipeline initial vérifiait le code (lint, tests) mais traitait l'image de base comme fiable : **personne n'était responsable du maintien à jour du socle système**, et aucune politique ne le prévoyait.

**Cause principale :** l'absence de politique de maintien à jour de l'image de base, une dépendance implicite que rien ne surveillait.

**4. Correction et contrôles ajoutés**

- **Correction** (PR #31, TP 3C) : le Dockerfile applique les correctifs de sécurité Debian au build (`apt-get update && apt-get upgrade`). `libzstd1` passe en `1.5.7+dfsg-1+deb13u1` et Trivy ne trouve plus rien.
- **Contrôles pour que cela ne se reproduise pas, ou soit détecté plus tôt :**
  - analyse Trivy de l'image, **check obligatoire** avant toute fusion (TP 3B) ;
  - analyse **hebdomadaire planifiée** : une nouvelle CVE est détectée même sans nouveau commit ;
  - **Dependabot** sur l'écosystème `docker`, pour proposer les nouvelles versions de l'image de base ;
  - image d'analyse construite **sans cache**, et versions livrées (tags) reconstruites **sans cache** (TP 4), pour toujours intégrer les derniers correctifs.

### Difficultés rencontrées (jour 4)

| Problème | Cause | Solution |
|---|---|---|
| Fusion de la PR #32 bloquée alors que tous les checks étaient verts | Semgrep avait ouvert une conversation sur `dast.yml` (`workflow-run-target-code-checkout`), et la règle *Require conversation resolution* bloque la fusion | Correction du workflow (plus de récupération du code de l'événement), vérification locale avec Semgrep, puis fermeture automatique de la conversation |
| Le cache Docker ralentissait le job d'analyse d'image | Image petite : le coût de Buildx et de l'export du cache dépasse le gain | Mesure avant et après, puis retrait de l'optimisation dans ce job |
| Nouvelle alerte ZAP 10055 après l'ajout de la CSP, d'abord laissée en WARN | `form-action` n'hérite pas de `default-src` ; erreur de classement de notre part (risque moyen) | Incohérence repérée à la relecture du rapport ZAP : règle passée en FAIL, CSP complétée, test mis à jour ; troisième scan sans aucune alerte |
| Indicateurs DORA trompeurs (43 % d'échecs) | Le script compte les refus d'approbation comme des échecs de changement | Hypothèses critiquées ; `paths-ignore` évite désormais ces déploiements inutiles |

### Mise à jour de la matrice de conformité

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| **R9** · Tests de sécurité dynamiques en recette avant la production | Scan *baseline* OWASP ZAP, règles FAIL/WARN/IGNORE justifiées ; test de non-régression des en-têtes ; test IAST | `dast.yml` (après le CD et à la demande) ; `tests/test_en_tetes.py` et `tests/test_iast.py` dans la CI | Rapports ZAP HTML et JSON archivés 90 jours ; statut des tests | **Partiellement couverte** : le scan s'exécute **après** le CD, donc après la mise en production, et ne la bloque pas. Proposition : intégrer le scan dans `cd.yml` comme job entre `deploy-recette` et `deploy-production` (`needs`), pour que la production attende un DAST réussi ; compléter le scan *baseline* (passif) par un scan actif en recette |

---

## Conclusion

En quatre jours, VinciTasks est passé d'un code poussé directement sur la branche principale à une chaîne CI/CD contrôlée de bout en bout :

1. **Contrôle des changements** : branche `main` protégée, PR obligatoire, CODEOWNERS, contrôles obligatoires avant fusion.
2. **Intégration continue** : lint, tests sur deux versions de Python, 25 tests dont des tests de non-régression de sécurité.
3. **Livraison continue** : image Docker minimale et non root, publiée par digest, déployée en recette puis en production après approbation, avec retour arrière mesuré à 51 secondes.
4. **Sécurité intégrée (shift left)** : secrets, SAST, SCA, analyse d'image et SBOM bloquants, DAST et IAST, matrice de conformité PSSI avec ses limites.
5. **Mesure** : durées, indicateurs DORA et SLO, avec un regard critique sur leurs hypothèses.

**Prochaines étapes :** intégrer le DAST avant la production (R9), rattacher le SBOM à chaque version livrée (R6), faire valider les exceptions par l'équipe sécurité via CODEOWNERS (R8), mettre en place une supervision de la production pour mesurer un vrai temps de restauration, et ajouter une authentification à l'API.
