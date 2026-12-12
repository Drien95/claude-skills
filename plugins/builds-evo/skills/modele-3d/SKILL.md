---
name: modele-3d
description: "Modèle 3D hors GMod pour EVO (créature, personnage, objet héros, en Blender bpy sans interface) : cible fixée et validée AVANT la v1 (réf maîtresse, style, proportions, budget de triangles), silhouette entière d'abord, contrôles automatiques à chaque version (rien ne traverse, normales, budget), vues imposées. À charger avant de modeler ou de reprendre un modèle."
argument-hint: <modèle>
---

# Modèle 3D (leçon du loup, 04/12/2026)

Modèle : $ARGUMENTS

Le loup a coûté 24 versions et 11 fils parce que la cible (style, réf maîtresse, budget) a été fixée en route et la tête finie avant le corps. Règle d'or : **cible complète validée avant la v1, silhouette entière avant le détail, contrôle par script à chaque version.**

## 0. Cible, validée en UN message avant la v1
Copier `modeles/cible-modele.md` dans le dossier du modèle et la remplir, puis la faire valider par Adrien (questions numérotées, une valeur proposée pour chaque trou) :
1. **Planche de réfs** et **UNE réf maîtresse** (celle qu'on suit quand deux réfs se contredisent).
2. **Style** : lisse ou facetté, ombrage plat ou doux, DA (manga, réaliste). Jamais choisi en route.
3. **Table de proportions mesurées** sur la réf (longueurs en têtes ou en cm, angles) et **liste anatomique** (ou des parties) validée. Réf en 3D (SMD, glb) : `controle_modele.py <réf> --mesures` donne les hauteurs et positions des os ; la table va dans `cible.json` (`proportions`), vérifiée ensuite par script, pas à l'œil.
   Réf en 2D (planche, concept) : **poser la règle avant de modeler**, pas d'estimation à l'œil. `python outils/modele3d/regle_ref.py <réf> --hauteur-m H --sortie regle.png` grade l'image en m et en têtes ; relever les points, relancer avec `--repere nom=x,y` : tableau prêt pour la cible. Dimensions seulement sur vue orthographique. Méthode : `references/regle-mesure.md`.
4. **Budget de triangles** du modèle et de chaque LOD (repères d'Adrien : PNJ Half-Life 2 ≈ 5 000, playermodel 10 000 à 25 000, loup 4 354 et meute 1 498), report dans le cahier (`/builds-evo:cahier`, partie A). Écrit aussi dans `cible.json` pour le contrôle.
5. **Vues imposées** et critères « fini quand » (3 à 5).

## 1. Silhouette entière en gris
Tout le modèle aux bonnes proportions, en gris, AVANT tout détail (comme la greybox d'un build). Une seule station de cou, d'épaule, de jointure : pas de pièce modelée seule avec un bout de la voisine (double cou du loup). Adrien valide la silhouette dans la vue three.js tournable.

## 2. Détail section par section
Une section à la fois (tête, corps, pattes, queue), raccords vérifiés à chaque fois. On ne revient plus aux proportions. Fourrure, muscles : modelés dans la peau ou cuits en normal map, pas en mèches séparées. Décimer en gardant les bords (une décimation trop forte ouvre les raccords).

## 3. Contrôle à chaque version, avant de montrer
- `python outils/modele3d/controle_modele.py <modèle> --cible cible.json` (bpy) : **proportions de la cible** mesurées sur les repères `R_...` que le script du modèle pose (garrot, poitrail, fesse, museau, coude, carpe...), budget total et par objet, **paires qui se traversent** (dents et lèvres, gueule ouverte ET fermée), normales incohérentes ou retournées, morceaux détachés, arêtes ouvertes. Code 1 = on corrige avant de montrer.
- **Recouvrement avec la réf 2D** : `python outils/modele3d/recouvrement.py <réf> <rendu de la même vue> --niveau blockout|formes` : IoU, écart de rapport largeur/hauteur, écart par bande de hauteur en mesures, `diff.png`. Code 1 = on corrige les constantes de la pièce. Ne voit pas l'intérieur : la planche reste obligatoire.
- **Vues imposées sur une planche** : `python outils/modele3d/vues_modele.py <modèle> --ref <réf maîtresse> --gros-plan Oeil_G:face` (bpy, sans interface, 3 s) rend face, profil, 3/4 bas, dessus, dos (orthographiques sauf le 3/4) et les gros plans du cahier sur `planche-modele.png`, réf en 1re case. Un œil invisible de face se voit là, pas chez Adrien. Une planche se lit ~2 à 3k jetons, 7 vues séparées ~10k.
- **Critique indépendante** : agent `critique-modele` (Sonnet) sur la planche, la cible et le rapport du contrôle, notée par partie, seuil 7,5 ; plus d'autocritique (celui qui modèle ne se note pas). La version annoncée finie : `critique-finale` (Opus), une fois.
- Vidéo (rotation, animation, capture en jeu) ou pile de photos : `python outils/planche.py video <vidéo> --n 12 --ref <réf>` ou `planche.py images <dossier>` ; Claude ne lit pas une vidéo, il lit la planche horodatée.

## Habitudes
- **Ancrage mesuré, pas jugé à l'œil** (stèles du 4ème sceau, 12/12/2026 : « portail dans le vide » dit 3 fois par Adrien). Tout objet posé (cadre, panneau, pied, montant) s'encastre de 3 u au moins dans son support, et le contrôle le MESURE avant la planche : lancers de rayons (bvhtree) pour l'encastrement du bas, l'écart au socle (0 attendu) et les points non pleins sous, derrière et sur les flancs du panneau (0 attendu). Planche : vues de profil et de dessous rapprochées du contact. Modèle : `4eme-sceau/scene1/steles/steles.py` (`mesures_ancrage`).
- **Un script par pièce, avec paramètres** (`tete.py --version 12`), jamais une copie par version (`tete2` à `tete11`).
- Commande d'installation de l'outil (`pip install bpy`, version de Python exigée) en tête du relais : le conteneur change à chaque fil.
- Un seul fil écrit une pièce à la fois. Exporteur : appliquer `matrix_world`.
- Vue three.js tournable pour Adrien plutôt qu'une pile de rendus. Relais à chaque fil (`/builds-evo:relais`).
- Animaux en jeu (squelette, IK de pattes) : note OPTIMUS du chantier et `effets-scene-lua/references/pieges-lua.md`.
