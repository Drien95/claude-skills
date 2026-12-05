# Outils VFX de Claude (0 jeton, sans GMod)

Dossier `outils/vfx/` du plugin. Python 3 + `lupa` (LuaJIT dans Python, installé par pip s'il manque) ; Pillow ; Playwright pour la planche.

| Commande | Fait |
|---|---|
| `python vfx.py controler [--lua DOSSIER] [--json]` | syntaxe LuaJIT de chaque fichier ; règles (noms versionnés, `$alphatestreference`, `halo.Add`, `DrawSprite`, touches, musique, arrêt d'urgence présent, hooks retirés) ; puis **6 scénarios joués dans le faux GMod** (3e personne, 1re personne, témoin, `vfx_fin`, `vfx_stop`, `vfx_stop_local`) : serveur → réseau → client, 60 images/s. Code 1 si erreur. |
| `python vfx.py texture [--couleur rouge] [--sortie x.png]` | la texture du pilier, peinte par le noyau (la même qu'en jeu) |
| `python vfx.py apercu [--couleur] [--tenue 3] [--graine] [--sortie apercu.html]` | page three.js autonome : les images viennent du noyau Lua du jeu (20 i/s) ; curseur de temps, 3 vues (3e personne, témoin, 1re personne) ; à publier en artifact pour Adrien |
| `python vfx.py planche apercu.html [--sortie dossier]` | captures aux 4 instants clés (anticipation, explosion, tenue, fin) × 3 vues → `planche.jpg` (une seule lecture d'image, pour la critique) |

## Faux GMod (`faux_gmod.lua`)
Doublures des bibliothèques GMod qui comptent et vérifient : `mesh.Begin`/`End` équilibrés et nombre exact de sommets, couleurs entières 0-255, faisceaux complets, pochoir, cible de rendu, `cam.Start2D`, `CullMode`, `MaterialOverride`, `EnableMatrix` rendus en fin de hook, polygones horaires pour `surface.DrawPoly`, appels de dessin par image, hooks débranchés à la fin. Il ne voit pas l'image : le rendu réel se juge à l'aperçu puis au banc.

## En jeu (banc)
Copier le dossier `outils/vfx/lua/` dans le `lua/` d'un addon `vfx_evo` du GMod de test (procédure du skill `banc-gmod`). Commandes : `vfx_eveil moi rouge 5`, `vfx_fin moi`, `vfx_stop` ; client : `vfx_evo_mesure 5` (écrit `data/vfx_evo/mesure.json`), `vfx_evo_etat`, `vfx_stop_local`, `vfx_evo_actif 0`, `vfx_evo_sens 1`.

## Hook
`garde_lua.py post` signale les noms non versionnés, `$alphatestreference`, `halo.Add`, et lance `vfx.py controler` après chaque écriture dans un dossier `lua/vfx_evo/` (si lupa est installé).

## Limites connues
L'aperçu reconstruit en JS les maillages du rendu (cylindres, anneau, rubans, tons des rochers) : une modification de `cl_vfx_evo.lua` qui touche la géométrie se reporte dans `apercu_modele.html`. Le noyau, lui, n'existe qu'une fois.

## Sources libres à étudier (05/12/2026, NON vérifiées : relire la licence au dépôt avant tout usage, garder la mention)
Fichiers Roblox du commerce : non réutilisables (licence) ; on reprend les techniques, pas les fichiers.
- Lightning Beams (Roblox ; npm `@rbxts/lightning-beams` 1.1.0-ts.2, LICENSE MIT vérifiée le 05/12/2026, (c) 2020 Samy) : PORTÉ dans `sh_noyau.lua` (éclairs v3), licence dans `outils/vfx/sources/`.
- Kenney Particle Pack (License.txt CC0 1.0 vérifiée le 05/12/2026, copie GitHub subsoap/kenney_particle_pack_defold ; kenney.nl bloqué par le proxy) : spark_07 et trace_01 UTILISÉS en voie A (pixels embarqués par `sources/extraire_kenney.py`). spark_05/06 = autres éclairs.
- REEBOO Stylized VFX Free (github.com/REEBO0/reeboo-stylized-vfx-free, MIT annoncée) : textures et minutage.
- RbxCameraShaker (Sleitnick, MIT annoncée) : tremblement de caméra (attention CalcView de l'addon 3e personne d'EVO).
- vfez-godot (MIT annoncée) : formules de dissolve et de contour.
Piste suivante si les éclairs v2 ne suffisent pas : flipbook d'éclair peint par script (planche d'images en cible de rendu), cœur blanc + bords couleur.

## Générateur de formes (`lua/vfx_evo/sh_formes.lua`, 05/12/2026)
Pur Lua, partagé par le jeu, l'aperçu et la CLI. `Fo.roche` (rocher manga validé), `Fo.dalle`, `Fo.anneauPics`, `Fo.lame`, `Fo.plaques` (Voronoï par coupe de demi-plans, Sutherland-Hodgman, dans un contour convexe), `Fo.contour`, `Fo.plaque`, `Fo.prisme`, `Fo.orienter`, `Fo.bilan`. CLI : `python vfx.py formes <roche|eclat|dalle|anneau|lame|plaques> --sortie x.obj [--graine --largeur --hauteur --pointe a b --nombre --rayon --longueur --epaisseur --courbe]` : OBJ (y en haut, pour Blender ou la banque) + bilan JSON ; code 1 si `mal_orientees`. Toute nouvelle forme d'un sort passe par ce fichier.

## MCP (serveur `banc` du plugin)
`vfx_controler` (= `vfx.py controler`), `vfx_apercu` (aperçu + planche dans un dossier), `vfx_formes` (générateur ci-dessus). Aucun ne lance GMod.

## Autres pistes libres (05/12/2026, liste du fil coordinateur, licences à LIRE avant usage ; Workshop exclu : pas de licence)
- Zéro fichier client : matériaux du jeu (`sprites/light_glow02_add`, `effects/strider_bulge_dudv` pour la distorsion d'une onde de choc, `particle/*`) ; code des effets de Facepunch/garrysmod comme modèle.
- CC0 : ambientCG et Poly Haven (textures de roche et de fissures), Quaternius (rochers low-poly), OpenGameArt filtré CC0, Kenney Smoke/Splat.
- Outils : Cell Fracture et Geometry Nodes de Blender (Voronoï : même principe que `Fo.plaques`), VTFEdit, doc Valve (SpriteCard, `$frame`, Refract), EmberGen (licence à vérifier).
- Méthode : Gabriel Aguiar, GDC Guilty Gear Xrd (ombrage cel), Keijiro, Mirza Beig, godotshaders.com (licence par shader).
