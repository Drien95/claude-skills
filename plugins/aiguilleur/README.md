# aiguilleur : les bons outils, le bon modèle, le bon effort, sans modèle

Claude Code démarre léger partout. Chaque dossier reçoit son profil à la première ouverture. Rien de tout ça n'appelle un modèle.

| Pièce | Rôle | Coût |
|---|---|---|
| Hook SessionStart | 1re ouverture d'un dossier : plugins du profil et réglages (`model`, `effortLevel`, `env`) dans `.claude/settings.local.json` ; serveurs MCP proposés. À chaque démarrage : modèle et effort reposés s'ils manquent, puis bandeau | 0 jeton, sauf écart au profil ou Remote Control (une ligne) |
| Bandeau de démarrage | « modèle, effort, conseiller, plugins, config » ; « ÉCART » et la commande à taper si la session n'est pas sur le profil | idem |
| Ligne d'état (`statusline/ligne.py`) | En continu : modèle, effort, conseiller, contexte, coût $ et €, forfait 5 h et semaine, sous-agents, sessions ouvertes, point d'entrée. Pose : `python statusline/installer.py` (retrait : `installer.py retirer`) | 0 jeton |
| Hook Stop (passation automatique) | Fin d'une réponse après un ou des commits qui ne mettent pas à jour `docs/passation.md` (ou `PASSATION.md`) : la fin est refusée une fois avec la consigne de mettre la passation à jour et de la committer. Une demande par session et par état du dépôt, jamais en boucle. `AIGUILLEUR_PASSATION=0` la coupe, `=chemin` en choisit un autre. Le bandeau signale aussi une passation en retard au démarrage | 0 jeton tant qu'elle est à jour ; sinon le tour de passation |
| Hook Stop (poussée automatique) | Fin d'une réponse : la branche de travail en avance est poussée (`git push -u origin <branche>:refs/heads/<branche>`, **jamais --force**) et sa PR ouverte avec `gh` si elle manque. **main et master ne sont jamais poussés.** Dépôts vus : celui du projet et les clones sous `poussee.racines` (`C:\Project`, 3 niveaux au plus, sans les worktrees), reconnus à leur origine quand elle est dans `poussee.depots`. Ramène l'amont sur `origin/<branche>`. Prévient (une fois par état) : commits sur main, divergence, fetch, poussée ou PR en échec, branche ou commit hors norme (`hooks/norme_git.py`, skill `econome:norme-git` ; poussé quand même). `AIGUILLEUR_POUSSEE=0` le coupe, `AIGUILLEUR_POUSSEE_DOSSIERS` ajoute des dossiers, `AIGUILLEUR_POUSSEE_RACINES` remplace les racines. Journal : `~/.aiguilleur/poussee.log` | 0 jeton sauf alerte |
| Hook SessionEnd | Une ligne par session dans `~/.aiguilleur/journal.jsonl` et `.claude/aiguilleur/sessions.jsonl` : jetons, modèles, durée, contexte final, passation, raison de fin | 0 jeton |
| Skill `journal` | Tableau des dernières sessions (`--projet`, `--json`) | description seulement, sauf usage |
| Skill `concevoir` | Un tour sur Opus (plan, critique), tapé `/aiguilleur:concevoir` | description seulement, sauf usage |
| Rappel conseiller | Prévient au démarrage si `/advisor` est resté actif | 0 jeton |
| Skill `outils` | Ouvre ou coupe un plugin ou serveur MCP pour ce projet | description seulement, sauf usage |
| Skill `fort` | Effort xhigh pour un tour | description seulement, sauf usage |
| Agent `relecteur` | Relecture d'un changement subtil, Sonnet xhigh, ne modifie rien | quand lancé |

Profils, dossiers connus, détection et catalogue : `profils.json`. Un réglage déjà présent dans le projet n'est jamais écrasé. Tout ajout est noté dans `%USERPROFILE%\.aiguilleur\etat.json` et retiré par `outils/config/restaurer.cmd`.

