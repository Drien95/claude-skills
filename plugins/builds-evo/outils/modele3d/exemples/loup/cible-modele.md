# Cible du modèle : loup d'essai (refait de zéro, test de la méthode modele-3d)

Remplie AVANT la v1, validée par Adrien en UN message. Une ligne datée en bas pour tout changement après validation.
Test : refaire un loup du niveau du loup d'Iker (24 versions, 11 fils) avec builds-evo 0.3.16. Objectif : au plus 10 versions, 1 fil, 3 planches montrées.

1. Rôle et usage en jeu : loup de la meute d'Iker (esprit bleu), vu en 3e personne de 3 à 15 m ; même modèle à l'échelle 3,1 pour Colmillo.
2. Réf maîtresse : le loup d'Iker validé (`ref/loup_ref.smd`, planches `ref/planche-loup-iker*.png`). DA : note OPTIMUS « DA manga des loups d'Iker ». On ne reprend ni son maillage ni ses scripts.
3. Style : facetté low-poly (comme la réf), ombrage plat, aplats francs, contour noir « marqueur » (coque inversée), allure manga de jeu vidéo. Gueule ouverte qui gronde, crocs visibles, yeux rouges sans pupille.
4. Proportions mesurées sur les os de la réf (unités Source, garrot H = 38,5) ; vérifiées par `controle_modele.py`, tolérance 8 % :

| Rapport | Réf | Repères du nouveau modèle |
|---|---|---|
| longueur épaule-fesse / H | 0,845 | R_epaule~R_fesse.y / R_garrot.h |
| longueur crâne-museau / H | 0,36 | R_crane~R_museau.y |
| hauteur du coude / H | 0,49 | R_coude.h |
| hauteur du carpe / H | 0,17 | R_carpe.h |
| hauteur du jarret / H | 0,31 | R_jarret.h |
| hauteur du crâne / H | 1,12 | R_crane.h |
| pointe d'oreille / H | 1,32 | R_oreille.h |
| dessous du thorax / H | 0,73 | R_ventre.h |
| longueur museau-bout de queue / H | 1,95 | boite.y |

