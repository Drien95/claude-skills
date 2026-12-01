# Étapes de production d'un jeu et d'un build (Tim Cain, 22/11/2023)

Source : Game World Observer, « 9 stages of game production according to Tim Cain », 22/11/2023 (article lu en entier le 01/12/2026) ; Cain, un des créateurs de Fallout, parle de ce qui se fabrique avec le moteur, pas des documents de pré-production.

| Étape de Cain | Sens | Chez nous (étapes de la checklist) |
|---|---|---|
| Test rooms | pièces ou niveaux qui isolent une fonction (combat, dialogue) | essais d'un effet seul au banc (étape 10 bis) ; un effet Lua testé dans une boîte vide avant la scène |
| Prototype | tout ensemble, jouable, sans art final ; peut être un greybox | maquette three.js + greybox GMod (étape 7), validée par Adrien |
| Beautiful corner | petit coin au rendu final, rarement jouable : montre le rendu, teste la chaîne d'art | une seule pièce héros finie en style cartoon (lave, chaîne, os), avant tout le reste |
| Tranche verticale | UNE zone finie, presque toutes les fonctions et tout l'art, « voilà le jeu » | une pièce complète (forme + effets + MJ) jouée à 2 places (étape 13) |
| Tranche horizontale | toutes les zones jouables mais non finies (certaines en gris) : enchaînement, durée | les lieux du plan de contenu posés en gris et reliés, durée de parcours mesurée |
| Alpha | tout est là et jouable, déséquilibré, bugs | scène complète au banc, effets branchés |
| Bêta | plus aucun ajout : bugs, équilibrage, optimisation | contrôle auto, allègement, test de fin (étapes 12 à 14) |
| Ship, DLC | sortie, correctifs, extensions | livraison creations-evo, puis lieux ajoutés |

## Pièges relevés
- « Beautiful corner » (Cain) ≠ « tranche verticale » : le coin est minuscule et peut ne pas se jouer. Une conférence de level design solo (S12 dans OPTIMUS) l'appelle « micro tranche verticale » : on garde la définition de Cain.
- Romero : « finis ton premier niveau en dernier » (Mario 1-1 construit en dernier) : l'arrivée se fait quand le milieu est connu.
- Optimiser dans la bêta, pas avant (un peu avant est permis).
- Greybox avant habillage : déjà verrouillé par `maquette_validee` dans `piece.json` (le hook `budget` refuse le banc). Aucun nouveau hook : ce qui reste (objectif d'expérience, plan de contenu) est un jugement, à écrire dans le cahier.
