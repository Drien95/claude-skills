# Pièges VFX (vu, cause, règle)

Une ligne par erreur corrigée, datée. Ajouter tout de suite (`/builds-evo:lecon`), remplacer plutôt qu'empiler.

| Date | Vu | Cause | Règle |
|---|---|---|---|
| 05/12/2026 (recherche) | érosion par `$alphatestreference` animé sans effet | ne marche que pour les ombres (wiki Valve) | éroder par la géométrie (hauteur du pilier) ou une cible de rendu |
| 05/12/2026 (recherche) | réglage d'un matériau sans effet après rechargement | GMod garde un matériau par nom jusqu'au redémarrage | `CreateMaterial` et cibles de rendu suffixés `_vN` (hook) |
| 29/11/2026 (Sumii) | secousse invisible en 3e personne | l'addon 3e personne d'EVO prend CalcView, `util.ScreenShake` est écrasé | ne pas compter sur la secousse ; tester en 1re ET 3e personne |
| 05/12/2026 (Éveil v1, aperçu) | éclairs dès l'anticipation : l'explosion perd son effet | fenêtre des éclairs ouverte 0,15 s avant l'explosion | l'anticipation reste sobre (contour, convergence) ; tout ce qui claque part à l'explosion |
| 05/12/2026 (Éveil v1, aperçu) | en 1re personne, le lanceur est aveuglé par son propre pilier | vu de dedans, toutes les faces et la couche sombre l'entourent | `alphaInterieur` 0,15 et pas de couche sombre vu de dedans |
| 05/12/2026 (Éveil v1) | une couche sombre normale devant le perso le voile | faces avant du cylindre entre la caméra et le lanceur | couche sombre en faces arrière seules (`CullMode` inversé) |
| 05/12/2026 (outil) | sortie JSON du contrôle cassée | un `print` du Lua sortait sur la console de vfx.py | le faux GMod garde la console du jeu à part |
| 05/12/2026 (outil) | un hook serveur permanent (`PlayerDisconnected`) compté comme « pas débranché » | le contrôle comptait tous les hooks | seuls les hooks par image (dessin, Think, CalcView…) doivent se débrancher |
| 05/12/2026 (Éveil v1 → v2, Adrien : « cheap de ouf ») | éclairs fins, flous, qui grésillent sans arrêt | `sprites/physbeam` (texture floue), 2,5 u de cœur, 7 points au hasard, forme retirée toutes les 0,06 s en continu | éclair anime = zigzag net (déplacement du milieu, 17 points) + 2 branches, cœur blanc OPAQUE dominant, bande couleur fine, liseré sombre (sable clair), lueur additive douce ; coup bref (0,11 s) à forme figée puis silence ; grosse salve à l'explosion ; tout en 2 lots (`mesh`), pas de `StartBeam` par éclair ; jamais collé à l'œil en 1re personne |
| 05/12/2026 (Éveil v2, aperçu) | rubans « rayés » (bandes de même largeur) | bord, couleur et cœur trop proches en largeur | le cœur blanc domine (5 u), couleur 8 u, bord 10 u ; vérifier sur la ligne « coup » de la planche |
| 05/12/2026 (Éveil v2 → v3, Adrien : « tjr pas propre, fais avec les bibliothèques existantes ») | éclairs bricolés main jugés pas propres | forme et texture inventées au lieu de reprendre une source éprouvée ; pas comparé aux captures avant de montrer | partir d'une source libre vérifiée (licence lue dans le fichier, mention gardée) : forme Lightning Beams (MIT) portée en GLua, texture Kenney spark_07/trace_01 (CC0) embarquée en pixels ; comparer l'aperçu aux captures de référence AVANT de montrer |
| 05/12/2026 (Éveil v3, captures EVO V2) | éclairs horizontaux ou en « rubans » à liseré sombre | pas calés sur la référence | sur EVO V2 : éclairs VERTICAUX, longs, le long du pilier, cœur blanc fin, frange rosée, pas de liseré |
