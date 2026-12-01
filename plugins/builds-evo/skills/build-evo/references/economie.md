# Économie de jetons d'un build (forfait Max, jamais d'API)

Adrien paie un forfait Max, remis à zéro le jeudi à 00 h 00. L'A2 « Le Sable du Fond » (26/11/2026) en a pris environ 10 % pour une scène. But proposé : diviser ce coût par 3 au moins, sans baisser le seuil de 7,5 (à vérifier au prochain build avec `/builds-evo:conso`).

## Ce qui a coûté sur l'A2 (diagnostic du 26/11)
| Poste | Ce qui s'est passé | Règle qui le coupe |
|---|---|---|
| Itérations | 15 versions du dupe, 8 séries, chaque passe = banc + 9 à 12 images + une critique | plafond de 5 passes sans point (hook), contrôle auto avant critique |
| Fil unique | ~3 h dans un seul fil : chaque message relit tout l'historique | une session par étape + relais de 2 Ko (hook au démarrage) |
| Exigences en route | détection, gravure, effacement total, console seulement : chacune a rouvert l'addon | cahier des charges validé avant la 1re passe (hook) |
| Critique qui plafonne | séries 5 à 8 entre 6 et 7 : la critique tournait en rond | Adrien juge en jeu ou en film après 3 séries au même plafond |
| Planches fausses | 2 planches notées avec le sable absent (erreur Lua) | console lue par `banc_passe`, planche refusée |
| Mesures à la main | bornes des modèles mesurées pièce par pièce | `bornes_modeles.json`, générateurs à paramètres |

## Les 17 règles (les hooks du plugin font respecter celles marquées ⚙)
1. ⚙ **Cahier des charges puis maquette three.js validés avant toute passe** (`/builds-evo:cahier`, étape 7) : `banc_passe` et `banc_tester` sont refusés tant que `piece.json` n'a pas `cahier_valide` et `maquette_validee`.
2. ⚙ **Une session (ou un fil) par étape** : conception, build d'une pièce, script, livraison. Fin d'étape ou ligne d'état « → /relais » (contexte ≥ 60 %) : `/builds-evo:relais`, puis session neuve. Le hook relit le relais au démarrage.
3. **Le bon modèle à chaque étape** (les agents portent leur modèle dans leur en-tête) :
   - Sessions Remote Control (Varen, 01/12/2026) : un fil NEUF par étape et **une seule session RC à la fois** (un seul jeu, un seul dossier).
   | Étape | Modèle |
   |---|---|
   | Cahier, fiche DA, fiches de pièces, choix de silhouette, séquence difficile | modèle fort (session principale) |
   | Passes du banc (agent `passe-banc`), critiques de passe (`critique-build`), allègement (`allegement`), script courant, livraison | Sonnet (`/model sonnet` pour la session de build) |
   | Note annoncée comme finale (agent `critique-finale`) | modèle fort, une fois par pièce |
4. ⚙ **Plafond de 5 passes sans point avec Adrien** (`plafond_passes` dans `piece.json`, 0 = sans plafond, sur son ordre seulement). Le message d'Adrien remet le compteur à 0.
5. **Retour groupé** : à chaque point, une planche ouverte sur son écran, la note, les défauts numérotés et 2 ou 3 options numérotées. Adrien répond une fois, par numéros (« 1 oui, 3 non, 4 : plus sombre »). Toutes les questions dans le même message, jamais une par une.
6. **Contrôles gratuits avant toute critique** : contrôle auto du dupe (`outils/controle_auto.py`, lancé par `banc_passe` : 400 posés, classes bloquées, playermodels, modèles hors liste, doublons, boîte, flottants), console Lua lue, puis `outils/controle_livraison.py` avant la critique finale. Une critique ne juge qu'une planche passée par ces contrôles.
7. ⚙ **Une critique par planche** (Sonnet), une critique finale par pièce (modèle fort). Pas de deuxième avis sur la même passe.
8. ⚙ **Images légères** : 12 vues au plus par passe ; lire la planche (une image), jamais chaque capture (une capture plein écran ≈ 1 800 jetons, la planche de 9 vues aussi). Vue de près demandée par Adrien : la copier dans `zoom/`.
9. **Briques communes d'abord** : bibliothèque de pièces (`pieces-props/references/bibliotheque.md`), générateurs à paramètres (`outils/dunes/`), `bornes_modeles.json`, gravure (`outils/gravure.py`, `gravure_lua/`), addon de l'A2 comme squelette (`creations-evo/a2-sable-du-fond` : commandes, effacement total, diag, état partagé, console). On copie et on adapte ; on ne réécrit pas.
10. ⚙ **Mesurer** : le hook `budget` compte les jetons de chaque session par scène, pièce et modèle (`conso.json`, 0 jeton) ; `/builds-evo:conso` à la rétro, colonne « Indice » du journal de mesure.

11. **Moins d'appels, pas moins de lecture** (mesuré le 28/11/2026 sur le test « Puits des Mues » : 66 % du coût = le contexte relu à chaque appel, socle ~82 k ; les images < 1 %) : regrouper les commandes (une seule pour plusieurs recherches), une passe = un appel (`maquette_passe`, `banc_passe`), lire le résumé des alertes et pas les sorties complètes.
12. ⚙ **Passes du banc sur Sonnet** (hook : `banc_passe`/`banc_tester` refusés si la session ou l'agent tourne sur un autre modèle ; `"modele_banc": "dispense"` sur la parole d'Adrien). **Sonnet dès la 4e passe** : jusqu'à 3 passes courtes (1 ou 2 appels chacune), les faire dans la session ; au-delà, ou pour un vrai travail de build, confier les passes à un agent Sonnet (`passe-banc`) avec un ordre écrit, car il recharge ~40 k de contexte à chaque lancement.

