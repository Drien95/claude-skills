# Poses de joueurs, objet tenu en main, cosmétiques (duel de Varen, 01/12/2026)

Code de référence : `sites/varen-liberacion/effets/varen_duel_os_cl.lua`, `varen_duel_cl.lua`,
`varen_cosmetiques_cl.lua`. Deux versions refusées avant cette méthode (membres élastiques, arme qui flotte, main
d'appui dans le vide).

## Poses
- Une pose = **une animation du jeu**, arrêtée ou parcourue (`CalcMainActivity` + `UpdateAnimation` : `SetPlaybackRate(0)`,
  `SetCycle`). Le modèle ne peut pas se déformer.
- Par-dessus, seulement des **rotations** `ManipulateBoneAngles`, à des angles qu'un corps peut prendre (plafond 80
  degrés par axe, bornes par articulation : le coude ne plie que dans un sens).
- **Jamais** d'os déplacé ou étiré pour atteindre une cible : ni positions d'os recalculées depuis `GetBonePosition`, ni
  `SetBoneMatrix` tourné (membres élastiques). Seul le **bassin** est translaté (`ManipulateBonePosition`) pour déplacer
  le joueur : `SetRenderOrigin` ne déplace pas ses os. Élargir alors `SetRenderBounds`.
- Pas d'IK dans le jeu. Pour caler une main ou un talon : recherche d'angles **au banc seulement** (un angle essayé par
  image, gardé si le bout se rapproche, mesuré sur les os), puis **recopier les angles trouvés dans la table des poses**.
  La recherche ne tourne pas en jeu (drapeau `calibrer`).
- La mesure de la recherche inclut une pénalité si le coude ou l'avant-bras entre dans le torse.
- Main d'appui au sol (personnage à terre) : cible sous l'épaule, un peu en arrière et sur le côté, la hauteur pèse le
  plus, doigts à plat.
- Doigts fermés sur le manche : « y » négatif ferme les quatre doigts (base -46, milieu -56, bout -40) ; le pouce garde
  sa pose. Remettre les 15 phalanges à zéro en lâchant.
- Transitions entre deux poses par une part adoucie (smoothstep). `InvalidateBoneCache` après chaque réglage.
- Tout rendre : rotations à zéro, bassin à zéro, bornes de rendu d'origine, rappel `BuildBonePositions` retiré.

## Objet dans la main (sans tremblement)
- Lire les os **après leur mise à jour** : rappel `AddCallback("BuildBonePositions", ...)`, en **lecture seule**, puis
  `GetBoneMatrix` sur `ValveBiped.Bip01_R_Hand` et les phalanges. Le point d'accroche est le centre de la boucle des
  doigts repliés, la direction est la ligne des phalanges (petit doigt vers index). Ailleurs, les os des doigts sont faux
  et l'objet tremble.
- La lame suit surtout les phalanges (le manche reste dans le poing) ; le poignet se tourne vers la direction voulue.
- Au banc, le tremblement se **mesure** : écart de la main à une trajectoire lisse, image par image.
- Rengainage : fourreau dessiné à la hanche, deux poses fixes (lame présentée à l'ouverture, garde contre la chape), main
  gauche sur le fourreau ; tout ce qui a passé l'entrée n'est plus dessiné.

## Épée cosmétique en bonemerge, d'angle inconnu
Ne rien supposer de son orientation : **animer le bras**, et lire l'orientation réelle quand il le faut. Pour la faire
voler au désarmement : `ClientsideModel` du même modèle, matrice de départ = matrice de l'os de l'objet original x
inverse de celle du même os sur la copie ; le plus grand axe des bornes est pris pour la lame. Elle part de sa pose
réelle, trajectoire en cloche de 2,1 s (rapide au départ, suspendue au sommet), vrille, et finit couchée au sol.
Prévoir un repli si le modèle est illisible.

## Masquer seulement ce qui est tenu en main (addon inconnu)
- Candidats : enfants du joueur (parenté en chaîne) et modèles clients proches. « En main » : bonemerge sur les os de la
  main, point d'accroche à la main (vérifier que l'objet lui-même est près, le point seul peut mentir), ou origine ou
  centre à la main. Un modèle qui a les os du bassin, de la colonne ou de la tête est un vêtement : jamais.
- Masquer = `SetNoDraw` + `RenderOverride` vide + `DrawModel` neutralisé **sur ce seul objet** (un addon peut le
  dessiner à la main, ou réutiliser un modèle pour plusieurs joueurs). Tout noter, tout rendre à l'identique, surveiller
  les réaffichages, rendre tout à la première erreur.
- Commandes de secours obligatoires : diagnostic (`<scene>_cosmetiques <joueur>` : modèles, os, « serait masqué »,
  hooks de dessin des autres addons, PAC3 ou PointShop), forcer par mot de modèle, garder, oublier, diag chez soi.
- Limite : un objet dessiné sans entité reste visible. Pas encore essayé sur EVO.
- À reprendre pour toute scène où un joueur doit disparaître : un effet qui le recouvre ne cache pas ses cosmétiques.
