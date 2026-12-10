# Outils de build GMod (plugin builds-evo)

| Fichier | Rôle |
|---|---|
| `bornes_modeles.json` | Dimensions (min / max locaux) de 1 571 modèles autorisés : PHX lus dans `garrysmod_dir.vpk`, autres tirés de `catalogue-build/geo_catalogue.json`. 210 modèles autorisés n'ont pas de dimensions (ni dans le jeu de base, ni dans geo_catalogue). |
| `faire_bornes.py` | Régénère `bornes_modeles.json` en moins d'une seconde : `python faire_bornes.py --autorises <modeles_autorises.txt> --geo <geo_catalogue.json> --vpk <garrysmod_dir.vpk>` (défauts : variables `CATALOGUE_BUILD` et `GMOD_DIR`). Sans VPK, seules les bornes de geo_catalogue sont écrites. |
| `dunes/dunes.py` | Générateur de dunes à paramètres : couche 1 en demi-tubes PHX (silhouette + collision), sable drapé et couches lointaines en script. |
| `dunes/params_finition.json` | Exemple de paramètres (version finale A2 du 26/11/2026). |
| `dunes/essai_dunes_lointaines_modele.lua` | Modèle du script client ; le générateur y met les hauteurs calculées. |
| `dunes/encode.py` | Encodeur AdvDupe2 du gabarit (avec `ModelScale` pour evo_taille). |
| `controle_auto.py` | Contrôle gratuit d'un dupe ou d'un `scene.json` avant le banc et la critique : `python controle_auto.py <dupe.txt|scene.json> [--budget N] [--boite DX DY DZ]`. Erreurs (code 1) : 400 posés ou budget, classes bloquées, playermodels, modèles hors `modeles_autorises.txt`, doublons au même endroit, hors boîte. Attentions : clé Frozen, props qui flottent (d'après `bornes_modeles.json`). `banc_passe` le lance tout seul. |
| `controle_livraison.py` | Contrôle gratuit d'un addon avant la PR : `python controle_livraison.py <dossier> [--sans-gravure]` : `<nom>_tout_effacer`, aucune notification à l'écran, touches / coordonnées / musique (règles de `garde_lua`), gravure, `COMMANDES.md` et README qui listent toutes les commandes, diag, bind. |
| `mesure_da.py` | Mesure gratuite d'une capture contre la fiche DA (aussi : yeux plissés, cadre sombre, densité et bruit, figure/fond, `--sortie x0 y0 x1 y1` pour le chemin éclairé) : `python mesure_da.py capture.jpg --fiche fiche-da.md`. Donne les couleurs dominantes, luminance, saturation, contraste du point focal, part d'accent, écart à la palette en hex, et des alertes. Avant la critique payante. Nécessite Pillow. |
| `grille_auto.py` | Pré-remplit la grille de contrôle : `python grille_auto.py <captures> --fiche fiche-da.md --dupe dupe.txt --sequence sequence.json --mesures mesures.json`. [x] respecté, [ ] à corriger (avec les vues), [?] à juger. Ne note jamais. MCP : `grille_auto`. |
| `palette_ref.py` | Palette de la fiche DA depuis des images de référence : `python palette_ref.py refs/ [--ecrire fiche-da.md]` (dominante, 1-2 neutres, accent rare d'une autre famille). Suggestion à faire valider. MCP : `palette_extraire`. |
| `color_script.py` | Color script : `python color_script.py <captures par temps fort>` ; planche en bande et alerte si deux temps forts se ressemblent ou si la couleur la plus vive n'est pas au sommet. MCP : `color_script`. |
| `faire_maquette.py` | Maquette three.js jetable (étape 7) depuis un dupe ou `scene.json` : `python faire_maquette.py scene.json --fiche fiche-da.md --vues vues.json --sequence sequence.json`. Props en boîtes d'après `bornes_modeles.json`, humain 72 u, caméras du banc, mode gris et mode rendu (brume, lumière clé, accent, courbe d'intensité). Pas de bloom. Gabarit : `maquette/modele.html` (three r128 par CDN, comme tes maquettes). MCP : `maquette_faire`. |
| `capturer_maquette.py` | Exporte des PNG de la maquette sans l'ouvrir, puis les mesure : `python capturer_maquette.py maquette.html --fiche fiche-da.md`. Playwright requis (`pip install playwright`). Trouve seul le Chromium des sessions cloud (`/opt/pw-browsers`) et installe three@0.128.0 par npm si le CDN est bloqué ; `MAQUETTE_CHROME`, `MAQUETTE_THREE` pour forcer. Signale les vues bouchées. |
| `passe_maquette.py` | **Une passe en un appel** : `python passe_maquette.py scene.json --fiche fiche-da.md --vues vues.json --sequence sequence.json [--temps 60 700 1012]` : maquette, captures gris + rendu par temps fort, vues bouchées, mesures, grille au sommet, color script ; imprime les alertes seulement. MCP : `maquette_passe`. Dans le scene.json, « color » des props en `[r, g, b]` (0 à 255) ou `"#rrggbb"`, tout autre format est refusé. Playwright Python est installé par pip s'il manque. Dans `vues.json`, `"sans_accent": true` sur une vue où l'accent est absent exprès (canyon d'arrivée). |
| `calibration.py` | Calibre la mesure DA sur les notes d'Adrien : `python calibration.py noter <captures> <note>` à chaque planche notée, puis `python calibration.py analyser` (6 planches au moins) : corrélation de chaque mesure avec ses notes et seuil séparant >= 7,5 du reste. Journal : `.claude/builds-evo/calibration.jsonl`. MCP : `da_calibrer`. |
| `ressemblance.py` | Ressemble-t-elle à l'image maîtresse ? `python ressemblance.py maitresse.jpg captures/` : couleurs, clair-obscur, tonalité, alertes. MCP : `da_ressemblance`. |
| `controle_fiche.py` | Contrôle gratuit d'une fiche DA : `python controle_fiche.py fiche-da.md`. Champs remplis, palette en hex (3 couleurs), 3 mots-images, 3 indices. Code 1 si incomplète. |
| `controle_sequence.py` | Contrôle gratuit d'une séquence (JSON de la maquette) : `python controle_sequence.py sequence.json`. Un seul effet primaire à la fois, anticipation, silence avant le sommet, une nouveauté par palier, crescendo, ponctuels de 8 à 30 s. Format dans l'en-tête du script. |
| `rapport_perf.py` | Rapport de profilage lisible : `python rapport_perf.py mesures.json` (une mesure par version : posés, ms du script, dessins, fps, lumières dynamiques, quads). Alertes avec la correction. La sonde client qui écrit ce JSON reste à brancher. |
| `modele3d/controle_modele.py` | Contrôle d'un modèle 3D à chaque version, avant de le montrer (skill `modele-3d`) : `python modele3d/controle_modele.py modele.blend|.glb|.obj|.fbx|.smd --cible cible.json [--mesures] [--json]`. Erreurs (code 1) : réf 2D (`"ref_2d"`) sans table mesurée ni `recouvrement.json` récent et valide, proportions de la cible hors tolérance (rapports mesurés sur des repères `R_...` ou les os d'un SMD : `--mesures` les liste), budget de triangles total ou par objet, objets qui se traversent (BVH, hors `contacts_permis`), normales incohérentes ou retournées, arêtes à plus de deux faces, morceaux détachés et arêtes ouvertes si la cible l'exige. Demande `bpy` (`pip install bpy`). |
| `modele3d/charger3d.py` | Chargement commun (bpy) : .blend, .glb, .gltf, .obj, .fbx et .smd de référence GMod (maillage par matériau, UV, os en repères `os:<nom>`), orientation (`--avant`, Source = +X). |
| `modele3d/vues_modele.py` | Vues imposées d'un modèle 3D sur une planche, à chaque version (skill `modele-3d`) : `python modele3d/vues_modele.py modele.blend|.glb|.obj|.fbx [--vues face,profil,34bas,dessus,dos] [--gros-plan Objet:vue] [--ref réf.png]`. Orthographique pour face, profil, dessus et dos (proportions mesurables), perspective pour les 3/4 ; Workbench sans interface (3 s), sinon Cycles CPU. Écrit `planche-modele.png` (réf en 1re case) pour `critique-modele`. Demande `bpy` et Pillow. |
| `modele3d/regle_ref.py` | Règle sur une réf 2D avant de modeler (skill `modele-3d`, étape 0) : `python modele3d/regle_ref.py réf.png --hauteur-m 1.75 [--tete-m 0.23] [--repere nom=x,y ...] [--rogner x0,y0,x1,y1] [--bandes 10] [--sortie regle.png]`. Isole le sujet (alpha ou fond uni), échelle m/px, image graduée en m et en têtes, repères convertis en hauteur et écart à l'axe, épaisseur par bande ; tableau Markdown pour `cible-modele.md`. Pillow seulement. |
| `modele3d/recouvrement.py` | Recouvrement de silhouette réf / rendu de la même vue : `python modele3d/recouvrement.py réf.png rendu.png [--niveau blockout\|formes] [--bandes 20] [--sortie diff.png]`. IoU, écart de rapport largeur/hauteur, écart par bande en mesures, `diff.png` (rouge = réf seule, bleu = rendu seul). Écrit `recouvrement.json`, exigé par `controle_modele.py` quand la cible a `"ref_2d"`. Code 1 hors tolérance. Ne voit pas l'intérieur du modèle. Pillow seulement. |
| `planche.py` | Plusieurs images ou une vidéo sur UNE image pour une seule lecture (~1 500 à 3 000 jetons au lieu de ~1 500 par image) : `python planche.py images <dossier|images> [--ref réf.png]` ou `python planche.py video <vidéo> [--n 12] [--debut s] [--fin s]`. Cases étiquetées (nom ou mm:ss), réf marquée RÉF, côté long ≤ 1 568 px, nom en `planche-*` (lu par le hook budget). Pillow ; ffmpeg et ffprobe pour la vidéo. |
| `controle_collision.py` | Collision = visible, aucun écart (règle du 05-06/12/2026) : `python controle_collision.py visible.obj collision.obj [--pas 16] [--tolerance 0.5] [--json r.json]`. Échantillonne les dessus dans les deux sens (on flotte, on s'enfonce, sol ou marche invisibles), écart max, 10 pires points ; code 1 au moindre écart. Tests `tests/test_controle_collision.py`. |
| `decor/decor.py` | Générateur de décor par grappes de 3 : `python decor/decor.py params.json`. Graine, couloir du chemin libre, inclinaison 2 à 8°, budget de posés en limite dure, 6 variantes et une planche vue de dessus ; écrit des `scene.json` pour `dunes/encode.py` et `controle_auto.py`. |

## Variables d'environnement
| Variable | Défaut | Sert à |
|---|---|---|
| `GMOD_DIR` | `C:/SteamLibrary/steamapps/common/GarrysMod/garrysmod` | spawnlist (modèles PHX qui existent) et VPK |
| `CATALOGUE_BUILD` | `../catalogue-build` à côté du dossier outils | `modeles_autorises.txt`, `geo_catalogue.json` |
| `BORNES_JSON` | `outils/bornes_modeles.json` | repli de `dunes.py` quand la spawnlist est absente |

## Lire une borne
```python
import json
B = json.load(open('bornes_modeles.json'))
B['models/hunter/tubes/tube4x4x8c.mdl']   # {'min': [...], 'max': [...], 'src': 'vpk'}
```

## Une passe de dunes (environ 2 min jusqu'à la planche)
1. Dans le dossier de la pièce, écrire un fichier de paramètres (exemple : `dunes/params_finition.json`).
2. `python <plugin>/outils/dunes/dunes.py params.json` (sorties dans le dossier courant) : écrit `<nom>.txt` (dupe), `essai_dunes_lointaines.lua` et `vues_<nom>.json`. Les contrôles bloquent : origine sous la tête ou sous le sol de la map, un prop dans le cercle r < 700, un modèle PHX inexistant, plus de 400 entités.
3. Copier le script dans `addons/banc_essai/lua/autorun/client/zz_essai_dunes_lointaines.lua` (rechargé tout seul en ~20 s).
4. `banc_tester` avec le dupe et les vues (x 0, y -10000), en un seul collage pour toutes les variantes.

## Paramètres principaux
| Clé | Sens |
|---|---|
| `variantes[]` | `nom`, `type` (`chaine` : tubes qui se chevauchent ; `separe`), `modele` (`tube4x4x16c`…), `n`, `r`, `h`, `var` (±), `onde_h` / `onde_r` (sinus lents), `tangage`, `roulis`, `echelle` ([1, 1] = collision exacte, sans evo_taille), `graine` |
| `drape` | enveloppe de sable au-dessus de la couche 1 : `w_in`, `w_out` (largeurs), `sur` (marge), `lissage` (segments), `raccord` |
| `lointaines[]` | couches 2 et 3 : `r`, `h`, `var_r`, `var_h`, `w_in`, `w_out`, `phase`, `selles` ([angle, profondeur, largeur]) |
| `fondu` | [début, fin] du fondu au noir (rayon) |
| `ecart` | distance entre deux variantes collées ensemble |

Règles : la commande console `a2_dunes 0|1` allume ou éteint le script. Aucune touche en dur. Tout est placé relativement au prop de tête. Tout ce qui n'est pas solide (brume, poussière, lumière) va en script, jamais en props.

## Gravure d'usine (`gravure.py`, `gravure_lua/sh_gravure.lua`)
Pour qu'un script de scène retrouve SON build parmi des milliers de props (Hueco, PermaProps), sans coordonnée de map.

1. `python gravure.py "A2 v15" --json gravure.json --lua gravure.lua` : 3 marques (plate025x025, liste blanche) relatives au prop repère, tirées de l'identifiant (sha256, déterministe) : écarts de 30 u au moins dans ±90 u, lacet jamais multiple de 5°, couleur aux composantes jamais rondes. `--z` règle la hauteur (défaut 3,5 : posées sur une plaque PHX).
2. Le générateur du build ajoute les marques à la position du repère : alpha 0, groupe de collision « debris » (traversables), figées, sous le sable.
3. Le script copie `sh_gravure.lua` (module sans état : `local G = include(".../sh_gravure.lua")`, `AddCSLuaFile` des deux côtés) et colle la table Lua dans sa config. `G.chercher(modeleRepere, marques, 2)` donne les repères qui portent au moins 2 marques, du plus complet au moins complet ; `G.lire(repere, marques)` donne le nombre trouvé et le détail (lacet, couleur).
4. Garder un motif de props en secours (ancien dupe), et annoncer « gravure incomplète (n/3) » quand une marque manque.

Seule la position compte (tolérance 2 u) ; lacet et couleur sont rapportés à part, car un collage ou PermaProps peut les arrondir. Tests : `tests/test_gravure.py`.
