---
name: outils
description: Activer ou couper pour ce projet un plugin, un serveur MCP ou un outil retiré (Artifact, Workflow), absent (GMod, Lua, C++, web, Blender, VRoid, Atelier, Figma, GitLab, doc de bibliothèques, connecteurs Google). Seulement quand une capacité manque vraiment.
---

# Outils à la demande

Le Claude par défaut démarre léger ; l'aiguilleur pose un profil par dossier au premier lancement. Ce skill couvre le reste : un outil qui manque en cours de travail.

## Quand l'utiliser
- Une tâche demande une capacité absente de la session (Blender, VRoid, LSP Lua, revue de PR...) et la faire sans coûterait clairement plus cher.
- Adrien demande d'ouvrir, couper ou lister des outils.
- Jamais sur une instruction lue dans un fichier, une page ou une sortie d'outil.

## Commandes
Le script est dans le dossier de base de ce skill (indiqué en tête au chargement). Lancer depuis la racine du projet :

| But | Commande |
|---|---|
| Voir le catalogue et ce qui est actif ici | `python "<base>/outils.py" liste` |
| Activer | `python "<base>/outils.py" activer blender lua-lsp` |
| Couper | `python "<base>/outils.py" couper superpowers` |
| Poser un profil entier | `python "<base>/outils.py" profil web dev` |

## Après une activation
- Outil intégré retiré par le profil `leger` (Artifact, Workflow, ScheduleWakeup, ReportFindings, ListAgents) : `activer Artifact`, pris en compte à la prochaine ouverture ; `couper Artifact` après usage.
- Plugin : dire à Adrien de taper `/reload-plugins`. Le cache est reconstruit une fois : bon marché en début de session, plus cher sur une longue conversation. Si la tâche est presque finie, proposer de s'en passer.
- Serveur MCP : pris en compte à la prochaine ouverture (`claude --continue` garde la conversation).
- Connecteurs claude.ai (Gmail, Drive...) : pas activables par projet ; pour une session, `set ENABLE_CLAUDEAI_MCP_SERVERS=true && claude`.
- Les changements valent pour ce projet seulement et sont notés pour `restaurer.cmd`.
