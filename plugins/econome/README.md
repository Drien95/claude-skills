# econome : gardes anti-gaspillage de jetons

Repris de l'outillage du projet GMod (`outils\claude\`, recherche R002, validé le 01/12/2026), rendu générique.
Activé **par profil de projet** : l'aiguilleur l'allume dans les dossiers GMod et OPTIMUS, pas ailleurs (décision d'Adrien du 01/12/2026, mise en œuvre par profils le 06/12/2026).

| Garde | Événement | Effet | Réglage (variable d'environnement) |
|---|---|---|---|
| Coupe-sorties | PreToolUse Bash | sortie > 6 000 caractères : début, erreurs, fin ; complète dans `<config>/econome/sorties/` | `RESUME_SEUIL`, `COUPE_SORTIES=0`, `#brut` en tête de commande |
| Garde de lecture | PreToolUse Read | refuse la lecture entière d'un texte > 50 Ko (images, PDF libres) | `LECTURE_MAX_KO` (0 = coupé) |
| Garde de modèle | PreModelSwitch | bloque un changement de modèle au-delà de 30k de contexte | `MODELE_SEUIL`, `MODELE_LIBRE=1` |
| Garde de contexte | UserPromptSubmit | rappel à 350k, passation demandée à 380k, alerte plus ferme à 400k ; aucun message n'est bloqué | `GARDE_ALERTE`, `GARDE_HAUT`, `PASSATION_SEUIL` (0 = coupé) |
| Jauge de contexte | PostToolUse, Stop | contexte réel lu dans le journal de la session (entrée + cache) : état dans `<config>/econome/etat/<session>.json`, message au modèle une fois par palier (350k, 380k, 400k, puis tous les 10k), une ligne de jauge à Adrien à chaque fin de tour, une ligne par tour dans `<config>/econome/tours.tsv` (durée, réponses, appels, jetons de début, de fin, ajoutés, lus) ; `python hooks/jauge.py --etat` affiche le dernier état | mêmes `GARDE_*` et `PASSATION_SEUIL`, `JAUGE_VISIBLE=0` |
| Garde d'agents | PreToolUse Agent/Task | refuse model opus/fable demandé dans l'appel (sauf `builds-evo:critique-finale`) ; plafond par session | `AGENTS_MAX` (défaut 0 = sans plafond), `AGENTS_CHERS_OK=1` |
| Savoir | SessionStart, UserPromptSubmit, PostToolUse(Failure), Stop | `hooks/savoir.py` appelle `castlevania-apprentissage/40_outils/savoir_hook.py` : paquet de départ du sujet, règles proposées quand un symptôme connu apparaît (mots d'Adrien, commande en échec, contrôle refusé, juge sous 7,5), journal d'usage ; rien sans règle pertinente, 300 jetons au plus | `SAVOIR_HOOK=0` (coupe), `SAVOIR_DEPOT`, `SAVOIR_SUJET` |

`<config>` = `CLAUDE_CONFIG_DIR` s'il est défini, sinon `~/.claude` : rien n'est écrit dans les dépôts.

## Jauge et banc par tour (0.10.0)
Une session Remote Control n'a pas de ligne d'état : les jetons n'y étaient lisibles ni par Adrien ni par le modèle, et la passation forcée (`passation.py`) ne tourne que pour les sessions lancées par `demarrer.py`. `jauge.py` lit le journal (`transcript_path`) après chaque outil (fin du fichier seulement, < 50 ms sur 60 Mo) et à chaque fin de tour. `tours.tsv` remplit le banc par tour sans action : colonnes `debut fin session tour duree_s reponses appels_outils jetons_debut jetons_fin jetons_ajoutes jetons_lus modele` (heures UTC, `jetons_lus` = somme du contexte relu à chaque réponse). Les appels d'un sous-agent sont ignorés.

## Savoir rappelé au bon moment (0.11.0)
Les règles de `savoir/regles.tsv` (castlevania-apprentissage) n'aident que si elles arrivent devant Claude : `savoir.py` (lanceur, un seul démarrage de Python) appelle `savoir_hook.py` du dépôt, retrouvé par `SAVOIR_DEPOT`, le dossier du projet ou `C:\Project\RECHERCHE_GMOD\depots\castlevania-apprentissage` ; introuvable = silence. SessionStart : paquet du sujet (nommé par le dossier ou `SAVOIR_SUJET`) ; `demarrer.py <sujet>` le donne aussi ; UserPromptSubmit et PostToolUse(Failure) : règles seulement si le texte partage au moins 2 idées avec elles (3 pour une sortie de commande) ; Stop : journal `savoir/usage.tsv` (règles proposées, règles réutilisées = id cité par Claude), sans rien injecter. Mesure sur le PC : `python <dépôt>/40_outils/savoir_hook.py mesurer` ; bilan : `... bilan`. Jamais de blocage : pas de `onFailure`.

## Fils cloud (projets claude.ai)
Dans un fil de projet cloud, les skills des plugins se chargent mais **les hooks ne s'exécutent pas** (constat du 08/12/2026). Le skill `econome:regles` y applique les 5 gardes en consignes (et rappelle les règles du savoir à la main : §9), et il commence par un test qui dit si les hooks tournent. Pour installer les plugins avant chaque fil : environnement cloud avec un script de setup (`claude plugin marketplace add "$(pwd)/claude-skills"` puis `claude plugin install econome@drien95`). Pour que les hooks s'appliquent vraiment : Remote Control ou `lancer.cmd` sur le PC.

## Avec builds-evo
- Le coupe-sorties ne donne **aucune décision de permission** (seulement `updatedInput`) : les demandes habituelles et `garde_banc` (refus, accord d'Adrien) restent maîtres. La version du projet GMod répondait `allow`, ce qui sautait la demande de permission de toutes les commandes Bash.
- Images libres pour la garde de lecture : les planches sont gérées par le hook `budget`.
- Pas de plafond d'agents par défaut : une session de passes lance `passe-banc` plusieurs fois.
- Aucun hook ne bloque en cas de plantage (`onFailure` non mis) : un hook cassé ne doit pas bloquer toutes les commandes.

## Mode auto
En mode auto de Claude Code, le coupe-sorties ne réécrit plus les commandes : le classifieur a contrôlé la commande de Claude, et une commande changée ensuite par un hook, sans décision de permission, est refusée (« a hook changed this call's input after auto mode reviewed it »). Les sorties longues ne sont donc pas résumées dans ce mode (`COUPE_SORTIES_AUTO=1` pour forcer, à tes risques : refus puis nouvel essai). Répondre `allow` à la place sauterait le contrôle du mode auto.

## Conflit connu
RTK (`rtk hook claude`) réécrit aussi les commandes Bash : ne pas activer econome dans un environnement qui a RTK.

## Seuils de contexte (0.13.0)
Fixes : auto-compactage à 450 000 (posé par l'aiguilleur) ; seuils : rappel 350k, passation demandée 380k, repère haut 400k, sous le compactage auto. Aucun blocage : les messages arrivent toujours à Claude (demande d'Adrien, 24/12/2026). Fenêtre de `claude-sonnet-5-6` et `claude-opus-5-6` : 1 000 000 ; ces seuils limitent le coût de relecture. Projet GMod : `AGENTS_MAX=3`. Un `GARDE_*` posé dans les réglages d'un dossier reste prioritaire ; `GARDE_BLOCAGE` n'est plus lu.

## Banc de non-régression
`python banc/diff_econome.py <hooks d'origine> <hooks modifiés> <dossier de travail>` lance 35 commandes comme Claude Code (`eval <commande> && pwd -P`) sans hook, avec l'origine et avec la version modifiée, et compare la sortie vue par Claude, le code de retour et le dossier retenu. À passer avant toute PR qui touche `coupe_sorties.py` ou `resume_sortie.py` (bash requis : Git Bash sous Windows).

## Installation
Par profil : l'aiguilleur l'installe (coupé partout) et l'allume dans les dossiers GMod et OPTIMUS (`plugins/aiguilleur/profils.json`). À la main dans un environnement à part :
```
claude plugin marketplace add <chemin ou dépôt claude-skills>
claude plugin install econome@drien95
```
Projet GMod : le faire une fois dans une fenêtre lancée par `lancer.cmd` (config `%USERPROFILE%\.claude-gmod`), puis retirer les hooks copiés du `.claude/settings.json` du projet (garder la jauge, les skills et agents).
