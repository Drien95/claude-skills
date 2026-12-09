---
name: norme-git
description: Norme git d'Adrien pour TOUS ses dépôts (branches, commits, PR, versions), en fil cloud comme sur le PC. À charger avant de créer une branche, un commit, une PR ou de monter une version.
---

# Norme git

| Id | Règle |
|---|---|
| G1 | Jamais de commit ni de push sur `main` ou `master`. Branche, PR, Adrien merge. Vaut aussi pour la passation et les leçons |
| G2 | Branche `type/sujet-objet` en minuscules : `lecons/yeux-s11`, `fix/aiguilleur-chemin`. `claude/…` accepté (imposé aux fils cloud) |
| G3 | Types : feat, fix, docs, lecon, lecons, skill, hook, journal, release, chore, refactor, test, perf, ci, build, revert |
| G4 | Commit `type(sujet): résumé` en français, 100 caractères au plus : `lecons(yeux): planches de 64 jugées` |
| G5 | Une PR par sujet. Titre de la forme d'un commit. Corps : ce qui change et la preuve (tests, sortie) |
| G6 | Versions `MAJEUR.MINEUR.CORRECTIF` pour ce qui se livre : correctif = bug, mineur = ajout ou changement de comportement, majeur = rupture. Ligne dans `CHANGELOG.md`. Plugin : `plugin.json` = `marketplace.json` |
| G7 | Jamais `--force` sur une branche partagée. En retard : `git merge origin/main` |

## Contrôle

- PC : le hook de l'aiguilleur pousse la branche, ouvre la PR et prévient si hors norme (il ne bloque pas).
- Fil cloud : pas de hook. Avant de pousser, `python plugins/aiguilleur/hooks/norme_git.py <dépôt>` si claude-skills est cloné, sinon vérifier G1 à G4 à la main.