13. ⚙ **Plafond de dépense par scène** (`plafond_depense` de `piece.json`, indice de `/builds-evo:conso`, défaut 60, fixé au cahier) : passes, banc et agents refusés une fois atteint ; alerte au début de session dès 80 %. Seul Adrien le relève (Sumii, 28/11 : le plan hebdo y est passé).

14. **Règle de conception** (3 tests du Puits des Mues, 27-28/11/2026 : test 1 = 1 080 k, 6,5/10, conception Opus à la main ; test 3 = 275 k, 5,5/10, tout outillé ; ajouter de la conception Opus dans un fil long = +250 k pour 5,25/10). Les économies viennent de moins d'appels, de fils neufs et de contrôles par script, sans perte de qualité ; le point perdu vient du temps de conception d'Opus retiré de la maquette. Donc :
    1. **Garder l'outillage**, les fils neufs et la passe en un appel (règles 2, 6, 11, 12).
    2. **La conception** (pièce principale, silhouette, éléments signature) se fait sur **Opus, dans un fil NEUF, court, dédié à ça** (brief + fiche DA en entrée, fiche de pièce et `scene.json` en sortie, puis `/builds-evo:relais`). Jamais en fin d'un fil long : chaque appel y relit tout le contexte et coûte le double.
    3. **La maquette en boîtes valide l'idée, la lecture et le rythme**, pas le rendu : elle plafonne vers 5,5/10 au critique. Pas de polissage au-delà (plafond de passes DA sur maquette, 3 au plus, puis passage à Adrien) ; la vraie note (7,5) se donne au banc GMod avec les vrais modèles.
    4. **Caler le critique sur Adrien** (`da_calibrer`, ses notes sur chaque planche) plutôt que payer des critiques supplémentaires d'un juge qui ne connaît pas son goût.
15. **Fiches à la demande** : on lit la fiche de l'étape (`index-lecture.md`), par extrait si elle dépasse 5 Ko, et on ne relit pas une fiche déjà lue. ⚙ Le hook refuse la première passe du banc tant que le skill `banc-gmod` n'a pas été lu (session ou agent). Grosse lecture pour une question étroite : agent `lecteur` (Sonnet, citations exactes, 15 lignes).
16. **Contexte stable, on ajoute à la fin** (le cache lit 0,1 ce qui n'a pas bougé, écrit 1,25 ce qui change) : ne pas rééditer CLAUDE.md, la mémoire ni un skill en cours de fil, ne pas recoller ce qui est déjà dans le fil, un brief d'agent est écrit une fois, en entier.
17. **Sorties courtes** : un outil rend ses alertes, pas son rapport (`maquette_passe`, `banc_passe`) ; pas de `cat` d'un fichier, `grep -n` puis `Read` avec `offset`/`limit` ; résultat d'un grep large borné (`head`). Mesurer un fil : `python outils/conso_fil.py <journal.jsonl>` (socle, croissance par appel, indice).

## Lots de script : un seul banc (Sumii, 27-28/11/2026 : un banc par lot L0 à L8, GMod passé au premier plan)
- Coder 3 à 5 lots hors jeu (`luajit -bl`, garde_lua), écrire AVANT la **checklist de banc** (une ligne par lot : commande, ce qu'on doit voir, mesure), puis un seul passage au banc qui les teste tous ; nouveau banc seulement pour un défaut trouvé.
- Prévenir Adrien avant la série que GMod peut passer devant ; chaque « garde-focus » dans la sortie compte (le hook `budget` refuse la passe suivante, voir sorties de secours).

## Ordres de grandeur (26/11/2026)
- Une image lue : jusqu'à ~1 800 jetons (plein écran) ; une planche 3 × 3 de 640 × 360 : pareil pour 9 vues.
- Un agent : 10 000 à 30 000 jetons par passage (il relit ses fichiers) ; sur Sonnet, environ 3/5 du coût sur le modèle fort.
- Une session longue : chaque tour relit tout le contexte (en cache, moins cher, mais pas gratuit) ; à 60 % de contexte, un relais coûte moins que la suite.
- L'indice de `/builds-evo:conso` pondère les jetons par les prix API relatifs (Opus 5, Sonnet 3, Haiku 1 ; cache lu 0,1, écrit 1,25, sortie 5) : il compare deux builds, ce n'est pas un pourcentage du forfait.

## Sorties de secours (seulement sur la parole d'Adrien, dans le fil)
- `"plafond_passes": 0` (pas de plafond), `"plafond_depense": 0` (pas de plafond de dépense), `"modele_banc": "dispense"`, `"max_vues": N`, `"cahier_valide": "dispense"`, `"maquette_validee": "dispense"`, `"focus_ok": "dispense"` (passes autorisées malgré un passage de GMod au premier plan) dans `piece.json`.
- `BUILDS_EVO_HOOKS_OFF=budget` coupe le hook entier (comptage compris).
- Le compteur de passes repart à 0 à chaque message reçu dans la session : dans une session pilotée par un autre fil (Remote Control), ce fil doit relayer le point d'Adrien, pas le simuler.

## Questions à Adrien et budget (Sumii, 27/11/2026)
- Des questions reposées alors qu'Adrien avait déjà répondu (accord sur l'aperçu, forme de la boîte) : ses messages courts arrivent pendant qu'on travaille et parfois en retard. Règle : relire ses derniers messages du fil juste avant de poster une question, et retirer ce qui est déjà répondu.
- Un choix présenté comme « dépasse la limite de 110 » : 110 n'était qu'un plafond de travail du cahier. Adrien : « On a 400 props de limite ». Règle : la limite est 400 posés ; un plafond de travail se présente comme tel et ne sert jamais à écarter une option.
