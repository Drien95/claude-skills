# Banc du 09/12/2026 (heures UTC)

Sources : journaux de 87 sessions réelles (08/12 12:00 au 09/12 04:00, la session du banc exclue des totaux), hooks chronométrés sur le PC, `gh run list`. Jetons « mesurés » = champ usage de l'API ; « estimés » = caractères / 3,2.

Rejouer : `python 40_outils/banc_sessions.py SORTIE --depuis 2026-12-08T12:00` puis `python tools/banc_hooks.py SORTIE/hooks_pre.tsv --projet <dossier>`.

| Fichier | Contenu |
|---|---|
| sessions.tsv | départ, pic, réponses, jetons lus, effort, par session |
| composition.tsv | pièces du contexte de départ (estimées) |
| appels.tsv | demarrer.py et pr.py : durée, jetons |
| compactages.tsv, seuils.tsv | compactage réel, test du garde de contexte installé |
| ci.tsv, ci_github.tsv | durées de CI |
| hooks_pre.tsv, hooks_stop.tsv | coût des hooks |

## Faits

- B01 Départ médian : 89 706 le 08/12 avant 22:00 (42 sessions), 61 855 entre 00:00 et 01:50 (17), 56 593 après claude-skills #83 (3).
- B02 Départ après #83 (estimé, session 6c20a9f0) : schémas d'outils 32 858, prompt système 12 284, liste des skills 5 056, CLAUDE.md et mémoire 4 108, agents 2 125, hooks 1 519, outils différés 867.
- B03 Plus gros schémas restants (estimés) : PowerShell 5 658, post_widget 3 532, Agent 2 737, Bash 2 404, AskUserQuestion 1 923.
- B04 demarrer.py (17 appels réels) : 3,8 s, 2 488 jetons de sortie estimés, 6 411 jetons ajoutés au contexte (médianes).
- B05 Un seul compactage automatique observé : à 230 598 jetons, 71 s, résumé de 12 841.
- B06 Seuils installés (econome 0.8.0) : alerte 280 000 (pas 240 000), passation 285 000, blocage 300 000. Aucune alerte dans les journaux. Pic maximal 238 305 : le compactage passe avant ces seuils.
- B07 45 sessions sur 87 dépassent 150 000 jetons, seuil de passation écrit dans les règles.
- B08 Effort : 87 sessions sur 87 en high, aucune en medium, y compris les sessions du sujet rangement.
- B09 Jetons lus : 313,9 M en 2 411 requêtes (130 217 par requête). Le contexte de départ en fait 59,6 %, la part au-delà de 150 000 en fait 6,0 %.
- B10 CI locale complète : claude-skills 67 s, castlevania 31 s, SaintSeiya_GMod 5 s, recherche-gmod 1 s (build et audit seuls, pas ci_local.ps1).
- B11 CI GitHub claude-skills : médiane 84 s avant #93 (59 runs), 31 s après (7). recherche-gmod 14 s, castlevania 37 s, SaintSeiya_GMod sans workflow.
- B12 PreToolUse par appel : Bash 6 hooks (150 ms le plus lent, 666 ms cumulés), PowerShell 4 (160, 471), Read 3 (167, 420), Edit 3 (178, 401). Les hooks tournent en parallèle selon la doc, non vérifié ici.
- B13 Fin de tour : hook le plus lent 0,4 s avec 4 hooks (08/12 après-midi), 1,4 à 2,3 s avec 6 (09/12 vers 02:00).
- B14 PR de bout en bout avec pr.py (claude-skills #96) : 129 s, dont CI locale 76 s et attente de la CI GitHub 41 s. Autre appel réel relevé dans appels.tsv : aucun exploitable.

## Leviers, par gain mesurable

- L1 Alléger encore le départ : PowerShell, post_widget et builds-evo hors build, environ 11 000 jetons estimés, soit environ 8 % des jetons lus. Retrait à tester.
- L2 Moins d'allers-retours : 10 % de requêtes en moins valent environ 10 % de jetons lus (commandes complètes en un appel).
- L3 Compacter ou passer la main à 150 000 : 6 % de jetons lus au plus, coût du compactage à déduire.

## Incidents

- I01 Le banc a créé sa branche dans le clone de travail d'Adrien : `git pull` y a échoué (branche sans suivi). Clone remis sur main à jour (#95), rien de perdu. Règle : travailler dans une copie à part, jamais dans son clone.
- I02 `maj_plugins.py` plante (UnicodeEncodeError, cp1252) quand sa sortie est redirigée ; avec PYTHONIOENCODING=utf-8 il passe, plugins à jour (aiguilleur 0.8.1, builds-evo 0.3.21, econome 0.8.0, optimus 0.3.3).