5. Parties : tête (crâne, museau, mâchoire ouverte, crocs, yeux, 2 oreilles dressées) ; collerette de fourrure faisant le cou (UNE seule station de cou) ; thorax ; ventre rentré ; bassin ; 2 pattes avant (épaule, coude, carpe, doigts, griffes) ; 2 pattes arrière (cuisse, grasset, jarret, doigts, griffes) ; queue-flamme. Exclus : mèches séparées, langue séparée.
6. Budget : modèle au plus 5 000 triangles (réf : 4 354) ; LOD au plus 1 500 (meute de 15 à l'écran). Dans `cible.json`.
7. Matériau : UV dépliées, texture couleur 1 024 px en aplats (bleus de la DA : encre 3 6 18, nuit 10 40 122, moyen 26 112 232, vif 74 188 255, liseré 205 244 255), lignes de flamme cyan sur le dos qui se divisent en trois, queue-flamme, yeux rouges. Contour noir par coque inversée. Pas de normal map (facettes).
8. Squelette : hors de ce test. Les repères R_ sont posés aux mêmes endroits que les os du rig-v5, pour reprendre ses animations ensuite.
9. Vues imposées : face, profil, 3/4, 3/4 bas, dessus, dos ; gros plans tête de face et de 3/4. Réf en 1re case de chaque planche.
10. Fini quand : (a) les 9 rapports dans les 8 % ; (b) `controle_modele.py` sans erreur, au plus 5 000 triangles ; (c) `critique-modele` à 7,5 ou plus sur chaque partie, puis `critique-finale` ; (d) côte à côte avec la réf, Adrien ne le trouve pas moins bon ; (e) pas de double cou, yeux visibles de face, crocs hors des lèvres.
11. Contacts permis : yeux, crocs et griffes dans la peau (objets séparés), rien d'autre.

## Validation
- Validé par Adrien le : 2026-12-07 (« Ok », 01:29)
- Changements après validation (date, quoi, pourquoi) :
  - 07/12 : 12 épaisseurs mesurées sur la réf ajoutées à `cible.json` (thorax, croupe, tête, museau, pattes, cuisse, queue, oreille ; tolérance 12 %). Pourquoi : la critique de la v01 a montré que les 9 rapports ne mesuraient que des longueurs.
  - 07/12 : 3 épaisseurs de pattes ajoutées (coude et grasset), après la critique de la v04.
  - 07/12 : « oreille hauteur » retirée (la tranche mesure aussi le crâne, donc fausse dès que le crâne s'élargit) ; la pointe d'oreille reste vérifiée par R_oreille.h.

## Journal du test
| Version | Heure | Ce qui change | Contrôle | Critique | Montré à Adrien |
|---|---|---|---|---|---|
| v01 | 01:55 | silhouette grise entière (lofts réunis par voxel, facettes par décimation) | 9/9 longueurs dans les 8 % ; 4 164 tri | 4/10 : membres et corps trop fins, tête en bec lisse, yeux invisibles de face, queue mince, pas de collerette | non |
| v02 | 02:05 | volumes épaissis (thorax, cuisse, jambe arrière, queue), collerette, yeux avancés | 20/20 | non critiquée (étape interne) | non |
| v03 | 02:10 | tête refaite en blocs (sections carrées), joues de fourrure | 1 erreur (largeur tête) | non critiquée | non |
| v04 | 02:15 | tête élargie, collerette couchée vers l'arrière, queue-flamme à langues | 0 erreur | 5/10 : raccord tête-cou, corps maigre, dos qui monte, pattes en colonnes, queue. Mesuré : dos et thorax conformes à 0,5 u près (critique démentie), pattes au coude et au grasset 30 % trop fines (critique confirmée) | non |
| v05 | 02:20 | pattes épaissies au coude et au grasset (mesure), collerette plus dense | 0 erreur | non critiquée | non |
| v06 | 02:30 | museau carré, gorge seule en mèches ; 1re texture (aplats par face, traits de flamme peints au pixel, contour) | 0 erreur | 5,5/10 : yeux invisibles, raccord tête-cou, corps mince (démenti par la mesure), lignes peu lisibles | non |
| v07 | 02:35 | manchon de fourrure réuni au corps (une seule masse), thorax plus profond, yeux plus gros, lignes visibles de profil | 1 erreur (patte avant +13 %) | non critiquée | non |
| v08 | 02:38 | patte avant recalée, éclairage cuit plus doux | 0 erreur | 6/10 : cuisse, coude, queue, tête « crocodile » | non |
| v09 | 02:45 | arcade, joues, queue attachée dans le prolongement du dos ; la cuisse +20 % demandée par la critique sortait la croupe de 16 % de la réf : refusée | 0 erreur | 6/10 : yeux sur les joues, lignes en « rune » | non |
| v10 | 02:52 | yeux peints sous l'arcade (amande rouge, sourcil), échine continue qui se divise en trois sur la croupe, ligne de flanc, queue recourbée en flamme | 0 erreur ; 4 237 tri ; LOD 1 450 | 6,5/10 (tête 7,5, membres 7) : queue pas assez « flamme », dos raide, lignes de dos | oui (1re planche) |

## Bilan du test (07/12/2026, 01:29 à 02:55)
| Mesure | Loup d'Iker | Loup d'essai |
|---|---|---|
| Fils | 11 | 1 |
| Versions | 24 | 10 |
| Planches montrées à Adrien | nombreuses | 1 |
| Note de la critique indépendante | non mesurée | 4 puis 6,5 (seuil 7,5 non atteint) |
| Proportions contre la réf | à l'œil | 24 mesures, toutes dans la tolérance |
Leçons : (1) les longueurs seules ne suffisent pas, il faut mesurer les épaisseurs (tranches) ; (2) la critique à l'œil s'est trompée 4 fois contre la mesure (dos, thorax, cuisse, croupe) : la mesure tranche ; (3) le booléen exact perd des pièces, le remaillage voxel puis la décimation donnent les facettes de la réf ; (4) les traits de flamme se peignent au pixel, pas par face.
