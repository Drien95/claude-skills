# Sort « Éveil » : cible et paramètres (v1, 05/12/2026)

Cible validée par Adrien le 05/12/2026 (« on tente », d'après ses captures EVO V2). Sert de **modèle** pour écrire la cible d'un nouveau sort : mêmes rubriques, valeurs chiffrées.

## Pièces (dessinées par `cl_vfx_evo.lua`, calculées par `sh_noyau.lua`)
| Pièce | Rendu | Dessins |
|---|---|---|
| Pilier d'aura | 3 cylindres emboîtés (16 segments, 4 anneaux de fondu), texture peinte en cible de rendu (traînées en dents de scie : bord sombre, couleur, cœur blanc), additif, défile vers le haut à 3 vitesses, évasé vers le haut | 1 |
| Couche sombre | cylindre plus large, faces arrière seules, translucide teinte 0,22 : l'aura reste lisible sur sable clair sans voiler le lanceur ; retirée vu de dedans | 1 |
| Contour du perso | pochoir de la silhouette, puis 2 coques gonflées (×1,045 et ×1,08) additives hors silhouette | 3 |
| Cailloux manga | 12 icosaèdres bousculés aplatis (20 faces), 3 tons par face selon la lumière, ombre teintée du sort, reflet couleur côté pilier, coque noire inversée (1,6 u) | 2 (avec les éclats) |
| Débris | 30 : 40 % éclats (octaèdres, dans le lot des rochers), 60 % étincelles (lueur peinte) en spirale montante | 0 (lots partagés) |
| Éclairs (v3) | forme Lightning Beams (MIT, portée en GLua : bruit de Perlin en couches, épaisseur bruitée, impulsion qui part du sol) ; 4 canaux qui frappent 0,14 s par cycle de 0,36 s + salve de 6 à l'explosion ; verticaux le long du pilier (pied 30-65 u, tête 300-460 u), 3 branches ; lueur additive (Kenney trace_01, 46 u), cœur blanc opaque 3,2 u, bande additive rosée Kenney spark_07 24 u ; textures en pixels dans `sh_tex_eclair.lua` (CC0), repeintes en cible de rendu ; masqués pour le lanceur en 1re personne | 3 pour tous |
| Sol (v4, 05/12/2026 ; v1-v3 « affreux ») | cratère calé sur les captures EVO V2 : sol découpé en plaques (Voronoï de germes en anneaux, contour convexe irrégulier 138-165 u, fente 2,4 u), plaques du bord qui basculent vers l'extérieur (10-30°, bord intérieur levé = bourrelet) avec dépassement ; 9 dalles sombres et facettées (prismes effilés `Fo.dalle`, 30-72 u) qui jaillissent du bord penchées vers l'extérieur ; 16 cailloux ; tons terre sombres, reflet du sort 0,22 seulement ; fond vu par les fentes : couleur du sort au centre → noir au bord ; 8 cassures noires nettes + branches hors du cratère ; choc bref (0,28 s) à bord intérieur blanc net. Pose mise en cache (rien recalculé une fois posé) ; tout s'enfonce à la fin | 2 opaques + 2 translucides |
| Halo | 3 grandes lueurs le long du pilier (lot des lueurs) | 1 |

## Timing
Anticipation 0,5 s (contour qui monte, débris qui convergent, petite secousse) → explosion 0,2 s (pilier qui jaillit avec dépassement, rochers éjectés avec retard 0 à 0,25 s, onde, éclairs) → tenue (pulsation, rochers qui flottent et tournent, spirale de débris) → fin 1 s (pilier qui s'érode par le haut, rochers qui retombent par gravité puis rétrécissent).

## Commandes
`vfx_eveil <joueur|moi> [couleur|r g b] [tenue s]` (admin ; tenue 0 = jusqu'à `vfx_fin`), `vfx_fin <joueur|tout>`, `vfx_stop`. Couleurs : rouge (défaut), violet, bleu, blanc, vert, dore.

## Budget mesuré à blanc (faux GMod, 05/12/2026)
21 dessins max par image (budget 40), ~1 400 triangles, 0,3 ms Lua médian dans LuaJIT hors jeu (indicatif : la vraie mesure est `vfx_evo_mesure` au banc).

## À vérifier au banc (non prouvé hors jeu)
Sens des faces des rochers (`vfx_evo_sens 1` s'ils sortent noirs), contour au pochoir sur un joueur (EnableMatrix RenderMultiply), sol non plat (cratère posé à plat sur la trace au sol : plaques et cassures flottent ou s'enfoncent sur un relief), répétition en v de la cible de rendu, `sprites/physbeam` teinté.
