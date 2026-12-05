---
name: vfx-evo
description: Sorts et effets façon anime dans GMod pour EVO (aura en pilier, contour du perso, cailloux manga, débris, éclairs, onde au sol) avec la lib Lua vfx_evo et ses outils sans GMod (contrôle à blanc, textures peintes, aperçu three.js, planche). À utiliser pour créer, régler ou corriger un sort ou un effet visuel stylisé, avant tout passage au banc.
argument-hint: <sort ou effet>
---

# VFX façon anime (lib vfx_evo)

Recette qui marche dans GMod sans fichier pour les joueurs (voie A) : **formes 3D simples + texture peinte par script** (dents de scie, blanc → couleur) en additif, **couche sombre** derrière (lisible sur sable clair), cœur blanc, halo flou, particules en lot, décalque au sol, défilement et ease-out. Recherche : https://claude.ai/artifact/TNy5XLRiqBZm9G5xaXi1C9.

## Règles dures
1. **Cible écrite et validée en un message avant le code** (forme, couleurs, timing, budget) ; on ne la change pas en route (leçon du loup, 24 versions).
2. **Le noyau est pur** (`outils/vfx/lua/vfx_evo/sh_noyau.lua`, math et tables seulement, tout fonction du temps t) : le jeu et l'aperçu le font tourner tous les deux. Un réglage = la recette (`sh_recette_*.lua`), pas le rendu.
3. **Contrôle à blanc avant de montrer** : `python outils/vfx/vfx.py controler` doit dire 0 erreur (le hook `garde_lua` le lance seul après chaque écriture dans `lua/vfx_evo/`).
4. **Budget** : < 1 ms Lua client, ≤ 40 appels de dessin par image, rien au-delà de la distance de la recette, hooks débranchés quand aucun sort n'est actif.
5. **Un lot = un dessin** : sommets regroupés dans un seul `mesh.Begin` par matériau (jamais un `render.DrawSprite` par particule, jamais `halo.Add`).
6. **Noms versionnés** : `CreateMaterial` et cibles de rendu en `_v1`, `_v2`… (GMod garde l'ancien sous le même nom).
7. **Arrêt d'urgence** : `vfx_stop` (serveur, tous) et `vfx_stop_local` (client) ; ConVar `vfx_evo_actif 0`.
8. Au banc : **1re ET 3e personne** (une caméra 3e personne écrase `util.ScreenShake`), fond sombre + sable clair, mesure `vfx_evo_mesure 5`. Pas de GMod sans le feu vert d'Adrien (skill `banc-gmod`).
9. Juge final : la note d'Adrien, pas un critique automatique. Aperçu et planche servent à éliminer les défauts avant.

## Méthode (un sort)
1. Cible : écrire la fiche du sort sur le modèle de `references/recette-eveil.md` ; validation d'Adrien en un message.
2. Recette `sh_recette_<sort>.lua` + fonction d'état dans le noyau (anticipation → explosion → tenue → fin).
3. `vfx.py controler` → `vfx.py apercu` → `vfx.py planche` : **une** critique de la planche, corrections groupées, une seule reprise.
4. Aperçu publié en artifact pour Adrien (il lit sur téléphone) ; sa note décide.
5. Banc (RC Sonnet, chien de garde, 2 POV, mesure) ; puis livraison avec le build (copie de `lua/` dans l'addon).
6. Chaque erreur corrigée : une ligne dans `references/pieges-vfx.md` tout de suite (`/builds-evo:lecon`).

## Fiches
| Besoin | Fiche |
|---|---|
| La cible du sort Éveil (modèle pour les suivants), phases, paramètres | `references/recette-eveil.md` |
| Commandes de vfx.py, faux GMod, aperçu, planche, commandes en jeu | `references/outils.md` |
| Pièges déjà rencontrés (vu, cause, règle) | `references/pieges-vfx.md` |
| Lua de scène en général, boîte relative, livraison | skill `effets-scene-lua` |
