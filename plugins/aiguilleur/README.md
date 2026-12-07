# aiguilleur : les bons outils, le bon modèle, le bon effort, sans modèle

Claude Code démarre léger partout. Chaque dossier reçoit son profil à la première ouverture. Rien de tout ça n'appelle un modèle.

| Pièce | Rôle | Coût |
|---|---|---|
| Hook SessionStart | 1re ouverture d'un dossier : plugins du profil et réglages (`effortLevel`, `env`) dans `.claude/settings.local.json` ; serveurs MCP proposés | 0 jeton (message pour Adrien seulement) |
| Rappel conseiller | Prévient au démarrage si `/advisor` est resté actif | 0 jeton |
| Skill `outils` | Ouvre ou coupe un plugin ou serveur MCP pour ce projet | description seulement, sauf usage |
| Skill `fort` | Effort xhigh pour un tour | description seulement, sauf usage |
| Agent `relecteur` | Relecture d'un changement subtil, Sonnet xhigh, ne modifie rien | quand lancé |

Profils, dossiers connus, détection et catalogue : `profils.json`. Un réglage déjà présent dans le projet n'est jamais écrasé. Tout ajout est noté dans `%USERPROFILE%\.aiguilleur\etat.json` et retiré par `outils/config/restaurer.cmd`.

## Profils (dans `profils.json`)

| Profil | Plugins | Serveurs MCP | Réglages |
|---|---|---|---|
| gmod | builds-evo, lua-lsp, econome | | `AGENTS_MAX=3` |
| assets | | atelier, blender, vroid | |
| 3d (dossier avec .blend, .fbx, .glb, .gltf, .vrm) | builds-evo (modele-3d, vues_modele, planche) | blender | |
| optimus | optimus, econome | | |
| web | frontend-design, playground | open-design | |
| dev | superpowers, feature-dev, pr-review-toolkit | | |
| cpp, lua | clangd-lsp, lua-lsp | | |
| plugins-claude | skill-creator, claude-code-setup | | |

Tous les profils posent `effortLevel` high s'il n'est pas déjà réglé dans le projet.

## Choisir modèle et effort

Mesuré au banc du 06/12/2026 (97 essais, 5 tâches, tests cachés, revue à l'aveugle). Conso relative à Sonnet high avec config complète.

| Situation | Réglage | Conso | Qualité mesurée |
|---|---|---|---|
| Travail courant | Sonnet, effort high (posé par profil) | 1x | 100 % des tests cachés, code 8,5/10 |
| Code subtil, bug qui résiste | `/aiguilleur:fort <demande>` (xhigh pour ce tour) ou `/effort xhigh` | 1,65x | code 9/10, bug caché jamais raté |
| Avant un commit critique | agent `relecteur` | un passage | non mesuré en agent |
| Tâche longue et à enjeu | `/advisor opus` au début, `/advisor off` à la fin | 3,6x | bug caché jamais raté ; ne casse pas le cache |
| Plan d'architecture | `/model opusplan` (Opus en mode plan, Sonnet ensuite) | non mesuré | non mesuré |
| Fable en principal ou conseiller | à éviter en routine | 5 à 6x | même note que Sonnet high |
| Jugement d'image (planche de build, de modèle 3D, de vidéo) | `critique-build` ou `critique-modele` (Sonnet) à chaque version, `critique-finale` (Opus) une fois | une planche ~2 à 3k jetons | non mesuré : banc vision à faire (défauts plantés, Sonnet high, xhigh, Opus) |

Règles : décider en début de tâche ; changer de modèle en cours de session relit tout le contexte (la garde de modèle d'econome le bloque au-delà de 30k), activer ou couper le conseiller ne casse pas le cache ; `/advisor` est enregistré pour toutes les sessions, d'où le rappel au démarrage.

## Ordre des coûts
- Ouvrir un outil avant le premier message : gratuit (`/reload-plugins`).
- L'ouvrir au milieu d'une longue conversation : le cache est reconstruit une fois.
- Fermer en fin de session : inutile, la suivante repart du profil.

## Commandes
- Mise en place : `git pull` dans `C:\Project\claude-skills`, puis double-clic sur `outils\config\alleger.cmd` (tests, simulation, allègement ; photo de la config avant).
- Retour arrière : `outils\config\restaurer.cmd`.
- Couper l'aiguilleur pour une session : `set AIGUILLEUR_OFF=1`.
- Connecteurs claude.ai pour une session : `set ENABLE_CLAUDEAI_MCP_SERVERS=true && claude`.
