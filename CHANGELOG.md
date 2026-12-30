# Changelog

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), versions [semver](https://semver.org/lang/fr/) par plugin.

## Non publié

- [econome 0.13.0] Seuils de contexte relevés (demande d'Adrien, 24/12/2026) : rappel 350k, passation demandée 380k, repère haut 400k (étaient 190k, 200k, 220k). Plus aucun blocage de message ; `!force` disparaît, `GARDE_BLOCAGE` devient `GARDE_HAUT`.
- [aiguilleur 0.13.0] Effort par défaut `medium` (défaut officiel de Sonnet 5.6, Opus 5.6, Haiku 5.5), `concevoir` en medium, tableau modèle/effort refait avec Haiku 5.5. Un `high` posé par l'aiguilleur passe à medium une fois ; `demarrer.py` ne force l'env medium que pour les sujets de `efforts_sujets`.
- [aiguilleur 0.12.0] Fenêtre de compactage à 450 000 (était 262 144) ; un dossier resté à l'ancienne valeur est mis à jour au démarrage.
- [aiguilleur 0.11.0] `demarrer.py` lance le point d'état toutes les 10 min depuis le worktree que nomme reprise.md ; le hook de fin de session l'arrête.
- outils : gabarit commun 1.0.0 des dépôts (`outils/gabarit/`), `normaliser.py`, structure et version vérifiées par `audit.py`.
- [econome 0.7.0] Règle d'Adrien « des outils, pas à la main » : dans `regles` et le modèle de passation ; hook de rappel au 5e fichier retouché par Edit.

- Audit à 0 trou et bloquant au commit et en CI. Les outils déduisent le dossier des projets de leur place (`SS_PROJETS` pour forcer).

- `outils/audit.py` : liste le statut de chaque fichier de savoir et de données (généré, vérifié, non vérifié) et échoue s'il reste un trou. Déclarations par dépôt dans `audit.toml` ; branchement au commit et en CI à suivre, dépôt par dépôt.

- [aiguilleur 0.7.0] Départ allégé : le profil `leger` retire Artifact, Workflow, ScheduleWakeup, ReportFindings et ListAgents (« active Artifact » pour en reprendre un). Le bandeau donne la version de chaque plugin.

- `outils/derives.py` : `marketplace.json` et les versions du README générés depuis les `plugin.json` (hook pre-commit, test en CI). Le README annonçait encore builds-evo 0.3.0 et econome 0.2.0.

- Dépôt : `outils/maj_plugins.py` se relance quand sa propre mise à jour vient d'arriver (09/12/2026). Cause d'econome resté en 0.4.0 sur les portées project et local : le script ramenait le clone sur main mais continuait avec l'ancien code, qui ne traitait pas ces portées. Test `tests/test_maj_plugins.py`.

- Dépôt : `outils/sauvegarder.py` (09/12/2026, demande d'Adrien : ne rien perdre) : copie additive vers D: des dossiers de travail Saint Seiya seulement : miroir git (branches, tags, stash), instantané versionné du non commité (dont atelier_tete, sans git), dossiers lourds hors git et conversations Claude (effacées après 30 jours par défaut). Tests `tests/test_sauvegarder.py`.

- Dépôt : `outils/demarrer.py SUJET` (08/12/2026, demande d'Adrien : démarrer une session PC « en quelques secondes ») : en une commande, `git pull --ff-only` du dépôt castlevania-apprentissage puis `reprise.md` du sujet, 15 dernières lignes de `vie.txt` (avec l'âge du fichier), `LIRE_EN_PREMIER.md` et `<sujet>/LECONS.md`, plus une ligne de temps et de jetons. Pièce absente ou pull en échec : dit, la lecture continue. Mesuré sur un clone réel (jetable, sans le PC) : 0,9 s et ~2 600 jetons pour tout le démarrage, pull compris. Tests `tests/test_demarrer.py`.

- Dépôt : `outils/serveurs_rc.py` et `outils/serveurs-rc.cmd` (08/12/2026, demande d'Adrien) : serveur `claude remote-control` en terminal pour RECHERCHE_GMOD et SaintSeiya_GMod, démarré à l'ouverture de session Windows (un .cmd par dossier dans Démarrage, fenêtre réduite), relancé s'il s'arrête, un seul par dossier. Raison : session lancée par l'app de bureau = ~90 000 jetons au départ, par le serveur terminal = ~58 000 (mesures du 08/12/2026). Tests `tests/test_serveurs_rc.py`.

- Dépôt : `outils/maj_plugins.py` et `outils/maj-plugins.cmd` (double-clic, 05/12/2026, demande d'Adrien) : clone claude-skills ramené sur main (`--ff-only`), OPTIMUS et la banque en option (`--depots`), puis `claude plugin marketplace update drien95` et `claude plugin update` de chaque plugin drien95 dans Claude Code par défaut et dans `.claude-gmod`. Tests `tests/test_maj_plugins.py`.

## [econome 0.6.0] - 2026-12-09
- Seuils de contexte relevés et fixes (demande d'Adrien) : passation forcée à 150k (avant 120k), rappel à 160k (avant 100k), blocage à 190k (avant 150k). Décalage selon le départ et `GARDE_BASE` retirés. Fenêtre des modèles actuels mesurée à 1 000 000. Test `test_econome_norme` : contexte simulé porté de 130k à 160k pour passer le seuil de passation de 150k.

## [aiguilleur 0.6.1] - 2026-12-09
- Journal : contexte final signalé au-dessus de 190k (avant 150k).

## [econome 0.5.0] - 2026-12-09
- Garde des sources brutes ; passation automatique (Stop) et forcée à 120k ; norme des noms et des passations contrôlée après écriture.
- demarrer.py : résumé des dépendances ; maj_plugins.py : installations par projet et local.

## [aiguilleur 0.6.0] - 2026-12-09

- La poussée automatique manquait le clone castlevania-apprentissage (chemin codé en dur inexistant). Les clones sont maintenant cherchés sous `poussee.racines` et reconnus à leur origine.
- Demande d'Adrien (09/12) : on travaille en branche et par PR. main et master ne sont plus jamais poussés ; la PR est ouverte avec `gh` ; contrôle des noms de branche et des commits (`hooks/norme_git.py`).
- Les tests n'atteignent plus les vrais dépôts du PC.

## [econome 0.4.0] - 2026-12-09

- Skill `norme-git` (branches, commits, PR, versions) pour tous les dépôts ; renvoi depuis `regles`.

## [aiguilleur 0.5.0] - 2026-12-09

- Hook Stop `poussee.py` : push automatique en fin de tour (demande d'Adrien, 08/12/2026 : le `main` local de SaintSeiya_GMod avait 17 commits jamais poussés et suivait `origin/claude/project-thread-9uu98g`). Pousse les commits en avance de la branche courante vers `origin/<même nom>` (`push -u`, jamais --force), corrige l'amont s'il est ailleurs, couvre le dépôt du projet et SaintSeiya_GMod, castlevania-apprentissage (main autorisé) et claude-skills (main refusé) via `poussee` dans `profils.json`. Prévient une fois par état au lieu de pousser : divergence, retard, commits sur un main interdit, fetch ou poussée en échec. Aucun accès réseau sans commit en avance. `AIGUILLEUR_POUSSEE=0` le coupe. Tests `tests/test_poussee.py` (17, origine nue jetable).

## [econome 0.3.0] - 2026-12-09

- Norme de lecture économe (09/12/2026, demande d'Adrien : « ça doit être une norme ») : skill `organiser-savoir` + `outils/lecture.py` (jetons, quoi, tsv, mini, fiche) + `references/normes.md`. Norme tirée des mesures de `castlevania-apprentissage` et de SaintSeiya_GMod : entrée courte, fiches sous 2 000 jetons, un fait par ligne, TSV (-56 à -77 %), SQLite pour les gros JSON (400 000 -> 50-300 jetons la requête), miniatures (vue -70 %), description d'une ligne dérivée (identifier un script 1 400 -> 35) ; JSONL écarté (+46 %). `econome:regles` y renvoie (§6). Coût au démarrage : la description du skill (~75 jetons). Tests `tests/test_organiser_savoir.py`.

## [aiguilleur 0.4.4] - 2026-12-08

- Profil `leger` (RECHERCHE_GMOD et SaintSeiya_GMod) : `skillOverrides` coupe les 14 skills claude.ai synchronisés (docx, pdf, pptx, xlsx, computer-use, navigateurs, google-workspace...) sauf `passation-saint-seiya`. Mesuré le 08/12/2026 sur le PC (`claude -p`, Claude Code 2.1.337) : 37 000 -> 33 860 jetons au départ (-3 150, -8,5 %). Clés préfixées `anthropic-skills:` (les clés courtes coupaient aussi le `deep-research` intégré). Posé à chaque démarrage s'il manque dans le projet (`skillOverrides` rejoint `IMPOSES`), réversible : supprimer la clé de `.claude/settings.local.json`. Ne touche pas aux skills de plugins (builds-evo : `skillOverrides` ne les couvre pas).

## [aiguilleur 0.4.3] - 2026-12-08

- Sessions lancées par `claude remote-control` (serveur terminal, entrypoint `sdk-cli`, sans pont) : reconnues comme distantes. Le bandeau passait seulement par le systemMessage, que ces clients n'affichent pas : il arrive maintenant au modèle (« Dis cette ligne à Adrien »), et le journal marque `remote_control` vrai et note l'`entrypoint`. Remarque : `claude -p` a aussi l'entrypoint `sdk-cli` et reçoit donc cette ligne en plus. Cause trouvée le 08/12/2026 par le fil des yeux (session sans bandeau, départ 65k).

## [econome 0.2.2] - 2026-12-08

- Garde de contexte : seuils décalés du poids de départ de la session (au-delà de `GARDE_BASE`, 45 000, plafond 60 000). Mesure du 08/12/2026 : une session lancée depuis l'app de bureau démarre à ~90 000 jetons (42 000 en terminal, quel que soit le dossier), alors que `settings.local.json` fixait 100k/150k : l'alerte sonnait dès le 1er message et le blocage tombait après 1 ou 2 tours. Désormais 145k/195k pour un départ à 90k ; terminal inchangé. Tests ajoutés.

## [econome 0.2.1] - 2026-12-08

- Coupe-sorties : plus de réécriture en mode auto. Le classifieur contrôle la commande de Claude ; une commande changée ensuite par un hook sans décision de permission est refusée (« a hook changed this call's input after auto mode reviewed it »), ce qui a bloqué une commande dans RECHERCHE_GMOD (08/12/2026, fil des références). `COUPE_SORTIES_AUTO=1` pour forcer. Pas de `allow` : il sauterait le contrôle du mode auto. Test ajouté.

## [aiguilleur 0.4.2] - 2026-12-08

- Profil du dossier RECHERCHE_GMOD : `gmod` + `leger` (comme SaintSeiya_GMod). Le bandeau y montrait encore code-review, security-guidance et claude-md-management, qui font partie du socle et que seul `leger` coupe. `leger` coupe aussi les connecteurs claude.ai pour le terminal (l'app de bureau et la Remote Control lancée depuis l'app les gardent).

## [aiguilleur 0.4.1] - 2026-12-08

- Effort : le profil pose `effortLevel` high dans `settings.local.json` même si `settings.json` du projet en fixe un autre (le local passe avant le projet). Cause trouvée sur le PC : `RECHERCHE_GMOD/.claude/settings.json` (suivi par git) fixe `effortLevel` medium, et l'aiguilleur ne posait rien « s'il existe déjà dans le projet » : les sessions Remote Control de ce dossier tournaient en medium. `model` et `advisorModel` restent respectés tels quels.
- Bandeau : dit que l'effort est une estimation d'après les réglages (le démarrage ne reçoit ni `effort` ni `--effort`) et renvoie à la ligne d'état et au tableau de bord pour le vrai.

## [aiguilleur 0.4.0] - 2026-12-08

- Tableau de bord Windows des sessions Claude Code ouvertes (demande d'Adrien) : modèle, effort, conseiller, jetons, contexte, agents, dernière activité, Remote Control ; configs `.claude*` ; déplaçable (position gardée). Ouverture : « tableau de bord › » sur la carte de démarrage, ou `/aiguilleur:tableau`. Les fils cloud n'y figurent pas.

## [aiguilleur 0.3.0] - 2026-12-08

- Carte de démarrage sur le bureau Windows (08/12/2026, demande d'Adrien) : modèle, effort, plugins, MCP et écarts ; déplaçable (position gardée), s'efface après 20 s, coupure `AIGUILLEUR_CARTE=0`.

## [builds-evo 0.3.18] - 2026-12-08

- Hook SessionStart `rangement.py` (08/12/2026, demande d'Adrien : tout automatisé). Si le projet a `tools/rangement/ranger.py` (SaintSeiya_GMod), il range les planches posées à la racine de `refs/<domaine>/` dans `courant/` et archive l'ancienne version ; rien n'est supprimé. Coupure : `BUILDS_EVO_HOOKS_OFF=rangement`. Tests dans `tests/test_hooks.py`.

## [builds-evo 0.3.19] - 2026-12-08

- `rangement.py` : CI Windows rouge après la PR 62 (la sortie de `ranger.py` sortait en cp1252 et était lue en UTF-8, accents perdus). Le hook lance maintenant le script avec `PYTHONIOENCODING=utf-8`. Reproduit avec `PYTHONIOENCODING=cp1252` (2 échecs avant, 0 après).

## [aiguilleur 0.2.9] - 2026-12-08

- Bandeau invisible dans l'app de bureau (Adrien, 08/12 : visible dans le terminal, pas sur le PC en app ; le hook a bien tourné, le journal et le bandeau existent dans le transcript) : l'app n'affiche pas le `systemMessage` d'un hook. Quand `CLAUDE_CODE_ENTRYPOINT` commence par `claude-desktop`, le bandeau part aussi dans le contexte du modèle, qui le dit en une phrase à la première réponse (comme en Remote Control). Coût : environ 150 jetons par session dans l'app.

## [aiguilleur 0.2.8] - 2026-12-08

- Faux écart à la 1re ouverture (essai `claude -p --model claude-sonnet-5-5`, 08/12) : le démarrage ne donne pas toujours le modèle de la session, et le bandeau affirmait « Opus sur Max ». Il dit maintenant que le modèle n'est pas lu et de vérifier avec `/model`, sans l'affirmer.

## [aiguilleur 0.2.7] - 2026-12-08

- Essai réel en `claude -p` (08/12) : le hook Stop se déclenche et la passation est faite et committée sans boucle ; mais `docs/passation.md` du projet fait 10,6 Ko pour 2 Ko visés et Claude le signalait sans condenser. La demande dit maintenant la taille et réclame la condensation au-delà de 2 Ko. Constats notés : le plugin n'est installé qu'en portée locale (SaintSeiya_GMod), le bandeau de la 1re ouverture lit le modèle du compte et non `--model`.

## [aiguilleur 0.2.6] - 2026-12-08

- Essai réel de la 0.2.5 sur le PC : (1) le bandeau annonce maintenant la coupe des connecteurs claude.ai (`disableClaudeAiConnectors`), posée sans rien dire en 0.2.5. (2) `RTK_DISABLED=1` retiré du profil gmod : il ne désactive RTK ni dans le hook ni à l'exécution (rtk 1.1.0), l'avoir posé laissait croire le contraire.

## [aiguilleur 0.2.5] - 2026-12-08

- Passation automatique (Adrien, 08/12/2026 : « faire automatiquement la passation ») : hook Stop `hooks/passation.py`. Après un commit qui ne met pas à jour `docs/passation.md` (ou `PASSATION.md`), la fin de la réponse est refusée une fois avec la consigne de mettre la passation à jour (date, fait, reste, prochaine étape, 2 Ko) et de la committer ; une seule demande par session et par HEAD, jamais quand `stop_hook_active`. Le bandeau de démarrage signale une passation en retard, le journal note `passation_retard` (commits non couverts à la fin). `AIGUILLEUR_PASSATION=0` coupe, `=chemin` choisit le fichier. Tests `PassationAuto`.
- Profil `leger` et clé `sans` (inventaire du 08/12 sur le PC : 12 plugins dont 5 intégrés, 14 MCP dont 7 connecteurs claude.ai) : SaintSeiya_GMod coupe security-guidance (9 hooks), code-review et claude-md-management du socle, et pose `disableClaudeAiConnectors` (Gmail, Drive, Docs, Sheets, Slides, Calendar, Claude Docs). Sans effet sur les connecteurs dans l'app de bureau (doc Claude Code).
- Ligne d'état : la ligne de builds-evo répétait modèle, contexte et coût ; ces morceaux sont retirés, le reste (scène, pièces posées) est gardé.
- README : `RTK_DISABLED=1` ne coupe pas la réécriture du hook RTK (essai réel rtk 1.1.0) ; « RC » absent en Remote Control lancée depuis l'app.

## [aiguilleur 0.2.4] - 2026-12-08

- CI Windows rouge après la PR 56 : le test écrivait sa fausse ligne d'avant en cp1252 (Python la refusait), le code n'était pas en cause. Test corrigé ; un échec de la ligne d'avant est maintenant écrit sur stderr pour le diagnostic.

## [aiguilleur 0.2.3] - 2026-12-08

- Essai réel du 0.2.1 sur le PC (08/12/2026) : Sonnet high, bandeau Windows et conseiller Opus OK ; quatre défauts corrigés. (1) Contexte léger automatique : à chaque démarrage d'un dossier profilé, les plugins activés au niveau utilisateur hors socle et hors profil (figma, gitlab, superpowers...) sont coupés pour ce dossier (`enabledPlugins` false en local), et les serveurs MCP utilisateur hors profil (vroid, atelier...) aussi, par la liste `disabledMcpServers` du dossier dans `.claude.json` (celle de `/mcp`) : `disabledMcpjsonServers` ne vise que `.mcp.json` et ne coupait rien. Effet à la session suivante, signalé au bandeau ; « active X » le rallume et le garde. Commande `outils.py nettoyer`. Vérifié avec Claude Code 2.1.339 : `vroid` passe à « Disabled for this project » à la 2e session. (2) `outils.py couper vroid` sans catalogue : les serveurs déclarés dans `.claude.json` sont reconnus. (3) Ligne d'état : l'ancienne ligne (builds-evo) est lancée sans passer par cmd.exe, dont les guillemets la cassaient sous Windows (CI). (4) Journal : avec le conseiller, `contexte_debut` lit la 1re entrée de `usage.iterations` (128 736 affichés au lieu d'environ 64 000).

## [aiguilleur 0.2.2] - 2026-12-08

- Ligne d'état continue (08/12/2026, Adrien : « nombre de fils, sous-agents, cli, contexte, coût... avec modèle ») : `statusline/ligne.py`, 0 jeton, mise à jour à chaque échange et toutes les 30 s : modèle, effort, conseiller, contexte (% et jetons), coût de la session en $ et € (équivalent API, taux `AIGUILLEUR_EUR_PAR_USD`, défaut 0,86), forfait 5 h et semaine, sous-agents lancés (transcript relu par la fin seulement), sessions ouvertes sur le PC (transcripts écrits depuis moins de 15 min, toutes configs), point d'entrée et config, Remote Control. `statusline/installer.py` la pose dans `~/.claude` et `~/.claude-gmod` (une ligne d'état est un réglage utilisateur, un plugin ne peut pas la poser) ; la ligne d'avant (builds-evo) reste affichée au-dessus ; `installer.py retirer` la remet. Vu dans un vrai terminal Claude Code 2.1.339 (tmux) : bandeau et ligne affichés. Tests `tests/test_ligne_aiguilleur.py`. La ligne d'état est une fonction du terminal : rien dans la doc ne dit qu'elle s'affiche dans l'app ou à distance.

## [aiguilleur 0.2.1] - 2026-12-08

- Modes alignés sur le banc du 06/12/2026 (Adrien, 08/12/2026) : par défaut Sonnet high sans conseiller, contexte léger ; code subtil `/effort xhigh` ; longue tâche à enjeu `/advisor opus` (×2 en contexte léger, ×3,6 en config complète) ; jamais Fable, advisor Fable ni Opus seul. Le bandeau dit le mode actif (courant, code subtil, grande tâche) et les commandes de bascule. Journal : contexte de départ (1er appel), appels au conseiller (`server_tool_use` « advisor ») et ses jetons (`usage.iterations`, `advisor_message`).
- Outils dans le bandeau (profil, plugins actifs, serveurs MCP chargés : utilisateur, local, `.mcp.json`) et dans le journal (`outils.py activer | couper | profil` lancés pendant la session). Vérifié avec Claude Code 2.1.339 : `outils.py activer blender` puis session suivante avec le serveur `blender` chargé, `couper blender` puis session sans lui. Un serveur MCP activé vaut à la prochaine ouverture ; un plugin dès `/reload-plugins`.
- SaintSeiya_GMod : profil `gmod` + `blender` au lieu de `gmod` + `assets` (VRoid retiré, 59 outils, « pas de VRoid » du 07/12). Un profil changé dans `profils.json` s'applique maintenant à un dossier déjà connu au démarrage suivant.
- Windows : le hook de démarrage écrivait son JSON avec des accents dans l'encodage de la console (cp1252), illisible en UTF-8 : bandeau perdu sur le PC. JSON en ASCII échappé, `journal.py` en UTF-8. Vu sur la CI Windows de la PR 53 ; reproduit avec `PYTHONIOENCODING=cp1252` (9 erreurs avant, 0 après).

## [builds-evo 0.3.17] - 2026-12-08

- `garde_banc` : faux positifs relevés en Remote Control le 08/12/2026 (commande refusée parce qu'elle contenait juste le mot « gmod »). Le corps d'un heredoc n'est plus lu comme des commandes, la coupure sur `;` et `|` ignore les guillemets, et derrière un lanceur (`&`, `start`, `cmd`, `powershell`...) seul `gmod.exe` / `hl2.exe` nommé ou `gmod` juste après le lanceur bloque. Les lancements directs restent refusés. Test `test_mot_gmod_seul_ne_bloque_pas` (échoue sur 0.3.16).

## [aiguilleur 0.2.0] - 2026-12-08

- Modèle et effort automatiques (08/12/2026, demande d'Adrien « le but c'est que ce soit automatique » : une session Remote Control sur SaintSeiya_GMod a tourné sur Opus au lieu de Sonnet high). Profil `gmod` : `model` sonnet en plus d'`effortLevel` high. À chaque démarrage d'un dossier profilé (plus seulement le 1er), modèle et effort sont reposés dans `.claude/settings.local.json` s'ils manquent ; un choix écrit dans le projet n'est jamais écrasé ; `restaurer.cmd` les retire.
- Bandeau de démarrage pour Adrien : modèle, effort (avec leur source : session, variable, réglage projet ou local, défaut du compte), conseiller (`advisorModel`, tout niveau), plugins actifs, dossier de config (`.claude` ou `.claude-gmod`), Remote Control. En cas d'écart avec le profil : « ÉCART », commande `/model` ou `/effort` à taper, et la ligne passe aussi au modèle pour qu'il la dise dans sa 1re réponse (aussi en Remote Control, où le message du hook n'est pas sûr d'être affiché). Sinon 0 jeton.
- Hook SessionEnd `journal.py` : une ligne par session dans `~/.aiguilleur/journal.jsonl` et `.claude/aiguilleur/sessions.jsonl` (exclu de git) : jetons (entrée, cache écrit, lu, sortie), modèles, durée, contexte final, passation faite ou non, raison de fin, config, Remote Control. Skill `journal` (tableau, `--projet`, `--json` pour la page de suivi).
- Profil `gmod` : `RTK_DISABLED=1` dans `env` (econome et RTK réécrivent tous deux les commandes Bash), effet sur le hook RTK à vérifier sur le PC.
- Skill `concevoir` (`model: opus`, `effort: high`) : un tour sur Opus pour concevoir ou critiquer, lancé par Adrien en `/aiguilleur:concevoir`.
- Vérifié avec Claude Code 2.1.339 (plugin installé depuis le dépôt) : 1re session Opus et écart affiché, 2e session sur `claude-sonnet-5-5` ; SessionEnd reçoit `transcript_path` et `reason`. Constaté : dans un dossier non approuvé (« trust »), Claude Code ignore `model` du projet. Tests : `test_modele_et_effort_imposes`, `test_choix_du_projet_respecte_mais_ecart_affiche`, `test_effort_variable_et_reglage_utilisateur`, `test_remote_control_ligne_dans_le_contexte`, `test_reglage_retire_repose_puis_restaure`, `test_journal_de_session`.

## [econome 0.2.0] - 2026-12-08

- Skill `regles` (08/12/2026, demande d'Adrien « il faut corriger ») : dans un fil de projet cloud, les skills des plugins se chargent mais leurs hooks ne s'exécutent pas (vérifié : lecture de 58 Ko et sortie de 3 000 lignes passées avec econome activé). Le skill applique les 5 gardes en consignes (sortie résumée par `resume_sortie.py`, lecture par plage, modèle, contexte 180k/250k, sous-agents), avec un test de 30 s en début de fil pour savoir si les hooks tournent. README : section « Fils cloud ».

## [aiguilleur 0.1.0] - 2026-12-06

- Nouveau plugin (demande d'Adrien du 06/12/2026 : tout désactiver par défaut, activer au bon moment, automatiquement). Hook SessionStart : à la 1re ouverture d'un dossier, pose son profil (`profils.json` : dossiers connus, sinon détection Lua, C++, web) dans `.claude/settings.local.json` : plugins, `effortLevel` high, `env` ; un réglage déjà présent n'est jamais écrasé ; serveurs MCP seulement proposés (la session qui démarre écrit aussi `~/.claude.json`). Message pour Adrien seulement, zéro jeton. Rappel au démarrage quand `/advisor` reste actif.
- Skill `outils` (`outils.py liste | activer | couper | profil`) : plugin au niveau local du projet, serveur MCP au niveau local par `claude mcp add` ; tout ajout noté dans `~/.aiguilleur/etat.json` pour être retiré.
- Skill `fort` (frontmatter `effort: xhigh`, un tour) et agent `relecteur` (Sonnet, effort xhigh, ne modifie rien).
- `outils/config/alleger.cmd` : tests, simulation puis allègement du Claude par défaut (photo de la config ; socle : security-guidance, code-review, claude-md-management, aiguilleur ; autres plugins coupés au niveau utilisateur ; serveurs MCP utilisateur passés au niveau projet ; connecteurs claude.ai coupés dans Claude Code ; econome installé et coupé ; profils des dossiers connus). `restaurer.cmd` remet tout. Tests `tests/test_aiguilleur.py` (faux claude).
- Profil `3d` (dossier avec .blend, .fbx, .glb, .gltf, .vrm : builds-evo et Blender) ; README : quel modèle pour juger une image.
- Base mesurée (banc du 06/12/2026, 97 essais) : contexte de départ 47k avec la config complète contre 24k sans ; Sonnet high 1x, xhigh 1,65x, conseiller Opus 3,6x, Fable environ 5x, tous à 100 % des tests cachés.

## [builds-evo 0.3.16] - 2026-12-07

- Modèle 3D et vidéo (demande d'Adrien du 07/12/2026 : beaucoup de modélisation, contrôle par photo et vidéo). `outils/planche.py` : plusieurs images ou une vidéo (ffmpeg, images horodatées) sur UNE planche, réf en 1re case, côté long ≤ 1 568 px (~2 à 3k jetons au lieu de ~1 500 par image). `outils/modele3d/vues_modele.py` : vues imposées d'un modèle (face, profil, dessus, dos en orthographique, 3/4 en perspective, gros plans par objet) rendues sans interface (Workbench, 3 s) sur `planche-modele.png`. Agent `critique-modele` (Sonnet) : critique indépendante par partie contre la cible, à la place de l'autocritique du skill `modele-3d` ; `critique-finale` couvre aussi les modèles. Tests `tests/test_planche.py` (bpy et ffmpeg facultatifs).
- Proportions vérifiées par script (07/12/2026, avant le loup d'essai) : `controle_modele.py` lit `proportions` dans `cible.json` (rapports entre repères `R_...`, os, boîtes ; écart relatif toléré) et `--mesures` liste les repères d'une réf ; `charger3d.py` commun lit aussi les `.smd` de référence GMod (os en repères, orientation Source +X) ; `vues_modele.py` : `--texture`, `--avant`, gros plan sur un repère (`os:tete:34`). Tests sans bpy (SMD, expressions, verdict) et avec bpy.
- `index-lecture` : étape 1 par sections nommées (`composition-scene` : 5 pratiques et règles EVO ; `02` et `10` : « Application GMod / EVO ») ; fiches 01 à 21 par défaut réduites à cette section. Essai ICM du 06/12/2026 (12 essais Opus) : environ 20 % de conso en moins à qualité égale.

## [econome 0.1.1] - 2026-12-06

- Activé par profil de projet (aiguilleur : GMod avec `AGENTS_MAX=3`, OPTIMUS) au lieu d'un environnement à part.
- `banc/diff_econome.py` : banc différentiel de 35 commandes lancées comme Claude Code, à passer avant toute PR sur le coupe-sorties.
- Coupe-sorties, dossier courant : Claude Code lance `eval <commande> && pwd -P` pour retenir le dossier ; le `exit` final de l'emballage sautait ce `pwd`, donc avec econome actif un `cd` n'était jamais retenu (toutes les commandes). Fin par `( exit $__rc )` : même code de retour, dossier retenu.
- Coupe-sorties, sortie perdue : le résumé s'affiche aussi quand la commande sort par `exit` ou `set -e` (avant : sortie vide, seul le code de retour). Un trap EXIT posé par la commande est gardé.
- Résumé : début et fin bornés aussi en caractères, lignes coupées à 400 caractères (avant : un fichier de 80 lignes longues ou un JSON minifié passait en entier) ; fins de ligne CRLF gardées telles quelles.
- Vérifié par un banc différentiel (35 commandes, lancées comme Claude Code : sortie, code de retour, dossier retenu) : aucun écart avec l'exécution sans hook hors résumé. Tests `test_exit_et_set_e_gardent_le_resume`, `test_comme_claude_code_cwd_trap_crlf`, `test_lignes_longues_coupees` (échouent sur 0.1.0).

## [builds-evo 0.3.15] - 2026-12-06

- Règle « collision = visible dès la greybox, aucun écart » (Adrien, 05/12 puis 06/12/2026, Liberación de Lazlo après Iker) dans `build-evo` (étape 7) et `decor-solide-script.md` ; nouvel outil `outils/controle_collision.py` (deux sens : visible vers collision, collision vers visible) et ses tests `tests/test_controle_collision.py`.

## [builds-evo 0.3.14] - 2026-12-05

- Les 6 règles du loup, du domaine et des effets (nuit du 03-04/12/2026, validées par Adrien le 05/12/2026) :
  1. Nouveau skill `modele-3d` : cible validée avant la v1 (réf maîtresse, style, proportions, budget de triangles ; modèle `modeles/cible-modele.md`), silhouette entière d'abord, détail section par section, vues imposées, autocritique /10. Nouveau contrôle `outils/modele3d/controle_modele.py` (bpy) : budget, faces qui se traversent (BVH), normales incohérentes ou retournées, morceaux détachés, arêtes ouvertes ; tests `tests/test_modele3d.py` (analyse sautée sans bpy).
  2. Cahier des charges : ligne 3 bis, budget de triangles par modèle et LOD, millisecondes par effet.
  3. `effets-scene-lua` : net dès le départ ; recenser tout ce qui est dessiné (et soleil, ciel de la map) avant un effet global, effet continué au-delà de la zone ; vitesse et son jugés en mouvement, au casque par Adrien.
  4. `pieges-lua.md` : HUD et arme effacés par `RenderScene` qui renvoie true ; sens des triangles (culling) ; lointain derrière la caméra.
  5. `banc-gmod` et `performance.md` : mesure sans le plafond de 60 i/s (`fps_max 0`), Lua ms et temps GPU, après chaque ajout ; budget de ms par effet.
  6. `build-evo` et `cahier` : relire la demande mot à mot et la reformuler en une ligne avant de coder ; message répété = tout relire.

## [builds-evo 0.3.13] - 2026-12-05

- Leçons du build Iker (03/12/2026) : `effets-scene-lua/references/pieges-lua.md`, 7 lignes (limite IMesh, volumes fermés, morceaux détachés, fentes, modules traversés, arbres dans les murs, effet de bord de boîte).
- Leçons « écho de la meute » (05/12/2026) : 7 lignes dans `effets-scene-lua/references/pieges-lua.md` (loups, sol dessiné, trou au pochoir, modèles clients, DA manga).
- Regroupement des PR 43 à 46 (05/12/2026) : version montée pour que les fils rechargent les leçons.

## [builds-evo 0.3.12] - 2026-12-05

- VFX Éveil v4 (05/12/2026, Adrien : sol « affreux », « il manque ce cratère avec des pierres qui sortent ») : sol refait en volume, calé sur les captures EVO V2 : plaques de Voronoï qui basculent en bourrelet, dalles sombres facettées qui jaillissent du bord, cailloux, fond lumineux vu par les fentes, cassures noires nettes, choc bref à bord net ; pose mise en cache. Éclairs et rochers volants inchangés.
- Nouveau générateur de formes partagé `outils/vfx/lua/vfx_evo/sh_formes.lua` (roche, dalle, anneau à pics, lame, plaques Voronoï, bilan d'orientation) ; `vfx.py formes` (OBJ + bilan) ; MCP `vfx_controler`, `vfx_apercu`, `vfx_formes`. Tests ajoutés. Skill vfx-evo : règle « formes par le générateur », leçons, sources libres.

## [builds-evo 0.3.11] - 2026-12-05

- VFX Éveil v3 (05/12/2026, Adrien : éclairs v2 « pas propres », « fais avec les bibliothèques existantes ») : forme des éclairs portée de Lightning Beams (MIT, licence copiée dans `outils/vfx/sources/`), bruit de Perlin pur Lua (`N.bruit`) ; textures Kenney Particle Pack spark_07/trace_01 (CC0) embarquées en pixels (`sh_tex_eclair.lua`, généré par `sources/extraire_kenney.py`) et repeintes en cible de rendu ; éclairs verticaux calés sur les captures EVO V2. Faux GMod : `surface.DrawRect`. Leçons dans `pieges-vfx.md`.

## [builds-evo 0.3.10] - 2026-12-05

- VFX Éveil v2 (05/12/2026, retour d'Adrien : éclairs « cheap », rochers validés et inchangés) : éclairs refaits façon anime (zigzag net ramifié, cœur blanc opaque, bande couleur, liseré sombre, lueur ; coups brefs de 0,11 s et salve à l'explosion ; 2 dessins pour tous les éclairs au lieu de 2 par éclair ; masqués en 1re personne du lanceur). Aperçu : éclairs RGBA, 30 images/s, ligne « coup » sur la planche. Faux GMod : `EyePos`. Leçons dans `pieges-vfx.md`.

## [builds-evo 0.3.9] - 2026-12-05

- VFX façon anime (05/12/2026, demande d'Adrien : « construis skill, hooks, outils ») : nouveau skill `vfx-evo` ; lib Lua `outils/vfx/lua/vfx_evo` (noyau pur partagé jeu/aperçu, sort « Éveil » : pilier d'aura peint en cible de rendu, contour au pochoir, cailloux manga 3 tons à contour noir, débris, éclairs, onde et fissures ; `vfx_eveil`, `vfx_fin`, `vfx_stop`, `vfx_stop_local`, `vfx_evo_mesure`) ; `outils/vfx/vfx.py` (controler dans un faux GMod, texture, apercu three.js, planche) ; `garde_lua` post : noms de matériaux/cibles sans version, `$alphatestreference`, `halo.Add`, contrôle à blanc des fichiers `lua/vfx_evo/` ; tests `tests/test_vfx.py`. Pas encore passé au banc.

## [builds-evo 0.3.8] - 2026-12-03

- Banque d'assets (03/12/2026, demande d'Adrien) : nouveau dépôt privé `Drien95/banque-assets-evo` (un dossier par pièce, outil `banque.py`). `build-evo` étape 9 : chercher dans la banque avant de fabriquer ; clôture : déposer toute pièce finie dans la banque. `pieces-props`, `nouvelle-piece`, `retro`, `capitaliser.md` règle 5 et `bibliotheque.md` renvoient à la banque (l'ancienne table = lot 2 à importer). Texte seulement, pas de hook.

## [builds-evo 0.3.7] - 2026-12-01

- Cartes cognitives (01/12/2026, demande d'Adrien) : `composition-scene/references/level-design-lieu.md` section 5, audit « Lynch » (chemins, repères, quartiers, bords, nœuds) sur le plan de la maquette, puis en jeu, et test sans HUD ; renvoi à l'étape 7 de `build-evo`. Texte seulement, pas de hook.

## [econome 0.1.0] - 2026-12-01

- Nouveau plugin `econome` (demande d'Adrien, 01/12/2026) : gardes anti-gaspillage génériques reprises de l'outillage du projet GMod (R002) : coupe-sorties Bash, garde de lecture (> 50 Ko), garde de changement de modèle (> 30k), garde de contexte (100k / 150k, `!force`), garde d'agents (opus/fable refusés sauf `builds-evo:critique-finale`, plafond `AGENTS_MAX` à 0 par défaut). Activé par environnement, pas dans le Claude par défaut ; incompatible avec RTK.
- Corrigé par rapport à la version GMod : le coupe-sorties ne répond plus `allow` (qui sautait la demande de permission de toute commande Bash), seulement `updatedInput` ; sorties rangées dans `<config>/econome/sorties/` hors des dépôts ; commandes en arrière-plan non emballées ; images et PDF libres pour la garde de lecture ; garde de modèle lisant `context_tokens`. Tests : `tests/test_econome.py`.

## [builds-evo 0.3.6] - 2026-12-01

- Ligne d'état : fenêtre de 5 h (avec l'heure de fin), semaine et coût équivalent API, « ! » à 70 %, « !! » à 90 % (repris de la jauge du projet GMod, qu'elle remplace).

## [builds-evo 0.3.5] - 2026-12-01

- Level design et étapes de production (01/12/2026, demande d'Adrien, builds-evo 0.3.5) : `composition-scene/references/level-design-lieu.md` (lieu + expérience + but + langage, objectif d'expérience, bords d'une zone fermée, greybox), `build-evo/references/etapes-production.md` (9 étapes de Tim Cain sur nos étapes), `build-evo/modeles/plan-de-contenu.md` (modèle Ed Key), ligne 6 bis du cahier et renvois dans `build-evo`. Texte seulement : le greybox avant habillage reste verrouillé par `maquette_validee` ; pas de nouveau hook.
- Leçons de la Liberación de Varen (01/12/2026) : `effets-scene-lua/references/decor-solide-script.md` et `poses-cosmetiques.md`, `mise-en-scene/references/duel-cinematique.md`, plus des ajouts au banc (livraison testée seule, addons imités, film), à la livraison (dépôt public, push refusé, vidéo) et à l'économie (une seule session RC).
- Leçon (30/11/2026) : sol continu en plaques = une seule teinte, dessus coplanaires, chevauchement 1,5 u (`pieces-props/references/regles-dupe-evo.md`).
- Leçon `effets-scene-lua` (Varen P3, 01/12/2026) : méthode d'une arme héros dessinée par script (rapière validée par Adrien), `references/arme-heros-script.md`.

## [builds-evo 0.3.4] - 2026-11-30

### Sécurité des gardes (demande d'Adrien, avant l'essai du Code Mode)
- `hooks.json` : `"onFailure": "block"` sur les gardes `garde_banc` et `garde_lua pre` : si le script de garde plante ou ne démarre pas, l'appel est refusé au lieu de passer (en Code Mode, sans ce réglage, un hook en échec laisse passer l'appel). Le hook `budget` reste sans blocage : un plantage ne doit pas bloquer toutes les lectures.
- `plugin.json` : `engines` `claude-code >=2.1.323` (version du Code Mode ; `onFailure` demande 2.1.295) : un Claude Code trop vieux refuse le plugin au lieu de le charger sans ces réglages.
- `garde_banc` vérifié sur les commandes composées que le Code Mode envoie (`cd 'x' && ...`) : déjà découpées par segment. Tests : `GardesBloquantes`, `CommandesComposees`.

## [builds-evo 0.3.2] - 2026-11-28

### Ajouté
- Règle de conception (builds-evo 0.3.2, 28/11/2026, validée par Adrien après les 3 tests du Puits des Mues) : `economie.md` règle 14 et `build-evo/SKILL.md` : outillage et fils neufs gardés ; conception sur Opus dans un fil neuf et court dédié ; maquette en boîtes pour valider l'idée (plafond ~5,5, 3 passes DA), vraie note au banc GMod ; critique calé sur les notes d'Adrien (`da_calibrer`). Texte seulement, pas de hook.
- Maquette (builds-evo, 28/11/2026, demande d'Adrien) : lune visible et nappes de brume basse tirées de la fiche DA (« lune » dans la lumière clé, « brume basse » dans l'ambiance) ou du champ `ambiance` du scene.json ; la lumière clé vient de la lune. Effets du script : forme `sphere` et `ang` [tangage, lacet, roulis]. Tests : `AmbianceDeLaFiche`.

## [builds-evo 0.3.3] - 2026-11-28

### Alléger le coût de chaque appel (demande d'Adrien, mesure d'abord)
- Mesure : socle d'un fil neuf ≈ 95 k jetons au 1er appel (≈ 49 k déjà en cache partagé, ≈ 46 k écrits), dont le plugin pèse moins de 2 k (descriptions des skills et agents) ; l'essentiel est la base de l'outil, les schémas MCP, la mémoire et les consignes du projet. Le gros du coût reste le contexte relu à chaque appel (≈ 66 %).
- `skills/build-evo/references/index-lecture.md` : quelle fiche lire à quelle étape, par extrait au-delà de 5 Ko ; `economie.md` règles 15 à 17 (fiches à la demande, contexte stable en ajoutant à la fin, sorties courtes).
- Hook `budget` : la première passe du banc est refusée tant que le skill `banc-gmod` n'a pas été lu (session ou agent) ; jamais de refus si le transcript est illisible. Tests : `FicheBancLue`.
- Agent `lecteur` (Sonnet, lecture seule) : rend 15 lignes citées mot pour mot pour une question précise, au lieu de gonfler le fil d'une grosse fiche.
- `outils/conso_fil.py` : socle, croissance par appel, indice pondéré d'un fil (0 jeton). Tests : `test_conso_fil.py`.

## [builds-evo 0.3.1] - 2026-11-28

### Corrigé (3e test « Puits des Mues », demande d'Adrien)
- Maquette : la lumière d'accent éclairait toute la scène au sommet (portée 2 500 u, intensité 2,5 × courbe), d'où une cuvette violette, l'accent « pas rare » et la palette hors fiche quelle que soit la géométrie ; portée 520 u, intensité plafonnée. Les effets sombres du script (colonne noire) gardent une silhouette (arêtes) au lieu de disparaître dans la brume.
- `mesure_da.py` : `donnees()` s'appelait elle-même quand Pillow n'a pas `get_flattened_data` (récursion infinie, 11 tests en échec sur le PC) ; repli sur `getdata`.
- Version montée à 0.3.1 : le cache des plugins du cloud est rangé par version, il gardait le code d'avant la PR 30 sous le même 0.3.0. Les items ci-dessous, livrés depuis 0.3.0, font partie de cette version.
- Fiabilité de la maquette (28/11/2026, 2e test « Puits des Mues », demande d'Adrien) : `capturer_maquette.py` installe Playwright Python par pip s'il manque (cloud : seul le Playwright Node y est) et ne dépend plus de `os.getcwd()` (plantait sur `/mnt/project-files`, npm compris) ; `passe_maquette.py` passe tous ses chemins en absolu ; `faire_maquette.py` accepte « color » en `[r, g, b]` ou `"#rrggbb"` et refuse tout autre format (un hex donnait des couleurs NaN, vertes, sans alerte, et une critique finale gâchée) ; `color_script.py` compare aussi la teinte et la clarté relatives (les brumes de nuit passaient pour identiques) et pèse la saturation par la valeur (le bruit des presque-noirs faisait croire la vue calme plus vive que le sommet). Tests : `ColorScriptNuit`, `CouleurDesProps`, `CheminsSansCwd`.
- Verrous de coût (28/11/2026, demande d'Adrien après Sumii) : le hook `budget` refuse `banc_passe` et `banc_tester` hors Sonnet (modèle lu à la fin du transcript, agent d'abord ; `"modele_banc": "dispense"` sur sa parole) et refuse passes, banc et agents quand la scène dépasse `plafond_depense` (indice de conso, défaut 60, 0 = sans) ; le début de session affiche la dépense (alerte dès 80 %) et le modèle. `economie.md` règles 12 et 13, cahier point 19. Tests : classe `ModeleEtDepense`. Le défaut de 60 est à caler sur les vrais chiffres de Sumii.
- Moins d'appels (28/11/2026, audit du test « Puits des Mues », demande d'Adrien) : `outils/passe_maquette.py` (MCP `maquette_passe`) fait une passe de maquette en un appel et ne renvoie que les alertes ; `capturer_maquette.py` trouve seul le Chromium cloud et three.js (npm si CDN bloqué) et signale les vues bouchées ; fausses alertes retirées (accent en mode gris, vues `sans_accent`, accent hors sommet dans le résumé, courbe qui tombe pendant un `silence` voulu) ; `economie.md` règles 11 (moins d'appels) et 12 (Sonnet dès la 4e passe) ; skill `da` à jour. Tests : `test_passe_maquette.py`.
- Maquette : effets du script et brume par palier (28/11/2026, test « Puits des Mues ») : `faire_maquette.py` lit `"script"` du scene.json (volumes lumineux avec fenêtre debut/fin, forme boite|cylindre, lacet ; 0 posé, mode rendu seulement) et `"brumes"` de sequence.json (couleur de ciel, brume et teinte des props par palier) ; sans eux, l'accent d'un effet scripté était mesuré « absent » et le color script ne distinguait pas les temps forts. Test ajouté.
- DA en mode automatique (28/11/2026, demande d'Adrien) : skill `/builds-evo:da` (fiche, palette, maquette capturée, grille pré-remplie, calibration) ; le hook `budget` refuse `banc_passe` et `banc_tester` tant que `fiche_da` de `piece.json` ne pointe pas une fiche complète (`outils/controle_fiche.py`) ou vaut `dispense` ; l'état de début de session signale la fiche manquante. Tests : classe `FicheDA`. À noter : les builds en cours sans `fiche_da` seront refusés jusqu'à ce champ ou `dispense`.
- `outils/ressemblance.py` (MCP `da_ressemblance`) : compare des captures à l'image maîtresse de la fiche DA (couleurs, clair-obscur, tonalité) pour repérer une scène qui s'éloigne de l'ambiance visée. Tests ajoutés.
- Calibration (28/11/2026) : `outils/calibration.py` (MCP `da_calibrer`) enregistre les mesures de chaque planche avec la note d'Adrien et dit, après 6 planches, quelles mesures suivent ses goûts et quel seuil sépare 7,5 du reste ; les seuils de `mesure_da.py` viennent des fiches et ne sont réglés qu'à sa demande. Tests : `test_calibration.py`.
- Maquette three.js générée (28/11/2026) : `outils/faire_maquette.py` (+ `maquette/modele.html`) construit la maquette d'une pièce depuis le dupe, `outils/capturer_maquette.py` exporte des PNG par vue et par mode puis les mesure ; MCP `maquette_faire`. Testé de bout en bout en navigateur headless le 28/11 ; la capture n'est pas dans les tests de CI. Pas de bloom.
- Outils de couleur (28/11/2026) : `outils/palette_ref.py` (MCP `palette_extraire` : palette de la fiche DA depuis des références) et `outils/color_script.py` (MCP `color_script` : une capture par temps fort, alerte si deux se ressemblent). Tests : `test_couleur.py`.
- `outils/grille_auto.py` (MCP `grille_auto`) : pré-remplit la grille de contrôle avec toutes les mesures gratuites ([x], [ ] avec les vues, [?] à juger), pour que la critique ne juge que les [?] ; `mesure_da.py` sans avertissement Pillow. Test ajouté.
- Lecture complète des fiches (28/11/2026) : `mesure_da.py` mesure aussi le noir pur (fiche 10) et le gamut des teintes ; `controle_auto.py` signale les modèles refusés par Adrien ou EVO (`catalogue-evo.md`, « Refusés »). Tests ajoutés.
- Outils de DA, suite (28/11/2026) : `mesure_da.py` mesure aussi la densité de détail, le bruit, figure/fond et le chemin éclairé (`--sortie`) ; `controle_auto.py` alerte quand plus de 85 % des props sont parfaitement droits (fiche 04) ; `outils/rapport_perf.py` (MCP `perf_rapport`, sonde client à brancher) ; `outils/decor/decor.py` (décor par grappes, graine, budget dur ; fiche 20). Tests : `test_decor.py` et ajouts.
- Contrôles gratuits supplémentaires (28/11/2026) : `outils/controle_fiche.py` (fiche DA complète avant la maquette) et `outils/controle_sequence.py` (règles de rythme des fiches 06, 08 et 14 sur la timeline), exposés par le MCP en `da_fiche` et `sequence_controler`. Tests : `test_controles_da.py`.
- Mesure DA branchée sur le MCP (28/11/2026, demande d'Adrien : tout contrôler par outil, sans lire d'image) : outil `da_mesurer`, et `banc_passe` mesure ses captures contre `fiche_da` de `piece.json` (une ligne, vues avec alerte seulement) ; `mesure_da.py` ajoute le test yeux plissés (16 x 9) et le cadre sombre. Tests : 2 de plus.
- DA outillée (28/11/2026) : `outils/mesure_da.py` (mesure d'une capture contre la fiche DA, tests `test_mesure_da.py`), fiche `effets-scene-lua/references/ambiance-gmod.md` (brume, étalonnage, bloom côté client, à confirmer au banc), champs « palette en hex » et « ambiance visée » dans `fiche-da.md`.
### Audit après Sumii (28/11/2026, demande d'Adrien)
- Hook `budget` : chaque « garde-focus : GMod a pris le premier plan » de la sortie du banc est compté (`focus_vols`) ; la passe suivante est refusée jusqu'au message d'Adrien (sortie de secours `focus_ok`). Tests `Focus` (4).
- Hook `budget` au démarrage : ligne « modèle de cette session / attendu » (champ `model` de SessionStart, facultatif ; sinon rappel fixe). Tests `ModeleDeSession` (2).
- `build-evo/SKILL.md` : build accordé et cahier validé = enchaîner sans redemander ; étape 13 « mesures et test de fin » (wipe, visibilité MJ/joueur à 2 places) dès la 1re pièce jouable. `/builds-evo:relais` : la session neuve enchaîne.
- Nouveau modèle `build-evo/modeles/test-de-fin.md` ; section « Test de fin standard » dans `assemblage-livraison.md`.
- Cahier : wipe attendu (13), caché au joueur (16), format du dépôt comme le Lac noir (18), sans renumérotation.
- `assemblage-livraison.md` : un `cl_<module>.lua` par pièce au lieu d'un seul `cl_scene.lua`.
- `economie.md` : règle « lots de script, un seul banc » avec checklist écrite d'avance.
- `capitaliser.md` : renvoi corrigé (`regles-banc.md` n'existait pas).
- Reprend les PR 24, 25 et 26 (leçons de Sumii) dont les conflits de CHANGELOG et de `pieges-lua.md` sont résolus.
- Goûts d'Adrien (composition-scene) : arbres en aplat vert, lisière en sucettes, démarcation au sol refusés ; herbe et fleurs en script aimées (Sumii P1, 27/11/2026).
- Leçon (pieces-props, banc-gmod) : arbres nt absents du PC, cerisier teinté vert ; ajout de contenu au banc éclair sans relance (Sumii P1, 27/11/2026).
- Leçon (effets-scene-lua, pièges Lua) : cache du test de boîte par image ET par œil ; ciel complet dessiné dans `PreDrawSkyBox` (Sumii P1, 27/11/2026).
- builds-evo : pièges construction étalée en coroutine, allocations par image (ramasse-miettes), halo pondéré par `util.PixelVisible` (Sumii P1, 27/11/2026).

- builds-evo : pieges-lua, bandes claires sur des sphères Mesh() sans élimination des faces arrière : maillage à part en CullMode CW (Sumii P1 v28, 27/11).
- builds-evo : pieges-lua, `$color` ne recolore pas une texture verte, partir d'une texture neutre ; tige peinte dans la texture, recadrer les UV (Sumii P1 v23, 27/11).
- builds-evo : pieges-lua, 5 pièges de Sumii P1 v16 à v18 (texture absente en damier, cache de CreateMaterial, teinte des nuages qui dérivent, modèles client persistants, $color plafonné).
- builds-evo : catalogue-evo, chercher un modèle absent dans les pakfiles des maps (nt/props_nature dans rp_shinonome_evo) avant de le substituer (Sumii P1, 27/11).

### Leçons du script de Sumii et de son banc (27/11/2026, demande d'Adrien)
- `pieges-lua.md` : relais après effacement, état « déjà construit » au recollage, repère confondu avec une voisine, rechargement à chaud partiel.
- `procedure-banc.md` : GMod au premier plan pendant une série.
- `economie.md` : relire les réponses avant de questionner ; 400 posés est la seule limite.

- effets-scene-lua : profondeur du matériau couleur, `OverrideDepthEnable` répété et `cam.IgnoreZ` par caméra (banc Sumii, 27/11/2026).
- effets-scene-lua : un mur de fermeture en script cache le ciel et les halos dessinés plus loin (Sumii, 27/11/2026).
### Garde-fous après Sumii (27/11/2026, demande d'Adrien)
La maquette three.js (étape 7) a été sautée sur le monde intérieur de Sumii : une passation a envoyé la session de build directement au banc.
- Hook `budget` : `banc_passe` et `banc_tester` refusés tant que `piece.json` n'a pas `maquette_validee` (date ou `dispense` sur la parole d'Adrien) ; l'état au début de session dit si la maquette est validée. Tests : `Maquette` (4).
- `build-evo/SKILL.md` : liste des étapes 0 à 15 posée sur la checklist au début de chaque build ou reprise, cochée seulement quand son fichier existe ; étape 7 (maquette) remontée dans la partie « Écrire et maquetter avant de construire », validée par Adrien avant tout GMod (le classement dans « Construire une pièce » a permis de la passer).
- Modèle de relais et `/builds-evo:relais` : ligne obligatoire « étapes faites et restantes ».
- `journal/mesures.md` : ligne ouverte pour Sumii, P1 (sol, fermeture, ciel couchant).
- `/builds-evo:nouvelle-piece` (champ `maquette_validee` dans `piece.json`) et `economie.md` (règle 1, sorties de secours) alignés.

### Rétro de conception de l'A2 (27/11/2026)
- `composition-scene/references/conception-scene.md` : ce qui a marché dans la conception de l'A2 (contrainte du moteur retournée en mécanique RP, accent rare, formes porteuses de sens, tout tracé depuis la pièce de tête, décor à 3 niveaux, son et silence dans la fiche), pourquoi elle a plafonné à 6 ou 6,5, et la méthode en 6 points dans la fiche DA, sans passe de banc en plus. Lien dans `composition-scene/SKILL.md` ; ligne datée dans `gouts-adrien.md`.

### Audit du 27/11/2026 (demande d'Adrien : « aucune régression »)
- Hook `budget` : « lire la planche, pas chaque capture » ne s'applique plus que pendant un build (`piece.json` présent) ; hors build (Atelier, séance MJ), lire une capture reste libre. Tests : `test_hors_build_lecture_libre`, `test_hors_arbre_du_build_lecture_libre`.
- `/builds-evo:lecon`, `/builds-evo:nouvelle-piece` et `capitaliser` : jamais de changement de branche dans `C:\Project\claude-skills` (le plugin installé en est tiré) ; le travail se fait dans un worktree à part, retiré après la PR.
- Copie versionnée du banc : `banc/banc.py` (copie du 27/11 du banc du PC, qui reste celui utilisé) et `banc/README.md` ; `banc_etat` signale en une ligne un banc du PC différent de la copie. Tests : `CopieDuBanc` (5).
- `pieces-props/references/regles-dupe-evo.md` : ligne « salle cachée dans un rocher » (Exequias, 18/11), reprise de la note OPTIMUS `gmod-dupe-regles` avant son allègement.
- Vérification GitHub : LuaJIT installé sous Linux, les 8 tests de `garde_lua` et de `banc_passe` ne sont plus sautés.

### Modifié
- `performance` : tout dessin et tout parcours d'entités côté client derrière le test de boîte ; recherche serveur = revalider d'abord ; pas d'allocation par image dans les sprites (audit de perf A2, 26/11).

### Ajouté
- Économie de jetons (demande d'Adrien, 26/11 : l'A2 a pris ~10 % de la semaine Max) : règles dans `build-evo/references/economie.md` (diagnostic de l'A2, 10 règles, ordres de grandeur, sorties de secours), section « Économie » de `build-evo/SKILL.md`.
- Hook `budget` (`hooks/budget.py`, 0 token) : passe du banc refusée sans cahier des charges validé (`cahier_valide` dans `piece.json`) ; 12 vues au plus par passe (`max_vues`) ; plafond de 5 passes sans point avec Adrien (`plafond_passes`, remis à 0 par son message) ; une critique par planche et une critique finale par passe ; lecture d'une capture refusée quand la planche existe (copie dans `zoom/` pour une vue de près) ; relais de session relu au démarrage ; jetons comptés par scène, pièce et modèle à la fin de chaque tour (`conso.json`), rapport `budget.py rapport`.
- Commandes `/builds-evo:cahier` (cahier des charges complet validé en un message, modèle `modeles/cahier-des-charges.md` : scène, jeu, livraison, budget de travail), `/builds-evo:relais` (passation de 2 Ko, modèle `modeles/relais.md`), `/builds-evo:conso`.
- Agents `passe-banc` (Sonnet : une passe d'après un ordre écrit, rapport de 10 lignes) et `critique-finale` (modèle fort, une fois par pièce, contre le cahier et la fiche).
- Contrôles gratuits : `outils/controle_auto.py` (lit un dupe AdvDupe2 rév. 5 ou un `scene.json` : 400 posés ou budget, classes bloquées, playermodels, modèles hors liste, doublons au même endroit, boîte, clé Frozen, props qui flottent d'après les bornes), lancé par `banc_passe` avant le collage (passe refusée sur erreur, rien n'est collé ; `controle: false` pour s'en passer) ; `outils/controle_livraison.py` (addon : `_tout_effacer`, aucune notification à l'écran, règles de `garde_lua`, gravure, `COMMANDES.md` et README complets, diag, bind).
- Ligne d'état : passes depuis le dernier point (« ⚠ point » au plafond), indice de consommation de la scène, « → /relais » à 60 % de contexte.

### Tests
- `tests/test_budget.py` (17 tests), `tests/test_controle.py` (10 tests), refus du contrôle auto dans `tests/test_mcp_banc.py`, ligne d'état (passes, indice, relais).

### Modifié
- Agents `critique-build` et `allegement` sur Sonnet (`model` dans l'en-tête) ; la critique lit la planche et le rapport du contrôle auto, réponse en 15 lignes au plus.
- `build-evo` : étape 0 cahier des charges, passes confiées à `passe-banc`, plafond de 5 passes, critique finale, relais en fin d'étape, consommation à la rétro ; `nouvelle-piece` écrit `cahier_valide`, `plafond_passes`, `max_vues` ; `retro` relève les jetons ; `banc-gmod` (Cadence) et `capitaliser` (où ranger un gaspillage) ; colonne « Indice » dans `journal/mesures.md`.
- `assemblage-livraison` : comment faire l'effacement total d'une scène (retrait par plan du dupe, registre des hooks client, serveur en veille), d'après `a2_tout_effacer` (A2, 26/11).
- `assemblage-livraison` : les scènes n'affichent aucune notification à l'écran (chat, `notification.*`, HUD), seulement du texte en console (Adrien, 26/11).
- `assemblage-livraison` : toute scène livre la liste complète de ses commandes (README, `COMMANDES.md`, note OPTIMUS) et une commande d'effacement total à double confirmation (props, gravure, effets, sons, état, timers, hooks), testée au banc (demande d'Adrien, A2, 26/11).
- `banc-gmod` : rangement des dupes (essais du banc dans `advdupe2/banc/`, finales dans un dossier par projet, anciennes versions dans `advdupe2_corbeille/`).

## [optimus 0.3.3] - 2026-11-27

### Modifié
- `/optimus:suivi` (demande d'Adrien) : relit tout l'historique du ticket et la section « Échanges » de la note avant un brouillon ; ne répète jamais ce qu'Adler a déjà envoyé, répond seulement au dernier message du joueur et à ce qui reste ; chaque message envoyé est noté dans « Échanges » avec son heure (Paris). Test : `test_ne_repete_pas_et_note_les_echanges`.

## [optimus 0.3.2] - 2026-11-27

### Modifié
- `/optimus:suivi` : grade minimum vérifié avec la grille des grades V1 (note `grades-v1` du coffre, optimus PR 18) : grade de la fiche converti (Shinigami ou Hollow, 1 à 16), noté dans `grade` ; un grade insuffisant est signalé à Adrien sans trancher, brouillon en suspens. Test : `test_grade_minimum_par_la_grille_des_grades`.

## [optimus 0.3.1] - 2026-11-27

### Modifié (décisions d'Adrien du 27/11/2026)
- `/optimus:suivi` : 72 h sans réponse du joueur = fermeture possible ; toute relance fixe `relance` à +72 h, l'échéance passée donne un brouillon de clôture puis le statut `abandonné`.
- `/optimus:suivi` : Reiryoku, d'abord la race ; l'école de l'Abîme (prérequis de la grille V1) vaut seulement pour les Arrancar, jamais Adler comme maître d'un Shinigami.
- `/optimus:suivi` : remplit `parcours`, `action` (30 caractères) et `priorite`, affichés par la vue Bases du coffre (optimus PR 15).
- `/optimus:suivi` : paliers jugés sur la grille des normes V1 (notes `grille-maitrise-v1` et `grille-maitrise-v1-soutien` du coffre, optimus PR 15) : section du parcours seulement, grade minimum, « Apprenti depuis 1 semaine », aiguiller sans donner la réponse.
- Tests : `test_fermeture_apres_72_h`, `test_ecole_de_l_abime_arrancar_seulement`, `test_paliers_sur_la_grille_v1`, `test_proprietes_de_la_vue`.

## [optimus 0.3.0] - 2026-11-27

### Ajouté
- Commande `/optimus:suivi <suivi ou texte collé>` (demande d'Adrien, 27/11/2026) : crée ou met à jour la note du suivi dans `06-lore/suivis/` du coffre (modèle `_modeles/suivi.md`, OPTIMUS PR 12), écrit un brouillon de réponse d'Adrien **en MJ, hors personnage** (jamais comme Adler), lie un build (`build: "[[...]]"`, note de chantier `en attente` créée au besoin), change le statut, puis contrôle à 0 jeton (`journal`, `index`, `passation`, `verifier`). Ne lit que la note du suivi ; rien n'est posté sur le panel staff. Pas de nouveau hook : le rappel de passation suffit. Tests : `tests/test_suivi.py` (4).

## [optimus 0.2.0] - 2026-11-27

### Ajouté
- Hook `Stop` `rappel_passation.py` : quand un fil a fait un `git commit` ou un `gh pr create` sans passation, la fin du tour est bloquée **une seule fois** avec la consigne de lancer `/optimus:passation <note>` (Adrien ne retient pas les commandes). Rien si la passation est faite (skill ou `optimus.py passation`), si le fil n'a rien livré, ou si le rappel a déjà eu lieu. Tests : `tests/test_rappel_passation.py` (8).

## [optimus 0.1.0] - 2026-11-27

### Ajouté
- Nouveau plugin `optimus` : commande `/optimus:passation <note>` (fin de fil sur un chantier du coffre : résumé, État, Passation, statut, maj, journal, index), contrôlée à 0 jeton par `python scripts/optimus.py passation <note>` du coffre (repo Drien95/optimus). Aucun hook.

## [builds-evo 0.3.0] - 2026-11-26

### Modifié
- Brique commune « gravure d'usine » : `outils/gravure.py` (3 marques tirées de l'identifiant de la scène, JSON et table Lua), module `outils/gravure_lua/sh_gravure.lua` (lecture côté serveur et client), doc dans `outils/README.md`, tests `tests/test_gravure.py`. Première scène : A2 v15 (banc : build tourné reconnu 3/3, marque retirée 2/3).
- Rétro A2 (26/11) : critique qui plafonne (3 séries au même plafond, faire juger Adrien en jeu ou en film) ; rééclairage de nuit des props limité à la boîte ; ancre par motif de props (Lac noir muet sur EVO, 9 plaques pareilles dans l'A2) ; appel protégé après copie à chaud d'un nouveau fichier partagé ; collisions des pièces dessinées en script par blocs invisibles ; contrôle gel/collisions avant livraison ; état partagé versionné et rattrapage à l'entrée dans la boîte. Journal de mesure A2 complété.
- Pièges Lua : masquage client d'un prop réseau à vérifier par trace (`SetNoDraw` remis à zéro par le serveur) ; bords nets des décals sur le sable, remplacés par une bosse du vrai sable (A2, 26/11).
- Note d'état OPTIMUS devenue tableau de bord Obsidian natif (sans plugin) : encadré par scène (avancement x/N pièces validées, jauge des posés /400), encadré par pièce coloré par la note (vert dès 7,5, orange dès 6, rouge, gris si pas notée) avec barres de note et de posés, vignette de la dernière planche (`03-builds/vignettes/`, exclue de git en local), historique. Données dans un commentaire `%% banc %%`, taille gardée sous 4 Ko. Nouveau champ facultatif `pieces_scene` dans `piece.json`.

### Ajouté
- `pieges-lua` et `recettes-pieces` : couches superposées d'un maillage (écart ≥ 0,3 u + `$decal`), diagnostic des fragments, autorefresh muet (bascule + trace de chargement).
- `banc_passe` (serveur MCP du banc) : une passe en un appel (générer, contrôler et installer les scripts, rechargement à chaud, coller + vues, console lue, planche, ouvrir, nettoyer) ; planche refusée si erreur Lua dans la console ; temps de chaque étape.
- LuaJIT cherché hors du dossier courant (garde_lua, banc_passe).
- `garde_lua` (après écriture) : avec LuaJIT, signale une erreur de syntaxe et un nom déclaré `local` lu comme globale (fonction appelée avant sa déclaration).
- `banc-gmod` : planche invalide si erreur Lua dans la console ; critiques sur Sonnet.
- `pieges-lua` : `pcall` autour des hooks de dessin.
- `build-evo` : la fermeture de la scène (ciel, brume, lumière clé) se pose avant de juger sol, dunes et lointains.
- Outils de build `plugins/builds-evo/outils/` : `faire_bornes.py` et `bornes_modeles.json` (bornes de 1 571 modèles autorisés, PHX lus dans le VPK de GMod, autres tirés de geo_catalogue ; chemins réglables par `--autorises`, `--geo`, `--vpk`, `--sortie`, `CATALOGUE_BUILD`, `GMOD_DIR`), générateur de dunes `dunes/dunes.py` (paramètres JSON vers dupe AdvDupe2, script client de sable drapé et vues du banc ; vérification des PHX par la spawnlist ou, sans GMod, par `bornes_modeles.json`), README d'usage. Tests `tests/test_outils.py` sans GMod.
- `pieces-props` : recette du sol de sable (A2) : surface en script sur des plaques, matières de dupe à éviter pour le sable, pièges du maillage (étoile polaire, rides en cible).
- `banc-gmod` : section Cadence (un collage, vues en lot, critique unique, temps mesuré).

- `banc_planche` écrit après chaque planche la note `03-builds/etat-builds.md` du coffre Obsidian OPTIMUS (`mcp/etat_optimus.py`, 0 token) : pièce, version, note, posés sur 400, lien vers la dernière planche, heure, 10 dernières planches. Lit le même `piece.json` que la ligne d'état. Coffre réglable par `OPTIMUS_DIR`, pièce par `BUILDS_EVO_PIECE`. Index du coffre régénéré à la création de la note. Obsidian Git la pousse sur main.
- README : le serveur MCP `banc` met à jour le tableau de bord OPTIMUS après chaque planche.
- `build-evo/references/boucle-piece.md` : `piece.json` à jour AVANT la planche, pour que le tableau de bord OPTIMUS montre la bonne note.
- `journal/mesures.md` : lignes de l'A2 (heures, versions, planches, posés, note).

### Tests
- `tests/test_gravure.py` (6 tests : déterminisme, écarts et zone, lacets et couleurs improbables, refus, sortie JSON et Lua de la CLI).
- `tests/test_etat_optimus.py` : tableau de bord OPTIMUS (encadrés, couleurs par note, jauges, taille sous 4 Ko).
- `tests/test_outils.py` : bornes des modèles et générateur de dunes, sans GMod.
- `tests/test_hooks.py` : `garde_lua` avec LuaJIT (syntaxe, locale lue comme globale).
- `tests/test_mcp_banc.py` et faux banc `tests/faux/banc.py` : `banc_passe` (console lue, planche refusée sur erreur Lua, temps des étapes).

### Corrigé
- Frontmatter YAML de 6 skills (`banc-gmod`, `composition-scene`, `mise-en-scene`, `nouvelle-piece`, `pieces-props`, `retro`) : descriptions mises entre guillemets ; le « : » dans le texte cassait la lecture et les skills se chargeaient sans métadonnées.

## [builds-evo 0.2.0] - 2026-11-26

### Ajouté
- Serveur MCP `banc` (`mcp/banc_mcp.py`, déclaré dans `.mcp.json`) qui enveloppe `banc.py` sans le modifier : `banc_etat`, `banc_tester` (jamais de focus, lancement seulement avec `accord_adrien`, toujours en éclair, GMod gardé ouvert, collage à y = -8000 par défaut), `banc_nettoyer`, `banc_planche` (planche simple ou avant/après), `banc_montrer` (ouvre les planches sur l'écran d'Adrien). Chemin du banc réglable par `BANC_PY`.
- Agent `allegement` : variante allégée d'une pièce à rendu égal (invisible, fusion, matière, Gestalt, script, gros modèle EVO), sans toucher à l'original.
- Ligne d'état (`statusline/ligne_etat.py`) : scène, pièce, version, posés/400, posés de la pièce/budget, planche, note (flèche sous 7,5), modèle, contexte. 0 token. Lit `.claude/builds-evo/piece.json`.
- Commande `/builds-evo:retro` : rétro de 5 min en fin de build (journal, 3 leçons, ménage).
- Les 5 règles d'amélioration continue validées par Adrien (README, `build-evo/references/capitaliser.md`, CONTRIBUTING) : leçon immédiate, rétro, promotion (2 fois → hook, 3 fois → checklist), ménage tous les 3-4 builds, bibliothèque de pièces.
- Bibliothèque de pièces validées (`pieces-props/references/bibliotheque.md`), amorcée avec les pièces du Lac noir, Azeno et le sceau de l'Exequias.
- Tests du serveur MCP (avec un faux banc) et de la ligne d'état ; Pillow installée dans la vérification GitHub pour tester les planches.

### Modifié
- `build-evo` : étapes qui citent la bibliothèque, l'état de pièce, les outils MCP du banc, les agents `critique-build` et `allegement`, la rétro.
- `banc-gmod` : table des outils MCP, à préférer aux commandes.
- `/builds-evo:nouvelle-piece` écrit aussi l'état de la ligne d'état et regarde la bibliothèque ; `/builds-evo:lecon` compte les répétitions et propose les promotions.

## [builds-evo 0.1.0] - 2026-11-26

### Ajouté
- Catalogue de plugins `drien95` (`.claude-plugin/marketplace.json`) avec le plugin `builds-evo`.
- Skill `build-evo` : checklist d'un build en une page (écrire avant de construire, boucle d'une pièce, contrôle, arrêt à 7,5/10, règles EVO permanentes), table des 21 fiches de recherche ; références `grille-controle.md`, `boucle-piece.md`, `journal-mesure.md`, `capitaliser.md`, fiches 15 (itérations), 19 (pipeline), 21 (critique) ; modèles `fiche-da.md` et `fiche-piece.md`.
- Skill `composition-scene` : 5 pratiques prioritaires, règles EVO (gigantisme, infini, lumières) ; référence `gouts-adrien.md` ; fiches 01, 02, 03, 05, 10, 11, 12, 13, 17.
- Skill `pieces-props` : règles dures du collage EVO, méthode, checklist avant envoi ; références `regles-dupe-evo.md`, `catalogue-evo.md`, `recettes-pieces.md` ; fiches 04, 16, 20.
- Skill `effets-scene-lua` : règles dures (touches, coordonnées, musique, boîte), méthode ; références `pieges-lua.md`, `recettes-effets.md`, `assemblage-livraison.md`, `performance.md` ; fiches 06, 09.
- Skill `mise-en-scene` : courbe, révélation, séquences, son, caméra, fiche MJ ; référence `cinema-entrees.md` ; fiches 07, 08, 14, 18.
- Skill `banc-gmod` : interdits du banc, commandes usuelles ; références `procedure-banc.md`, `filmer.md`.
- Commandes `/builds-evo:nouvelle-piece` (fiche de pièce + ligne du journal) et `/builds-evo:lecon` (leçon rangée dans le bon skill, par PR).
- Agent `critique-build` : note indépendante sur la grille 7,5, sans historique.
- Hook `garde_banc` (PreToolUse Bash, PowerShell, device_bash) : bloque `--focus`, les lancements sans `--eclair` et les lancements directs de GMod ; demande l'accord avant d'ouvrir ou de fermer GMod.
- Hook `garde_lua` (PreToolUse / PostToolUse sur `.lua`) : bloque les touches en dur, les coordonnées de la zone de build et la musique ; signale les `Vector` très loin du repère.
- Tests des hooks et de la cohérence des versions (`tests/`), vérification GitHub sur chaque PR.
- Journal de mesure `journal/mesures.md`, README, CONTRIBUTING.
