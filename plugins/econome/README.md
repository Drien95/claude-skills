# econome : gardes anti-gaspillage de jetons

Repris de l'outillage du projet GMod (`outils\claude\`, recherche R002, validé le 01/12/2026), rendu générique.
Activé **par profil de projet** : l'aiguilleur l'allume dans les dossiers GMod et OPTIMUS, pas ailleurs (décision d'Adrien du 01/12/2026, mise en œuvre par profils le 06/12/2026).

| Garde | Événement | Effet | Réglage (variable d'environnement) |
|---|---|---|---|
| Coupe-sorties | PreToolUse Bash | sortie > 6 000 caractères : début, erreurs, fin ; complète dans `<config>/econome/sorties/` | `RESUME_SEUIL`, `COUPE_SORTIES=0`, `#brut` en tête de commande |
| Garde de lecture | PreToolUse Read | refuse la lecture entière d'un texte > 50 Ko (images, PDF libres) | `LECTURE_MAX_KO` (0 = coupé) |
| Garde de modèle | PreModelSwitch | bloque un changement de modèle au-delà de 30k de contexte | `MODELE_SEUIL`, `MODELE_LIBRE=1` |
| Garde de contexte | UserPromptSubmit | rappel à 100k, blocage à 150k, seuils décalés du poids de départ au-delà de `GARDE_BASE` (voir ci-dessous) ; `!force` passe | `GARDE_ALERTE`, `GARDE_BLOCAGE` (0 = coupé), `GARDE_BASE` (45000) |
| Garde d'agents | PreToolUse Agent/Task | refuse model opus/fable demandé dans l'appel (sauf `builds-evo:critique-finale`) ; plafond par session | `AGENTS_MAX` (défaut 0 = sans plafond), `AGENTS_CHERS_OK=1` |

`<config>` = `CLAUDE_CONFIG_DIR` s'il est défini, sinon `~/.claude` : rien n'est écrit dans les dépôts.

## Fils cloud (projets claude.ai)
Dans un fil de projet cloud, les skills des plugins se chargent mais **les hooks ne s'exécutent pas** (constat du 08/12/2026). Le skill `econome:regles` y applique les 5 gardes en consignes, et il commence par un test qui dit si les hooks tournent. Pour installer les plugins avant chaque fil : environnement cloud avec un script de setup (`claude plugin marketplace add "$(pwd)/claude-skills"` puis `claude plugin install econome@drien95`). Pour que les hooks s'appliquent vraiment : Remote Control ou `lancer.cmd` sur le PC.

## Avec builds-evo
- Le coupe-sorties ne donne **aucune décision de permission** (seulement `updatedInput`) : les demandes habituelles et `garde_banc` (refus, accord d'Adrien) restent maîtres. La version du projet GMod répondait `allow`, ce qui sautait la demande de permission de toutes les commandes Bash.
- Images libres pour la garde de lecture : les planches sont gérées par le hook `budget`.
- Pas de plafond d'agents par défaut : une session de passes lance `passe-banc` plusieurs fois.
- Aucun hook ne bloque en cas de plantage (`onFailure` non mis) : un hook cassé ne doit pas bloquer toutes les commandes.

## Mode auto
En mode auto de Claude Code, le coupe-sorties ne réécrit plus les commandes : le classifieur a contrôlé la commande de Claude, et une commande changée ensuite par un hook, sans décision de permission, est refusée (« a hook changed this call's input after auto mode reviewed it »). Les sorties longues ne sont donc pas résumées dans ce mode (`COUPE_SORTIES_AUTO=1` pour forcer, à tes risques : refus puis nouvel essai). Répondre `allow` à la place sauterait le contrôle du mode auto.

## Conflit connu
RTK (`rtk hook claude`) réécrit aussi les commandes Bash : ne pas activer econome dans un environnement qui a RTK.

## Seuils décalés par le contexte de départ (0.2.2)
Les seuils valent pour une session qui démarre vers `GARDE_BASE` (45 000, mesure du 08/12/2026 en terminal : 42k). Une session lancée depuis l'app de bureau démarre vers 90 000 (mesure du 08/12/2026) : ses seuils sont décalés de l'écart (45k), plafonné à 60 000. Avec 100k/150k, l'alerte tombe alors à 145k et le blocage à 195k, soit 55k puis 105k de travail. Sans ce décalage, la garde sonnait dès le premier message et bloquait après 1 ou 2 tours. Le départ est le contexte de la 1re réponse du journal.

## Seuils conseillés par environnement
- Fil cloud OPTIMUS (socle ~95-102k mesuré le 30/11/2026) : défauts depuis 0.2.2 (décalage automatique) ; avant : `GARDE_ALERTE=180000`, `GARDE_BLOCAGE=250000`.
- Session locale (socle ~42k) et projet GMod : défauts ; projet GMod `AGENTS_MAX=3`.

## Banc de non-régression
`python banc/diff_econome.py <hooks d'origine> <hooks modifiés> <dossier de travail>` lance 35 commandes comme Claude Code (`eval <commande> && pwd -P`) sans hook, avec l'origine et avec la version modifiée, et compare la sortie vue par Claude, le code de retour et le dossier retenu. À passer avant toute PR qui touche `coupe_sorties.py` ou `resume_sortie.py` (bash requis : Git Bash sous Windows).

## Installation
Par profil : l'aiguilleur l'installe (coupé partout) et l'allume dans les dossiers GMod et OPTIMUS (`plugins/aiguilleur/profils.json`). À la main dans un environnement à part :
```
claude plugin marketplace add <chemin ou dépôt claude-skills>
claude plugin install econome@drien95
```
Projet GMod : le faire une fois dans une fenêtre lancée par `lancer.cmd` (config `%USERPROFILE%\.claude-gmod`), puis retirer les hooks copiés du `.claude/settings.json` du projet (garder la jauge, les skills et agents).
