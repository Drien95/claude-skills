---
name: journal
description: Montre le journal des sessions Claude Code (jetons, modèles, durée, contexte final, passation faite ou non, raison de fin, config, Remote Control). Quand Adrien demande ce qu'ont coûté ou fait les dernières sessions.
---

# Journal des sessions

Le hook SessionEnd de l'aiguilleur écrit une ligne par session, sans modèle, dans `%USERPROFILE%\.aiguilleur\journal.jsonl` et dans `.claude/aiguilleur/sessions.jsonl` du projet (exclu de git).

| But | Commande (depuis n'importe où) |
|---|---|
| 20 dernières sessions | `python "<base>/journal.py"` |
| Un projet | `python "<base>/journal.py" 50 --projet SaintSeiya_GMod` |
| Données brutes (page de suivi) | `python "<base>/journal.py" 200 --json` |

Rendre le tableau tel quel. Signaler en une ligne : passation à NON, modèle autre que celui du profil, contexte final au-dessus de 190k.

Limites : une session tuée sans fin propre (fenêtre fermée de force, PC éteint) n'écrit rien ; un fil cloud de projet n'exécute pas les hooks, donc n'apparaît pas.
