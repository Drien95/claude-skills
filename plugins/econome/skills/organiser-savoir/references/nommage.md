# Norme des noms, balises, versions et passations

| Id | Règle |
|---|---|
| N1 | Dossiers et fichiers : minuscules, chiffres, `_` `-` `.` ; ni espace ni accent. Exceptions : README.md, CLAUDE.md, LECONS.md, LIRE_EN_PREMIER.md, JOURNAL*.md, CHANGELOG.md |
| N2 | Fichier produit (rendu, planche, `.blend`, export) : `<sujet>_<objet>_vNN.ext` ; jamais écrasé, jamais `_final` ou `_new` |
| N3 | `travail/<sujet>/` : `reprise.md`, `vie.txt`, `scripts/`, `rendus/`, `donnees/`, `archive/` |
| N4 | Balises des faits : OBS mesuré, DED déduit, SRC source, JUG jugement, DEC décision d'Adrien |
| N5 | Branches, commits, PR, versions livrées : skill `econome:norme-git` |
| N6 | L'existant n'est renommé qu'avec l'accord d'Adrien (`norme.py renommages <dossier>` propose seulement) |

## Passation (`travail/<sujet>/reprise.md` et `docs/passation.md`)
```
# Reprise : <sujet>
version: 1.0.0
maj: AAAA-MM-JJ

## État
## Prochaine commande
## Entrées et sorties
## PR ouvertes
## Pièges
```
Règle permanente, à suivre à chaque reprise : toute tâche répétitive ou mécanique passe par un outil écrit ou réutilisé (script, `ss …`), jamais à la main. Une commande = une étape complète.

Une demi-page (2 200 caractères). `## Auto` est écrit par le hook à chaque fin de tour : ne pas l'éditer.

## Qui contrôle
| Quoi | Automatique |
|---|---|
| Passation et noms écrits par Write ou Edit | `hooks/controle_norme.py` |
| Section Auto, version git `refs/passations/<sujet>` (locale), passation forcée à 285k | `hooks/passation.py` (Stop) |
| Fichiers créés par un script, renommages | `python hooks/norme.py renommages <dossier>` (à la main) |
