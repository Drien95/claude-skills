# Normes de lecture économe : détail et mesures

Source : dépôt privé `Drien95/castlevania-apprentissage` (`LIRE_EN_PREMIER.md`, `NORMES.md`, `40_outils/lecons.py`, `40_outils/vers_tsv.py`, `40_outils/mesures_db.py`, `40_outils/miniatures.py`, `40_outils/regenerer.py`). Mesures du 08-09/12/2026, estimateur de jetons de `lecture.py` (±25 %).

## Mesures
| Mesure | Avant | Après | Décision |
|---|---|---|---|
| Fiches d'attaques SaintSeiya_GMod (94, YAML vers TSV) | 34 400 | 13 100 (-62 %) | garder |
| Mesures JSON en vues TSV (79 fichiers) | 445 000 | 198 000 (-56 %) | garder (seuil : au moins 30 % de gain) |
| Manifeste JSON vers TSV, sans empreintes | 107 000 | 25 000 (-77 %) | garder |
| `T_*.json` (tranches de forme, 9 fichiers) | 400 000 chacun, illisible | schéma ~100, requête 50 à 300 | garder : SQLite local `.cache/`, hors git, reconstruit en 0,2 s |
| Images de plus de 800 px (309) | ~513 000 | ~154 000 (-70 %) | garder : miniature à côté, l'original pour un détail |
| Identifier un script (avant : l'ouvrir) | ~1 400 | ~35 (colonne `quoi`) | garder, description dérivée du fichier |
| Journal en JSONL | 2 050 | 3 000 (+46 %) | écarté |
| En-tête écrit à la main dans chaque fichier | - | - | écarté : 400 fichiers à modifier, se périme ; dérivé à la place. Les nouveaux fichiers commencent par une docstring ou un titre |

## Format de la fiche de sujet
En-tête : `sujet`, `version` (semver), `maj`, `jetons_max: 2000`, `portee` (une ligne). Sections dans l'ordre : `## R` règles, `## N` négatifs prouvés (un essai raté est une leçon), `## O` ouvert, `## P` pièges, `## J` journal (8 lignes gardées, le reste archivé en ajout seul). Une ligne = un fait, nombres avec unité, pointeur `→ chemin` ou `→ S3.28` vérifié par l'outil.

## Index dérivé
Colonnes : `chemin`, `octets`, `jetons`, `domaine`, `type`, `mini`, `quoi`. `quoi` = première ligne de docstring, titre `# `, clés JSON, colonnes TSV, dimensions d'image. Sert à chercher par sens (`grep -i toon MANIFEST.tsv`) sans ouvrir les fichiers. Ne pas ouvrir l'index en entier.

## Base SQLite pour les gros nombres
Les JSON restent la source ; le script construit la base au besoin (`.cache/`, ignoré par git), expose `schema` et `q "SELECT ..."`, plafonne la sortie à 500 lignes. Les tableaux de rayons y sont des BLOB float32 relus par une fonction SQL.

## À ne jamais lire en entier
Index complet, synthèses de plusieurs dizaines de milliers de jetons, JSON de mesures brutes, images originales de plus de 1 500 px quand la miniature suffit. Les écrire dans l'entrée avec leur prix.

## Garder les vues à jour
Une vue dérivée (TSV, index, miniatures) qu'on oublie de régénérer ment. Règle : la source reste la seule chose qu'on édite ; un hook `pre-commit` versionné (`.githooks/`, `core.hooksPath` posé par un script d'installation que l'outil d'écriture appelle seul) régénère les vues, les ajoute au commit et refuse le commit si l'index ou une fiche est incohérent. Modèle : `40_outils/precommit.py` et `40_outils/installer_hooks.py` de `castlevania-apprentissage`. Là où il n'y a pas de hook, un test qui compare la vue à sa régénération (voir SaintSeiya_GMod `tests/docs`).