## Profils (dans `profils.json`)

| Profil | Plugins | Serveurs MCP | Réglages |
|---|---|---|---|
| gmod | builds-evo, lua-lsp, econome | | `model` sonnet, `AGENTS_MAX=3` |
| assets | | atelier, blender, vroid | |
| 3d (dossier avec .blend, .fbx, .glb, .gltf, .vrm) | builds-evo (modele-3d, vues_modele, planche) | blender | |
| optimus | optimus, econome | | |
| web | frontend-design, playground | open-design | |
| dev | superpowers, feature-dev, pr-review-toolkit | | |
| cpp, lua | clangd-lsp, lua-lsp | | |
| plugins-claude | skill-creator, claude-code-setup | | |
| leger (SaintSeiya_GMod) | coupe security-guidance, code-review, claude-md-management (clé `sans`) | | `disableClaudeAiConnectors` true (Gmail, Drive, Docs...) |

Tous les profils posent `effortLevel` medium dans `settings.local.json` s'il n'y est pas déjà (le local passe avant `settings.json`). Un `high` posé par l'aiguilleur avant la 0.13.0 passe à medium au démarrage suivant, une seule fois. `model` et `advisorModel` ne sont posés que s'ils manquent partout dans le projet.

## Ce qui est garanti, ce qui ne l'est pas (vérifié le 08/12/2026, Claude Code 2.1.339)

| Point | État |
|---|---|
| `model` et `effortLevel` du projet (`settings.json` ou `settings.local.json`) choisissent le modèle et l'effort de toute session ouverte dans le dossier, quel que soit le lanceur (terminal, `lancer.cmd`, Remote Control, app) | garanti par la doc et vérifié (`claude-sonnet-5-5` au démarrage) |
| Effort affiché au bandeau | estimation d'après les réglages et `CLAUDE_CODE_EFFORT_LEVEL` : l'entrée du hook SessionStart ne contient ni `effort` ni `--effort` (vérifié 2.1.339). Le réel : ligne d'état (`effort.level`) et tableau de bord |
| `effortLevel` dans `~/.claude/settings.json` | ignoré par Claude Code pour les modèles 5.5 : seul le niveau projet compte |
| Dossier non approuvé (« Do you trust this folder ? » jamais accepté dans CE dossier de config) | `model` du projet ignoré. `.claude` et `.claude-gmod` ont chacun leur liste de dossiers approuvés |
| Plus fort que le projet | `/model` ou le choix de modèle de l'app pour la session, `--model`, `ANTHROPIC_MODEL`, `CLAUDE_CODE_EFFORT_LEVEL`. Le bandeau les montre et signale l'écart, il ne peut pas les annuler |
| 1re ouverture d'un dossier | le réglage est posé pendant le démarrage : il vaut dès la session suivante ; le bandeau le dit |
| Bandeau dans l'app de bureau | l'app n'affiche pas le `systemMessage` d'un hook (vu le 08/12) : le bandeau est donc aussi donné au modèle, qui le dit à sa 1re réponse (~150 jetons). Dans le terminal il s'affiche seul |
| Hooks (bandeau, journal) | tournent en local et en Remote Control ; pas dans les fils cloud de projet (constat du 08/12) |
| `RTK_DISABLED=1` | retiré du profil gmod : sans effet, ni sur le hook `rtk hook claude` ni à l'exécution de `rtk git status` (essai du 08/12, rtk 1.1.0). Le hook RTK est dans `~/.claude` seulement, pas dans `.claude-gmod` : le couper pour `.claude` = retirer ce hook de `~/.claude/settings.json` (tous les projets) |
| Connecteurs claude.ai (`disableClaudeAiConnectors`) | coupés pour les sessions terminal et `lancer.cmd` ; l'app de bureau (et la Remote Control lancée depuis l'app) les fournit elle-même, aucun réglage ne les atteint : les déconnecter sur claude.ai/customize/connectors |
| « RC » dans la ligne d'état | absent quand la Remote Control vient de l'app de bureau (`CLAUDE_CODE_BRIDGE_SESSION_ID` non posé) ; le point d'entrée `claude-desktop` s'affiche |
| Passation automatique | le hook ne voit que git : rien sans commit. Ne tourne pas dans les fils cloud de projet (skill `passation-saint-seiya` là-bas) |
| Poussée automatique | testée sur dépôts jetables (origine nue) : poussée, amont corrigé, divergence, main interdit, fetch et poussée en échec. Sur le PC (09/12) : une poussée de SaintSeiya_GMod journalisée ; le clone d'apprentissage était manqué en 0.5.0 (chemin codé en dur), corrigé en 0.5.1. Ne tourne pas dans les fils cloud. Une poussée LFS longue peut atteindre le délai (100 s) : prévenu, reprise au tour suivant |
| Journal | rien si la session est tuée sans fin propre (fenêtre fermée de force, PC éteint) |

