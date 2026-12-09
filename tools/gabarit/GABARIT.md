# Gabarit commun des dépôts

La table fait foi : [gabarit.tsv](gabarit.tsv) (version en première ligne). Lue par `normaliser.py` et `audit.py`, aucun dossier écrit dans leur code.

| id | règle |
|---|---|
| G1 | Les dossiers de contenu sont numérotés de 10 en 10 : 20_donnees, 30_refs, 90_archive. |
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
    [gabarit.ranger]                 # ancien chemin = nouveau chemin
    [gabarit.hors]                   # dossier = pourquoi il reste hors gabarit
    [[gabarit.remplacer]]            # fichier, de, vers : référence que la règle générale ne voit pas

`audit.py` signale, sans bloquer, les fichiers hors des formats de leur dossier numéroté (colonne `formats`) et les JSON de plus de 100 Ko (à convertir en tsv, jsonl ou sqlite s'ils sont lus par Claude). `[gabarit] formats = "bloquant"` les rend bloquants ; `[[brut]]` ou `chemins_toleres` les excluent.

Application d'un dépôt, en une commande : `ss normaliser <depot> --pr`.
