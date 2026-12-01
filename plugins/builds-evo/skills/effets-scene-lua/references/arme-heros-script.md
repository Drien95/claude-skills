# Arme héros dessinée par script (rapière brisée, Varen P3, 01/12/2026)

Verdict d'Adrien sur la 3e version : « La rapière est incroyable wow, je suis choqué. » Code de référence :
`sites/varen-liberacion/effets/varen_p3_forme.lua` (`tube`, `lame`, `F.rapiere`) et `varen_p3_ruines.lua` (métal).
0 prop, 0 modèle, aucune texture.

## Ce qui a raté avant
Barres à section en losange mises bout à bout : anneau de garde en segments disjoints qui « flottait », poignée en
prisme, pommeau en boîtes, lame blanche et épaisse, base enterrée dans le talus de sable et visuellement dans la pierre.

## La méthode qui a marché
1. **Repère local** : H (axe de l'arme, un peu penché), T (quillons), N = T x H. Toutes les cotes sont écrites en
   (t, h, n) dans ce repère, avec une seule échelle (ici 1,62 après des cotes proches du réel : 72 u = 1,80 m).
2. **Deux outils seulement** :
   - `lame` : section en losange aplati le long d'un chemin `{point, demi-largeur, demi-épaisseur}`, faces franches,
     une face sur deux plus claire (l'arête se lit). Lame fine : demi-largeur 1,1 à 1,4, demi-épaisseur 0,3.
   - `tube` : section ovale à 6, 8 ou 10 pans le long d'un chemin, **normales par sommet**. Il fait tout le reste.
3. **Des courbes continues, attachées aux deux bouts** : quillons en S (rayon qui s'affine) avec une boule au bout ;
   pas d'âne qui part du quillon et finit au bas du ricasso ; anneau de côté qui part et revient sur les quillons ;
   branche de garde en Bézier cubique du quillon au pommeau. Aucune pièce ne commence dans le vide.
4. **Pièces tournées** (pommeau, boules) : le même `tube` droit avec un profil de rayons (7 anneaux suffisent).
5. **Poignée au fil tressé** : 19 anneaux au rayon alterné (creux sombre, plein un peu plus clair).
6. **Métal sans texture** : `UnlitGeneric` sur `vgui/white`, couleur par sommet =
   teinte acier (150,158,178) x (0,24 + 0,46 diffuse + 0,7 x |n.H|^12 + 0,1 vers le haut). Le terme puissance 12
   donne le reflet qui court sur les tubes ; c'est lui qui fait « métal ». Jamais de blanc pur.
7. **Cassure** : la moitié à la garde est plantée, l'autre couchée à côté, avec une section oblique au bout cassé.
8. **Posée sur le sol réel** : hauteur lue dans la grille relevée au banc (`F.sol`), pour chaque point de la moitié
   couchée. Rien ne touche la pierre voisine.
9. **Reflet bref** (sprite 26 u, `sin^14`) seulement pour qui regarde du bon côté : attire l'oeil sans la trahir.
10. **Collision** : une seule coque à 8 sommets pour la moitié dressée ; rien pour la lame à plat (1 u).

## Juger
Une vue à 60 u de face, une de trois-quarts, une depuis le point de vue du jeu. Coût mesuré : quelques centaines
de quads, négligeable à côté des 31 000 quads des ruines.
