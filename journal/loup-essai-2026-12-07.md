# Loup d'essai : méthode modele-3d contre le loup d'Iker (07/12/2026)

Demande d'Adrien : refaire un loup de zéro, même cible que celui d'Iker, en utilisant les plugins. Travail sur le PC d'Adrien (VM locale, bpy 5.3 sans interface), critique indépendante par l'agent `critique-modele` (Sonnet) à chaque version critiquée.
Planche finale réf contre v10 : `loup-essai-v10-couleur.png`. Sources : `plugins/builds-evo/outils/modele3d/exemples/loup/`.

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
