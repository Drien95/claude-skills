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