## Choisir modèle et effort

Réglage du 30/12/2026, d'après la [doc officielle de l'effort](https://platform.claude.com/docs/en/build-with-claude/effort) : Sonnet 5.6, Opus 5.6 et Haiku 5.5 partent de `medium`. Pas encore mesuré au banc sur ces modèles.

| Situation | Réglage |
|---|---|
| Travail courant (étude, notes, modelage, code, calculs, contrôles) | Sonnet 5.6, `medium` (posé par profil) |
| Même bug raté deux fois | Sonnet 5.6, `/effort high` |
| Code subtil (calculs, bornes, sécurité, données) | `/aiguilleur:fort <demande>` (xhigh pour ce tour) ; agent `relecteur` avant un commit critique |
| Passages à comparer | même modèle et même effort pour tous |
| Conception et critique finale | `/aiguilleur:concevoir <demande>` (Opus 5.6 `medium`), `high` si gros enjeu |
| Question simple | Haiku 5.5, `low` |
| Jugement d'image (planche de build, de modèle 3D, de vidéo) | `critique-build` ou `critique-modele` (Sonnet) à chaque version, `critique-finale` (Opus) une fois |

Banc du 06/12/2026 (97 essais, anciens modèles) : Sonnet high 1x, xhigh 1,65x (code 9/10 contre 8,5), advisor Opus 2x à 3,6x. Fable et advisor Fable déconseillés d'après ce banc, **pas remesurés depuis Fable 5.2**.

L'aiguilleur ne tourne pas dans les fils de projet : là, le coordinateur choisit d'après les instructions du projet.

Règles : décider en début de tâche ; changer de modèle en cours de session relit tout le contexte (la garde de modèle d'econome le bloque au-delà de 30k), activer ou couper le conseiller ne casse pas le cache ; `/advisor` est enregistré pour toutes les sessions, d'où le rappel au démarrage.

## Ordre des coûts
- Ouvrir un outil avant le premier message : gratuit (`/reload-plugins`).
- L'ouvrir au milieu d'une longue conversation : le cache est reconstruit une fois.
- Fermer en fin de session : inutile, la suivante repart du profil.

## Tableau de bord des sessions (Windows)
`/aiguilleur:tableau`, ou « tableau de bord › » sur la carte de démarrage. Une ligne par session ouverte, relue toutes les 4 s dans `sessions/`, `projects/` et `subagents/` de chaque dossier `.claude*` (0 jeton). Pas de coût en euros (abonnement) : des jetons. Les fils cloud n'écrivent rien sur le PC et n'y figurent pas.

## Commandes
- Mise en place : `git pull` dans `C:\Project\claude-skills`, puis double-clic sur `40_outils\config\alleger.cmd` (tests, simulation, allègement ; photo de la config avant).
- Retour arrière : `40_outils\config\restaurer.cmd`.
- Couper l'aiguilleur pour une session : `set AIGUILLEUR_OFF=1`.
- Connecteurs claude.ai pour une session : `set ENABLE_CLAUDEAI_MCP_SERVERS=true && claude`.
