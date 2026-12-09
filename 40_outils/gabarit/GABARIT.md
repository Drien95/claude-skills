# Gabarit commun des dépôts

La table fait foi : [gabarit.tsv](gabarit.tsv) (version en première ligne). Lue par `normaliser.py` et `audit.py`, aucun dossier écrit dans leur code.

| id | règle |
|---|---|
| G1 | Tous les dossiers racine, hors noms imposés par un outil, sont numérotés de 10 en 10 : 00_lire, 10_sources, 20_donnees, 30_refs, 40_outils, 50_tests, 60_travail, 70_site, 80_panel, 80_natif, 90_archive. |
| G2 | Un nom exigé par un outil (GMod, Git, Claude, Python, GitHub Pages) n'est jamais préfixé. Jamais de numéro sur les sous-dossiers. |
| G3 | Un dossier par sujet reste à la racine, reconnu à sa fiche LECONS.md. |
| G4 | Dossier racine absent de la table : le déplacer (`ranger`) ou le justifier (`hors`), sinon l'audit refuse. |
| G5 | Semver : MAJEUR quand un dossier change de nom ou disparaît, MINEUR pour un ajout. Un dépôt déclare sa version ; même MAJEUR exigé. |

Déclaration, en fin de `audit.toml` de chaque dépôt :

    [gabarit]
    version = "1.0.0"
    figes = ["gamemodes/*"]          # contenu jamais réécrit
    apres = ["commande"]             # régénère les dérivés
    verifier = ["commande"]          # tests, bloquants
    relais = ["tools/*.py"]          # anciens chemins : un relais y reste vers le nouveau (jusqu'à la prochaine version MAJEURE)
    [gabarit.ranger]                 # ancien chemin = nouveau chemin
    [gabarit.hors]                   # dossier = pourquoi il reste hors gabarit
    [[gabarit.remplacer]]            # fichier, de, vers : référence que la règle générale ne voit pas

`audit.py` signale, sans bloquer, les fichiers hors des formats de leur dossier numéroté (colonne `formats`) et les JSON de plus de 100 Ko (à convertir en tsv, jsonl ou sqlite s'ils sont lus par Claude). `[gabarit] formats = "bloquant"` les rend bloquants ; `[[brut]]` ou `chemins_toleres` les excluent.

Application d'un dépôt, en une commande : `ss normaliser <depot> --pr`.

Une ligne `ancien:NOUVEAU` dans la colonne `numero` marque un ancien nom (docs, tools, tests...) : toléré, avec un avis d'audit « non numéroté » tant que le dossier n'est pas rangé (sauf `[gabarit.hors]` ou dossier réduit à des relais). `ss normaliser <depot> --sur-place` applique sans changer de branche.
