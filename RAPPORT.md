# Rapport de TP – CI/CD M1

Nom(s) : Sofyane Ikich
Dépôt : https://github.com/sofyane927/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification
- **Restrict deletions** : empêche la suppression accidentelle de la branche principale.
- **Block force pushes** : empêche de réécrire l'historique et de faire disparaître du code.
- **Require a pull request before merging** : empêche d'envoyer du code sans relecture, cause des incidents de production.
- **Dismiss stale approvals** : une approbation devient invalide si du code est ajouté après la relecture.
- **Require conversation resolution** : aucun commentaire de relecture ne peut être ignoré avant la fusion.
- **Bypass list vide** : personne, même le propriétaire, ne peut contourner les règles.

**Choix : 0 approbation obligatoire.** Je travaille seul sur le dépôt, et GitHub interdit à l'auteur d'une PR de l'approuver. Avec 1 approbation requise, je serais bloqué. Un camarade (hm-950) a relu la PR et laissé un commentaire.

### Preuve du refus de push direct (capture)
Un `git push` direct sur `main` est refusé (GH013 : Repository rule violations, « Changes must be made through a pull request »).

![Refus du push direct](refus-push-direct.png)

### Durée du pipeline avant / après cache
À compléter dans les TP 1B et 1C.

### Difficultés rencontrées
- Le premier `git push` a échoué (Permission denied (publickey)) car aucune clé SSH n'était configurée. J'ai généré une clé ed25519 et ajouté la clé publique dans GitHub.
- Ruff signalait l'absence de saut de ligne en fin de fichier (W292), corrigé avec `ruff check . --fix`.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline