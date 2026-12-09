# claude-skills

Catalogue privé de plugins Claude Code d'Adrien (Drien95). Chaque plugin regroupe un domaine : on l'active ou on le coupe d'un clic, et ses hooks ne tournent que quand il est actif.

| Plugin | Contenu | État |
|---|---|---|
| `builds-evo` | builds GMod pour le serveur EVO : 6 skills de méthode, 6 commandes, 4 agents, hooks des interdits du banc et des scripts, hook d'économie de jetons, contrôles gratuits, serveur MCP du banc, ligne d'état | 0.3.21 |
| `optimus` | coffre OPTIMUS : `/optimus:passation <note>`, fin de fil contrôlée par le script du coffre (aucun hook) | 0.3.3 |
| `econome` | gardes anti-gaspillage de jetons pour tout projet (sorties Bash résumées, gros fichiers par plage, modèle, contexte, sous-agents chers) ; activé par profil de projet (GMod, OPTIMUS) via l'aiguilleur ; voir `plugins/econome/README.md` ; skill `regles` pour les fils cloud, où les hooks ne tournent pas | 0.8.0 |
| `aiguilleur` | profil d'outils, de modèle et d'effort par projet posé sans modèle, outils à la demande, effort fort pour un tour, relecteur, mise en place et retour arrière (`tools/config/`) ; voir `plugins/aiguilleur/README.md` | 0.8.1 |
| `mj-evo` | maîtrise MJ, personnage d'Adler, souffleur | prévu |

## Ce que fait `builds-evo`

**Skills** (chargés seulement quand la tâche en a besoin ; au démarrage, seules leurs descriptions coûtent des tokens, environ 550 en tout) :

| Skill | Quand Claude s'en sert |
|---|---|
| `build-evo` | chef d'orchestre : ordre des étapes, quel skill charger, quand demander l'avis d'Adrien, quand s'arrêter (7,5/10) |
| `composition-scene` | fiche DA, point focal, lumière clé, couleur, gigantisme, infini, goûts d'Adrien |
| `pieces-props` | build.py, règles du collage EVO, 400 posés, matériaux, allègement, recettes |
| `effets-scene-lua` | script Lua de scène : effets, pièges Lua, boîte relative, perf, livraison serveur |
| `vfx-evo` | sorts et effets façon anime (aura, contour, cailloux manga, éclairs) : lib Lua vfx_evo, contrôle à blanc dans un faux GMod, aperçu three.js, planche |
| `modele-3d` | créature, personnage ou objet modelé hors GMod (Blender bpy) : cible validée avant la v1, silhouette d'abord, contrôle automatique à chaque version (`outils/modele3d/controle_modele.py`) |
| `mise-en-scene` | courbe de séquence, révélation, caméra et films, son sans musique, fiche MJ |
| `banc-gmod` | toute commande qui lance, pilote, filme ou ferme GMod |
| `nouvelle-piece` | `/builds-evo:nouvelle-piece <scène> <pièce>` : fiche de pièce + ligne du journal |
| `lecon` | `/builds-evo:lecon <ce qui s'est passé>` : range une erreur corrigée dans le bon skill, par PR |
| `retro` | `/builds-evo:retro <scène>` : rétro de 5 min en fin de build |
| `cahier` | `/builds-evo:cahier <scène>` : cahier des charges complet, validé par Adrien en un message, avant toute construction |
| `da` | `/builds-evo:da` : DA automatique par outils gratuits (fiche complète, palette, maquette capturée, grille pré-remplie, calibration sur les notes d'Adrien) |
| `relais` | `/builds-evo:relais` : passation de 2 Ko en fin d'étape, pour repartir dans une session neuve |
| `conso` | `/builds-evo:conso [scène]` : jetons consommés par scène, pièce et modèle |

Chaque skill a un `SKILL.md` d'une page et des fiches dans `references/` (les 21 fiches de recherche sourcées du 26/11/2026 gardent leur numéro ; la table de correspondance est dans `build-evo/SKILL.md`).

**Agents** (chacun coûte de 10 000 à 30 000 tokens par passage, à lancer aux bons moments) :
- `critique-build` (Sonnet) : note la planche d'une pièce sur la grille 7,5 sans connaître son historique, pour éviter les notes trop gentilles. À chaque planche de décision.
- `allegement` (Sonnet) : propose une variante allégée d'une pièce à rendu égal (méthode du katana 100 → 50). Quand une pièce dépasse son budget.
- `passe-banc` (Sonnet) : exécute une passe à partir d'un ordre écrit (2 corrections au plus), contrôle auto, `banc_passe`, rapport de 10 lignes. Le modèle fort ne sert qu'à concevoir et juger.
- `critique-finale` (modèle fort) : une fois par pièce, avant de l'annoncer finie ; juge contre le cahier et la fiche.

**Serveur MCP `banc`** (outils chargés à la demande, rapports de quelques lignes) : `banc_etat`, `banc_tester`, `banc_nettoyer`, `banc_planche`, `banc_montrer`, `da_fiche` (fiche DA complète ?), `sequence_controler` (rythme de la timeline), `perf_rapport` (profilage), `grille_auto` (grille de contrôle pré-remplie), `palette_extraire`, `color_script`, `maquette_faire` (maquette three.js + captures + mesure), `da_calibrer` (seuils réglés sur les notes d'Adrien), `da_ressemblance` (écart à l'image maîtresse), `da_mesurer` (mesure DA gratuite des captures ; `banc_passe` la lance aussi tout seul). Il enveloppe `sites\gmod-build\banc\banc.py` sans le modifier et applique lui-même les règles : jamais de focus, lancement en éclair seulement avec l'accord d'Adrien, un seul GMod gardé ouvert, collage loin du bâtiment central. Chemin du banc : variable `BANC_PY`. Pillow est nécessaire pour les planches. Après chaque planche, `banc_planche` met à jour le tableau de bord `03-builds/etat-builds.md` du coffre OPTIMUS (encadrés par pièce colorés par la note, jauges, vignette de la dernière planche, avancement de la scène), que Obsidian Git pousse sur main. L'Atelier a déjà son propre MCP (`atelier\mcp_atelier.py`).

**Ligne d'état** (0 token) : `Lac noir › Cathédrale v10 · 218/400 posés · pièce 74/90 · planche 2/3 · note 7 ↓ · Opus · contexte 34 %`. Elle lit `.claude/builds-evo/piece.json`, écrit par `/builds-evo:nouvelle-piece` et tenu à jour par les fils.

**Hooks** (0 token, ils tournent sur le PC et ne parlent que pour bloquer) :

| Hook | Bloque | Demande l'accord d'Adrien |
|---|---|---|
| `garde_banc` (commandes Bash, PowerShell, device_bash) | `--focus` ; lancer GMod par le banc ou l'Atelier sans `--eclair` ; lancer `gmod.exe`, `hl2.exe` ou Steam app 4000 à la main | ouvrir un nouveau GMod (`--lancer --eclair`) ; fermer GMod |
| `garde_lua` (écriture d'un `.lua`) | touches en dur (`KEY_*`, `input.IsKeyDown`, `PlayerButtonDown`…) ; coordonnées de la zone de build du serveur ; musique (`sound.PlayURL`, chemins `music/`, `ost`, `bgm`…) | rien ; il signale seulement un `Vector` littéral très loin du repère |

| `budget` (banc, agents, lectures d'images, messages, début et fin de session) | toute passe du banc sans cahier des charges validé ni fiche DA complète (`fiche_da` de `piece.json`) ; plus de 12 vues par passe ; une 6e passe sans point avec Adrien ; une 2e critique sur la même planche ; la lecture d'une capture quand la planche existe ; l'écriture à la main de `compteurs.json` et `conso.json` | rien ; au début d'une session il relit le relais (2 Ko) ; à la fin de chaque tour il compte les jetons (0 token) |

**Économie de jetons** (l'A2 a pris environ 10 % de la semaine Max) : règles dans `build-evo/references/economie.md`. Cahier des charges d'abord, une session par étape avec un relais court, Sonnet pour les passes et le modèle fort pour concevoir et juger, 5 passes au plus sans point avec Adrien, contrôles gratuits avant toute critique (`outils/controle_auto.py` dans `banc_passe`, `outils/controle_livraison.py` avant la livraison), une critique par planche, la planche plutôt que les captures. La ligne d'état montre les passes depuis le dernier point, l'indice de consommation de la scène et « → /relais » à 60 % de contexte.

Couper un hook ponctuellement, avec l'accord d'Adrien : variable d'environnement `BUILDS_EVO_HOOKS_OFF=garde_banc` (ou `garde_lua`, ou les deux séparés par une virgule).

## Installation sur le PC (Windows)

Prérequis : Claude Code, Git, Python 3.8+ accessible par `python`.

```powershell
cd C:\Project
git clone https://github.com/Drien95/claude-skills.git
```

Puis, dans Claude Code :

```
/plugin marketplace add C:\Project\claude-skills
/plugin install builds-evo@drien95
/plugin install optimus@drien95
```

Le catalogue pointe sur le clone local : après un `git pull` (une PR mergée), `/plugin marketplace update drien95` recharge la nouvelle version. Les commandes `/builds-evo:lecon` et `/builds-evo:nouvelle-piece` partent de ce clone (`CLAUDE_SKILLS_REPO` si le clone est ailleurs) mais travaillent dans un worktree à part : ne jamais changer de branche dans le clone, d'où vient le plugin.

Ligne d'état (les plugins ne peuvent pas la poser eux-mêmes), dans `%USERPROFILE%\.claude\settings.json` :

```json
"statusLine": { "type": "command", "command": "python C:/Project/claude-skills/plugins/builds-evo/statusline/ligne_etat.py" }
```

Vérifier que tout est chargé : `/plugin` (onglet Installed), `/hooks` et `/mcp` (serveur `banc`).

### Mettre à jour après une PR mergée

Double-clic sur `tools\maj-plugins.cmd` (Claude Code fermé de préférence), ou `python tools\maj_plugins.py [--depots] [--sans-git]` :
1. ramène le clone `C:\Project\claude-skills` sur la dernière version de main (`git fetch` + `merge --ff-only` ; le clone doit être sur main, sinon il est laissé tel quel) ;
2. avec `--depots` (mis par le `.cmd`) : fait de même pour `C:\Project\OPTIMUS` et `C:\Project\banque-assets-evo` (autre liste : variable `MAJ_DEPOTS`, chemins séparés par `;`) ; un dépôt absent, hors de main ou avec des modifications qui bloquent est signalé et laissé tel quel ;
3. pour Claude Code par défaut, puis pour `%USERPROFILE%\.claude-gmod` si le dossier existe : `claude plugin marketplace update drien95`, puis `claude plugin update` de chaque plugin drien95 installé (le `marketplace update` seul ne change pas la version installée), et affiche les versions avant -> après.

Redémarrer Claude Code ensuite. Si `claude plugin list` échoue, Claude Code est trop ancien : `claude update`.

### Démarrer une session PC en une commande

`python C:\Project\claude-skills\tools\demarrer.py SUJET` (yeux, cheveux, visage...) : `git pull --ff-only` du dépôt d'apprentissage, puis imprime ensemble la `reprise.md` du sujet, les 15 dernières lignes de sa `vie.txt`, `LIRE_EN_PREMIER.md` et `<sujet>/LECONS.md`, avec une ligne de temps et de jetons. Un seul aller-retour au lieu de 5 ou 6. `--sans-pull`, `--vie N`, `--depot`, `--travail` (ou `DEMARRER_DEPOT`, `DEMARRER_TRAVAIL`).

## Amélioration continue (5 règles, validées le 26/11/2026)

1. **Capturer chaque erreur tout de suite** : `/builds-evo:lecon` après chaque correction ; l'erreur devient une ligne dans le bon skill, sur une branche, pour la PR d'Adrien.
2. **Rétro de 5 min en fin de build** (`/builds-evo:retro`) : ce qui a coûté le plus de versions, ce qui a marché, ce qui manquait ; le journal de mesure dit si on progresse.
3. **Promouvoir ce qui revient** : une erreur vue 2 fois devient un hook ; une méthode qui marche 3 fois monte dans la checklist d'une page.
4. **Ménage tous les 3 ou 4 builds** : supprimer les règles mortes ou en double. Un skill court et à jour vaut mieux qu'un gros.
5. **Bibliothèque de pièces validées** (`pieces-props/references/bibliotheque.md`) : chaque build part de plus haut que le précédent.

## Travailler sur le repo

Voir [CONTRIBUTING.md](CONTRIBUTING.md) : branche + PR, Adrien merge, release + tag, notes de version exhaustives ; chaque erreur corrigée en build devient une ligne dans le bon skill. Tests : `python -m unittest discover -s tests`. Validation : `claude plugin validate plugins/builds-evo`.

## Journal de mesure

[`20_donnees/journal/mesures.md`](20_donnees/journal/mesures.md) : une ligne par pièce (versions, planches, heures, posés, note). Objectif : ≤ 10 versions et ≤ 3 planches par pièce, note ≥ 7,5.
