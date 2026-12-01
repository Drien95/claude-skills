# Cinématique de duel en jeu (Liberación de Varen, 01/12/2026, validée par Adrien)

Deux joueurs réels, 0 prop. Code : `sites/varen-liberacion/effets/varen_duel_cl.lua`, `varen_duel_sv.lua`,
`varen_duel_hud_cl.lua`, `varen_secours_cl.lua`, `varen_secours_sv.lua`. Poses : skill `effets-scene-lua`,
`references/poses-cosmetiques.md`.

## Structure
- Le serveur fige les deux duellistes (`Freeze` + `MOVETYPE_NONE`, ancien type noté) et envoie la **phase** ; tout le
  reste est calculé chez chaque client à partir de l'instant de départ.
- Une phase = une commande du MJ (ouverture puis combat, fin et désarmement, geste et rengaine, arrêt). Rien ne s'enchaîne
  seul après le combat.
- **Le combat est une boucle (16 s)** qui tourne tant que le MJ parle. Deux tables : la chorégraphie
  `{instant, pose A, pose B, écart, rotation, durée de transition, coup}` et le montage
  `{instant, plans possibles (un par tour, à tour de rôle), effet d'écran}` : la boucle ne se répète pas à l'identique.
- Ouverture : le trait, la lune, le face-à-face, les yeux de chacun, puis la boucle.
- **Fin d'un seul tenant et fluide** : coup final, l'arme vole, gros plan, le MJ rengaine, la nouvelle arme naît, le
  vaincu tombe, une main au sol. La découper en plusieurs commandes casse le geste.

## Montage façon vidéo de référence
Gros plans (yeux, visage, mains), lames croisées, orbite lente pendant le corps à corps (le MJ peut parler), plan large
calme après le croisement, regards en bandeau, effets « slash », flou central, assombrissement, trait qui barre l'écran,
secousse sur les coups, objets en vol, bandes de cinéma et lignes de vitesse. Coupes calées au rythme de la référence.

## Un point de vue par joueur
`CalcView` calculé selon `LocalPlayer()` : chacun voit SON champ, SON contrechamp. Les spectateurs gardent leur caméra.
Retour : `drawviewer = true`, `znear = 3`, plus `ShouldDrawLocalPlayer` et `PreDrawViewModel`. Commandes de réglage :
voir comme l'un, comme l'autre, du dehors ; sauter à un instant du combat.

## HUD et addons : masquer, puis rendre à coup sûr
- Ne retirer ni remplacer aucun hook d'addon pour le HUD : `HUDShouldDraw` renvoie false (sans état, rien à rendre) ;
  panneaux vgui visibles masqués, **notés**, et seuls ceux-là réaffichés ; revérifié toutes les 0,25 s. Le chat reste
  affiché par défaut.
- Caméra : les `CalcView` et `ShouldDrawLocalPlayer` des autres addons sont **enveloppés** (l'enveloppe rend la main à
  l'original dès que la cinématique cesse, même si la remise en place échoue) ; recontrôle toutes les 0,5 s.
- Chaque hook de dessin passe par un `pcall` ; une erreur dans le corps ou la caméra **rend tout** chez le joueur.
- Une surveillance rend tout dès que le duel cesse, quelle qu'en soit la raison (arrêt, mort, départ, effacement) ;
  duel oublié défait après 15 min.
- **Deux commandes d'urgence** : `<scene>_stop_tout` (MJ, chez tous, chaque étape isolée pour marcher même si un module
  est tombé ; libère les figés, rend caméra, HUD, os, armes, cosmétiques) et `<scene>_stop_local` (chacun chez soi).
  Chaque module s'inscrit dans un registre de restaurations. Un diag dit ce qui est encore tenu (tout à 0 après arrêt).
- Mode essai seul : un bot joue l'adversaire (partie à 2 places, pas le solo).
